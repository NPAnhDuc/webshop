"""Offline mining validation checks, using the synthetic scenario SQLite in read-only mode."""
from __future__ import annotations
import json, sys, unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/'AI'))
from shopbot.mining_validation import (DEFAULT_DB,MIN_CONFIDENCE,MIN_COUNT,MIN_SUPPORT,
  _itemset_counts,_rule_metrics,baskets_for_period,compare_fp_growth,fp_growth,
  product_clusters,rfm_temporal_stability,temporal_basket_stability,basket_train_test,database_sha256)

class MiningValidationTests(unittest.TestCase):
    def test_fp_growth_itemsets_and_counts_match_apriori_for_category_and_sku(self):
        category=[];sku=[]
        for i in range(40):
            cat={'laptop','accessory'} if i<22 else ({'laptop','storage'} if i<31 else {'memory','storage'})
            products={'SKU-LAP','SKU-MOUSE'} if i<22 else ({'SKU-LAP','SKU-SSD'} if i<31 else {'SKU-RAM','SKU-SSD'})
            category.append(cat);sku.append(products)
        for label,baskets in (('category',category),('sku',sku)):
            result=compare_fp_growth(baskets,label)
            self.assertTrue(result['itemset_counts_equal_to_exhaustive_reference'])
            self.assertTrue(result['itemset_total_matches_apriori'])
            self.assertTrue(result['association_rules_match_apriori'])
            self.assertTrue(result['all_checks_pass'])

    def test_fp_growth_counts_unique_items_and_ignores_empty_baskets(self):
        baskets=[{'a','a','b'},{'a','b'},{'a','c'},set()]
        result=fp_growth(baskets,min_support=.01,min_count=2,max_size=3)
        self.assertEqual(result['transactions'],3)
        self.assertEqual(result['itemsets'][('a',)],3)
        self.assertEqual(result['itemsets'][('a','b')],2)

    def test_rule_metrics_use_test_window_denominator_and_fixed_threshold(self):
        baskets=[{'a','b'} for _ in range(5)]+[{'a'} for _ in range(3)]+[{'c'}]*2
        result=_rule_metrics(baskets,['a'],['b'])
        self.assertEqual(result['transactions'],10)
        self.assertEqual(result['union_count'],5)
        self.assertAlmostEqual(result['confidence'],.625)
        self.assertAlmostEqual(result['lift'],1.25)
        self.assertTrue(result['qualifies'])

    def test_real_scenario_temporal_basket_and_train_test_have_expected_windows(self):
        before=database_sha256(DEFAULT_DB)
        stability=temporal_basket_stability(DEFAULT_DB)
        train_test=basket_train_test(DEFAULT_DB)
        after=database_sha256(DEFAULT_DB)
        self.assertEqual(before,after)
        self.assertEqual([q['name'] for q in __import__('shopbot.mining_validation',fromlist=['QUARTERS']).QUARTERS],['Q4/2025','Q1/2026','Q2/2026','Q3/2026'])
        self.assertEqual(stability['annual_rule_count'],7)
        self.assertEqual(len(stability['rules']),7)
        self.assertEqual(train_test['test_period'],['2026-07-01','2026-10-01'])

    def test_rfm_ari_and_product_clusters_are_aggregated_only(self):
        rfm=rfm_temporal_stability(DEFAULT_DB)
        self.assertEqual(len(rfm['windows']),2)
        self.assertGreater(rfm['common_customer_count'],0)
        self.assertGreaterEqual(rfm['adjusted_rand_index'],-1)
        self.assertLessEqual(rfm['adjusted_rand_index'],1)
        self.assertNotIn('customer_ids',json.dumps(rfm).lower())
        clusters=product_clusters(DEFAULT_DB)
        self.assertGreaterEqual(clusters['selected_k'],2)
        self.assertLessEqual(clusters['selected_k'],6)
        self.assertTrue(all('name' in p and 'sku' in p for c in clusters['clusters'] for p in c['skus']))
        self.assertNotIn('customer_id',json.dumps(clusters).lower())
        self.assertEqual(clusters['variants']['raw']['selected_k'],clusters['selected_k'])
        self.assertIn('selected_k',clusters['variants']['log1p'])
        self.assertEqual(clusters['variants']['log1p']['transformed_features'],['net_revenue','net_units','ending_inventory'])
        self.assertEqual({x['seed'] for x in clusters['variants']['raw']['seed_stability']},{7,19,73})
        self.assertEqual({x['seed'] for x in clusters['variants']['log1p']['seed_stability']},{7,19,73})
        self.assertEqual(clusters['comparison']['better_separation_beyond_revenue_axis'],'raw')
        self.assertGreater(clusters['comparison']['raw_non_revenue_separation_score'],clusters['comparison']['log1p_non_revenue_separation_score'])
        self.assertAlmostEqual(clusters['comparison']['raw_non_revenue_separation_score'],clusters['variants']['raw']['non_revenue_separation_score'])

if __name__=='__main__':unittest.main()
