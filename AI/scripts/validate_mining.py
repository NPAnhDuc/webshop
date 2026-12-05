"""Run offline mining stability, algorithm cross-check, and SKU clustering."""
from __future__ import annotations
import argparse, json, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from shopbot.mining_validation import DEFAULT_DB,run_validation

OUT_DEFAULT=Path(__file__).resolve().parents[2]/'outputs/mining-validation-20261203'

def fmt(value,digits=3):
    return 'n/a' if value is None else f'{value:.{digits}f}'

def create_report(result):
    basket=result['basket_stability'];train=result['basket_train_test'];rfm=result['rfm_temporal_stability'];fp=result['fp_growth_comparison'];prod=result['product_clustering']
    lines=['# Kiểm định khai phá dữ liệu — việc 85','','Dữ liệu nguồn là scenario mô phỏng, không phải dữ liệu cửa hàng thật. DB chỉ được đọc.','',
      f"- DB: `{result['database']}`",f"- SHA-256 trước/sau: `{result['database_sha256_before']}` / `{result['database_sha256_after']}` (không đổi)",
      f"- Ngưỡng: support ≥ {result['thresholds']['min_support']:.0%}, count ≥ {result['thresholds']['min_count']}, confidence ≥ {result['thresholds']['min_confidence']:.0%}, itemset tối đa {result['thresholds']['max_itemset_size']} SKU/nhóm.",'',
      '## Luật mua kèm theo quý','',
      f"Có {basket['annual_rule_count']} luật danh mục ở cả năm; {basket['stable_rule_count']} đạt tiêu chí ổn định (đạt ngưỡng ít nhất 3/4 quý và lift > 1 ở mọi quý đủ dữ liệu). {basket['annual_transactions']} giao dịch đủ điều kiện cả năm.",'',
      '| Luật | Cả năm: count / support / confidence / lift | Q4/2025 | Q1/2026 | Q2/2026 | Q3/2026 | Ổn định |','|---|---:|---:|---:|---:|---:|---|']
    for rule in basket['rules']:
        label=f"{' + '.join(rule['antecedent'])} → {' + '.join(rule['consequent'])}"
        annual=rule['annual']; cols=[f"{annual['cooccurrence_count']} / {annual['support']:.3f} / {annual['confidence']:.3f} / {annual['lift']:.3f}"]
        for q in ('Q4/2025','Q1/2026','Q2/2026','Q3/2026'):
            v=rule['quarters'][q]
            cols.append('thiếu dữ liệu' if not v['enough_data'] else f"{v['union_count']}/{v['transactions']} · {fmt(v['support'])}/{fmt(v['confidence'])}/{fmt(v['lift'])} · {'đạt' if v['qualifies'] else 'trượt'}")
        lines.append('| '+label+' | '+' | '.join(cols)+f" | {'Có' if rule['stable'] else 'Không'} |")
    lines += ['', '## Train/test theo thời gian','',
      f"Train Q4/2025–Q2/2026 có {train['train_transactions']} giao dịch và {train['train_rule_count']} luật; test Q3/2026 có {train['test_transactions']} giao dịch. {train['retained_count']} luật giữ ngưỡng ở Q3.",'',
      '| Luật học trên train | Q3 count | support | confidence | lift | Kết quả |','|---|---:|---:|---:|---:|---|']
    for row in train['rules']:
        t=row['test'];label=f"{' + '.join(row['antecedent'])} → {' + '.join(row['consequent'])}"
        lines.append(f"| {label} | {t['union_count']} | {fmt(t['support'])} | {fmt(t['confidence'])} | {fmt(t['lift'])} | {'giữ' if row['retained'] else ('chưa đủ dữ liệu' if not t['enough_data'] else 'rơi')} |")
    lines += ['', '## Ổn định phân cụm RFM','']
    for name,w in rfm['windows'].items():
        lines.append(f"- **{name}**: {w['customers']} khách đủ điều kiện, K={w['selected_k']}, silhouette={fmt(w['silhouette'])}; hồ sơ cụm: ")
        lines.append('  '+('; '.join(f"C{x['cluster']}: n={x['customers']}, median R={x['median_recency_days']:.1f} ngày, F={x['median_frequency_orders']:.1f}, M={x['median_monetary_vnd']:.0f} VND" for x in w['clusters']) if w['clusters'] else 'không có phân hoạch hợp lệ'))
    lines.append(f"- Khách chung: {rfm['common_customer_count']}; ARI giữa hai phân hoạch: {fmt(rfm['adjusted_rand_index'])}; K bằng nhau: {'có' if rfm['same_selected_k'] else 'không'}; kết luận: **{rfm['conclusion']}** (tiêu chí được khai báo trong results.json: ARI ≥ 0.75 và K giống nhau).")
    lines += ['', '## Đối chiếu FP-Growth và Apriori','']
    for dim,cmp in fp.items():
        lines.append(f"- **{dim}**: {cmp['transactions']} giao dịch; itemset: FP={cmp['fp_growth']['frequent_itemset_count']}, Apriori={cmp['apriori']['frequent_itemset_count']}; luật: {cmp['fp_growth']['rule_count']} và {cmp['apriori']['rule_count']}; itemset/count đối chiếu vét cạn, tổng itemset và luật Apriori trùng: **{'đạt' if cmp['all_checks_pass'] else 'không đạt'}**. Thời gian Apriori {cmp['apriori']['seconds']:.6f}s, FP-Growth {cmp['fp_growth']['seconds']:.6f}s.")
    lines += ['', 'Ghi chú: `sales_mining.apriori` hiện không xuất bản đồ itemset/count; phép kiểm định vì vậy so toàn bộ itemset FP-Growth với bộ đếm tham chiếu vét cạn, đồng thời so tổng itemset và từng luật/support/confidence/lift mà Apriori trả về. Không thay đổi/hạ ngưỡng.', '', '## Phân cụm sản phẩm','']
    lines.append(f"{prod.get('products',0)} SKU; K={prod.get('selected_k')}; silhouette={fmt(prod.get('silhouette'))}. Đặc trưng: {', '.join(prod.get('features',[]))}.")
    for variant_name,variant in prod.get('variants',{}).items():
        if variant.get('selected_k') is None:
            lines.append(f"- **{variant_name}**: {variant.get('status')}; không có K/silhouette.")
        else:
            seed_text=', '.join(f"{x['seed']}={x['adjusted_rand_index']:.3f}" for x in variant.get('seed_stability',[]))
            lines.append(f"- **{variant_name}**: K={variant['selected_k']}, silhouette={fmt(variant['silhouette'])}, ARI theo seed (so seed 42): {seed_text}; phân tách 6 đặc trưng ngoài doanh thu={fmt(variant.get('non_revenue_separation_score'))}.")
            if variant.get('transformed_features'):
                lines.append(f"  Biến log1p áp dụng lên: {', '.join(variant['transformed_features'])}.")
    comparison=prod.get('comparison',{})
    if comparison:
        lines.append(f"- Ngoài trục doanh thu, biến thể phân tách tốt hơn theo BSS/TSS là **{comparison['better_separation_beyond_revenue_axis']}**: raw={fmt(comparison['raw_non_revenue_separation_score'])}, log1p={fmt(comparison['log1p_non_revenue_separation_score'])}. {comparison['interpretation']}")
    for cluster in prod.get('clusters',[]):
        names=', '.join(f"{p['name']} ({p['sku']})" for p in cluster['skus'])
        med=cluster['median_features']
        lines.append(f"- Cụm {cluster['cluster']} (n={cluster['product_count']}): {names}. Median doanh thu thuần={med['net_revenue']:.0f}, số lượng={med['net_units']:.1f}, biên gộp={med['gross_margin_pct']:.3f}, tỷ lệ trả={med['return_rate']:.3f}, ngày có bán={med['selling_days']:.1f}, tồn cuối kỳ={med['ending_inventory']:.1f}, ngày có tồn={med['days_in_stock']:.1f}.")
    if prod.get('seed_stability'):
        lines.append('- ARI theo seed so với seed 42: '+', '.join(f"{x['seed']}={x['adjusted_rand_index']:.3f}" for x in prod['seed_stability'])+'.')
    lines += ['', '## Giới hạn','',
      '- Scenario là dữ liệu mô phỏng; luật kết hợp không chứng minh quan hệ nhân quả hoặc hiệu quả của combo.',
      '- RFM dùng khách chung chỉ trong bộ nhớ để tính ARI; kết quả không xuất mã khách. Nhãn cụm tùy ý và silhouette/ARI không chứng minh giá trị kinh doanh.',
      '- Phân cụm SKU mô tả dữ liệu đã có, không phải gợi ý nhập hàng; không chạy hành động hay cập nhật chatbot.',
      '- Không gọi Ollama/API live; đây là kiểm định offline.']
    return '\n'.join(lines)+'\n'

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db',default=str(DEFAULT_DB))
    parser.add_argument('--output-dir',default=str(OUT_DEFAULT))
    args=parser.parse_args()
    result=run_validation(args.db)
    out=Path(args.output_dir);out.mkdir(parents=True,exist_ok=True)
    (out/'results.json').write_text(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False),encoding='utf-8')
    (out/'report.md').write_text(create_report(result),encoding='utf-8')
    print(json.dumps({'results':str(out/'results.json'),'report':str(out/'report.md'),
      'category_rules':result['basket_stability']['annual_rule_count'],'stable_rules':result['basket_stability']['stable_rule_count'],
      'rfm_k':[w['selected_k'] for w in result['rfm_temporal_stability']['windows'].values()],
      'rfm_ari':result['rfm_temporal_stability']['adjusted_rand_index'],
      'fp_growth_all_pass':all(x['all_checks_pass'] for x in result['fp_growth_comparison'].values()),
      'product_k_raw':result['product_clustering'].get('variants',{}).get('raw',{}).get('selected_k'),
      'product_k_log1p':result['product_clustering'].get('variants',{}).get('log1p',{}).get('selected_k'),
      'better_non_revenue_separation':result['product_clustering'].get('comparison',{}).get('better_separation_beyond_revenue_axis'),
      'db_unchanged':result['database_unchanged']},ensure_ascii=False,indent=2))

if __name__=='__main__':main()
