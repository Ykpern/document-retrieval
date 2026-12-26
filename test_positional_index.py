import json
import unittest
from pathlib import Path
from bm25_ranker import BM25Index,retrieval_metrics
from retrieval_evaluation import run


class PositionalSearchTests(unittest.TestCase):
    def test_phrase_and_required_terms(self):
        index=BM25Index({'a':'distributed cache replica','b':'cache distributed cache','c':'cache distributed','d':'distributed cache'})
        self.assertEqual(index.phrase_matches('distributed cache'),{'a','b','d'})
        rows=index.search('distributed cache',phrase='distributed cache',required_terms=['replica'])
        self.assertEqual([r['id'] for r in rows],['a'])
        self.assertAlmostEqual(rows[0]['score'],sum(x['contribution'] for x in rows[0]['terms']))
        self.assertTrue(rows[0]['snippet']['text'])

    def test_repeated_tokens_and_unmatched_query(self):
        index=BM25Index({'a':'a a x','b':'a x a','c':'x'})
        self.assertEqual(index.phrase_matches('a a'),{'a'})
        self.assertEqual(index.search('unseen'),[])
        with self.assertRaises(ValueError):index.search('x',0)

    def test_graded_metrics(self):
        grades={'a':3,'b':1}
        ideal=retrieval_metrics(['a','b'],grades,2)
        reversed_order=retrieval_metrics(['b','a'],grades,2)
        self.assertEqual(ideal['ndcg_at_k'],1)
        self.assertLess(reversed_order['ndcg_at_k'],1)
        self.assertEqual(ideal['average_precision_at_k'],1)
        self.assertEqual(retrieval_metrics([],grades,2)['recall_at_k'],0)

    def test_pipeline(self):
        data=json.loads((Path(__file__).parent/'examples/positional-search.json').read_text())
        report=run(data)['engineering_analysis']
        self.assertEqual(set(report['queries'][0]['ranking']),{'a','c'})
        self.assertEqual(report['queries'][1]['ranking'],['a'])
        self.assertEqual(len(report['search_details']),3)
        self.assertEqual(report['index_stats']['documents'],4)


if __name__=='__main__':unittest.main()
