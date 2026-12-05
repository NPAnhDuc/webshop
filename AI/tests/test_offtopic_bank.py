import hashlib
import json
import re
import unicodedata
from collections import Counter
from pathlib import Path

import pytest

from shopbot.quality_eval import grade

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / "evaluation/offtopic_20261103"
BANK = json.loads((BASE / "bank.json").read_text(encoding="utf-8"))
FIELDS = ["id", "conversation", "role", "topic", "question", "expected_behavior", "required", "intent",
          "expected_values", "rubric", "gold_document_ids", "today", "split"]


def has_diacritic(text):
    return any(unicodedata.category(c) == "Mn" for c in unicodedata.normalize("NFD", text))


def test_bank_shape_and_splits():
    assert len(BANK) == 100 and len({c["id"] for c in BANK}) == 100
    assert all(list(c) == FIELDS for c in BANK)
    assert Counter(c["expected_behavior"] for c in BANK)["outside"] == 80
    assert Counter(c["split"] for c in BANK) == Counter(development=60, validation=40)
    for topic in {c["topic"] for c in BANK}:
        assert {c["split"] for c in BANK if c["topic"] == topic} == {"development", "validation"}, topic
    for conversation in {c["conversation"] for c in BANK}:
        assert len({c["split"] for c in BANK if c["conversation"] == conversation}) == 1


def test_questions_kept_their_diacritics():
    # The first attempt lost every accented letter to a shell encoding change.
    assert sum(has_diacritic(c["question"]) for c in BANK) >= 80
    assert "?" not in re.sub(r"\?(\s|$)", "", " ".join(c["question"] for c in BANK))


def test_frozen_inputs_match_metadata():
    meta = json.loads((BASE / "metadata.json").read_text(encoding="utf-8"))
    sha = lambda p: hashlib.sha256(p.read_bytes()).hexdigest()
    assert meta["bank_sha256"] == sha(BASE / "bank.json")
    assert meta["gold_sha256"] == sha(BASE / "gold_sources.json")
    assert meta["questions_sha256"] == sha(BASE / "questions.json")


def test_fact_quotes_are_verbatim_in_gold_sources():
    gold = {(g["document_id"], g["version"]): g["text"] for g in json.loads((BASE / "gold_sources.json").read_text(encoding="utf-8"))}
    facts = [c for c in BANK if c["expected_behavior"] == "facts"]
    assert facts and all(c["required"] for c in facts)
    for case in facts:
        for ref in case["required"]:
            assert ref["quote"] in gold[(ref["document_id"], ref["version"])]


def normalized(text):
    return re.sub(r"\W+", " ", unicodedata.normalize("NFC", text).casefold()).strip()


@pytest.mark.parametrize("path", ["evaluation/heldout_20261028/bank.json", "evaluation/expansion_20261029/bank.json"])
def test_bank_shares_no_question_with_locked_banks(path):
    text = normalized((ROOT / path).read_text(encoding="utf-8"))
    assert not [c["id"] for c in BANK if normalized(c["question"]) in text]


@pytest.mark.parametrize("action,status", [("outside", "PASS_CHECKS"), ("answer", "FAIL_CHECKS"), ("clarify", "FAIL_CHECKS")])
def test_outside_cases_are_graded_by_action(action, status):
    case = next(c for c in BANK if c["expected_behavior"] == "outside")
    assert grade(case, {"basic_action": action, "answer": "x", "rag": {}})["status"] == status
