"""Probe bound-product evidence stages offline; never load evaluation banks."""
import argparse
import json
import os
import sys
from datetime import date
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from shopbot import grounded_rag

QUESTIONS = ROOT / "data/v7_selector/questions.json"
MANIFEST = ROOT / "data/unstructured/managed/e397df083984c120/manifest.json"
DB = ROOT / "data/business_sql/scenario_v1/shop.sqlite"
TODAY = date(2026, 10, 31)
FIELD_TRACE = "evidence: catalog fields picked by label (no model selection)"


def document_ids(documents):
    return sorted({doc["document_id"] for doc in documents if doc.get("document_id")})


def probe_case(row, documents, db=DB, today=TODAY):
    """Observe real retrieval and post-isolation fragments with catalog-missing stubs and exact-quote controls."""
    known = {doc["document_id"] for doc in documents}
    if row["catalog_document_id"] not in known or (row.get("tech_document_id") and row["tech_document_id"] not in known):
        raise ValueError(f"{row['id']}: unknown document reference")
    searches, evidence_calls, payloads = [], [], []
    real_search = grounded_rag.search
    real_fragments = grounded_rag.evidence_fragments

    def search(*args, **kwargs):
        docs = real_search(*args, **kwargs)
        searches.append(docs)
        return docs

    def fragments(docs):
        evidence_calls.append(list(docs))
        return real_fragments(docs)

    def chat(system, payload, schema, **kwargs):
        if "parts" not in payload:
            return dict(action="answer", query=row["question"], doc_types=["product"],
                        category="all", strict_filters=False, private_request=False, task="lookup")
        payloads.append(payload)
        parts = list(payload["parts"])
        if row["kind"] == "doi_chung":
            from shopbot.rag_answer import canonical
            owners = {source["id"]: source["title"] for source in payload["sources"]}
            quote = canonical(row["quote"])
            hits = [fragment["id"] for fragment in payload["fragments"]
                    if canonical(fragment["text"]) == quote or
                    canonical(owners[fragment["source"]] + ": " + fragment["text"]) == quote]
            if hits and len(parts) == 1:
                return dict(action="answer", answers={parts[0]: hits[:1]}, missing=[], negative=[])
        return dict(action="answer", answers={key: [] for key in parts},
                    missing=parts, negative=[])

    offline = dict(VI_EMBEDDING_URL="", VI_UNDERSTANDING_URL="",
                   RAG_RERANK="0", RAG_EVIDENCE_RERANK="0")
    with patch.dict(os.environ, offline), patch.object(grounded_rag, "search", search), \
            patch.object(grounded_rag, "evidence_fragments", fragments), \
            patch.object(grounded_rag, "chat", chat):
        result = grounded_rag.answer(row["question"], row["role"], {}, db, today)
    if result.get("basic_action") == "unavailable":
        raise RuntimeError(f"{row['id']}: offline stub failed: {result.get('trace')}")

    initial = searches[0] if searches else []
    # Match the actual 12-chunk merge immediately after technical type expansion.
    expanded = list(initial)
    if len(searches) > 1:
        seen = {doc["chunk_id"] for doc in initial}
        expanded = (expanded + [doc for doc in searches[1] if doc["chunk_id"] not in seen])[:12]
    isolated = evidence_calls[0] if evidence_calls else []
    offered_titles = {source["title"] for payload in payloads for source in payload["sources"]}
    offered = sorted({doc["document_id"] for batch in searches for doc in batch
                      if doc.get("title") in offered_titles and doc.get("document_id")})
    target = row.get("tech_document_id")
    return dict(
        id=row["id"], kind=row["kind"], fields_picked=FIELD_TRACE in result["trace"],
        after_search=document_ids(initial), after_expansion=document_ids(expanded),
        after_isolation=document_ids(isolated), selector=offered,
        target=target, selector_calls=len(payloads), action=result.get("basic_action"),
    )


def summarize(records):
    summary = {}
    for kind in ("thieu", "doi_chung"):
        group = [record for record in records if record["kind"] == kind]
        counts = dict(total=len(group), fields_picked=sum(r["fields_picked"] for r in group))
        for stage in ("after_search", "after_expansion", "after_isolation", "selector"):
            counts[stage] = sum(bool(r["target"]) and r["target"] in r[stage] for r in group)
        counts["fields_picked_ids"] = [r["id"] for r in group if r["fields_picked"]]
        counts["dropped_at_isolation"] = sum(bool(r["target"]) and r["target"] in r["after_expansion"] and r["target"] not in r["after_isolation"] for r in group)
        summary[kind] = counts
    return summary


def run_probe(kind="all", limit=0):
    rows = json.loads(QUESTIONS.read_text(encoding="utf-8"))
    documents = json.loads(MANIFEST.read_text(encoding="utf-8"))
    if kind != "all":
        rows = [row for row in rows if row["kind"] == kind]
    if limit:
        rows = rows[:limit]
    records = [probe_case(row, documents) for row in rows]
    return dict(summary=summarize(records), records=records)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--kind", choices=("all", "thieu", "doi_chung"), default="all")
    parser.add_argument("--limit", type=int, default=0)
    parser.add_argument("--details", action="store_true", help="include document IDs per stage")
    args = parser.parse_args(argv)
    report = run_probe(args.kind, args.limit)
    output = report if args.details else report["summary"]
    print(json.dumps(output, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
