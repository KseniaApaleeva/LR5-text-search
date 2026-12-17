"""Проверка функций на микрокорпусе из ЛР4; не результаты SciFact."""
import math
import unittest
from experiment import tokenize,build_idf,tfidf,norm,cosine,score_a,rank,hit_at_3

class TestMethods(unittest.TestCase):
    def test_tokens(self):
        self.assertEqual(tokenize('Cell-cycle, Study 2020!'),['cell','cycle','study','2020'])

    def test_micro_lr4(self):
        # Английский аналог трёх карточек ЛР4: те же частоты.
        docs={'M1':['camera','camera','defect'],'M2':['camera','signal'],'M3':['defect','signal','signal']}
        idf=build_idf(docs)
        self.assertAlmostEqual(idf['camera'],math.log(3/2))
        a,b=tfidf(docs['M1'],idf),tfidf(docs['M2'],idf)
        self.assertAlmostEqual(cosine(a,b,norm(a),norm(b)),2/math.sqrt(10))
        self.assertEqual(cosine({},b,0,norm(b)),0)

    def test_a_and_tie(self):
        self.assertEqual(rank(score_a(['x','x','y'],{'b':{'x'},'a':{'x'},'z':{'q'}})),[('a',1),('b',1)])

    def test_metric(self):
        self.assertEqual(hit_at_3([('a',3),('b',2),('c',1),('d',.5)],{'d'}),0)
        self.assertEqual(hit_at_3([('a',3),('b',2)],{'a','b'}),1)
        self.assertEqual(hit_at_3([],{'a'}),0)

if __name__=='__main__':
    unittest.main()
