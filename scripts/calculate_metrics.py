"""Пересчёт по сохранённой выдаче и эталонной разметке."""
import csv
import json
from collections import Counter, defaultdict
from prepare_data import ROOT, write_csv

def read_csv(path):
    with path.open(encoding='utf-8',newline='') as f:
        return list(csv.DictReader(f))

def main():
    rows=read_csv(ROOT/'results'/'per_query_results.csv')
    rel=defaultdict(set)
    for r in read_csv(ROOT/'data'/'qrels.csv'):
        if int(r['score'])>0:
            rel[r['query_id']].add(r['doc_id'])
    docs={r['doc_id'] for r in read_csv(ROOT/'data'/'document_ids.csv')}
    queries={r['query_id'] for r in read_csv(ROOT/'data'/'query_ids.csv')}
    n=len(rows)
    assert n==len(queries)==300 and len(docs)==5183
    assert len({r['query_id'] for r in rows})==n and {r['query_id'] for r in rows}==queries
    totals=Counter()
    categories=Counter()
    same_order=0
    for r in rows:
        assert set(json.loads(r['relevant_ids']))==rel[r['query_id']]
        hits=[]
        orders=[]
        for method in ('A','B'):
            ranking=json.loads(r['top3_'+method])
            ids=[key for key,_ in ranking]
            assert len(ids)==len(set(ids))<=3 and set(ids)<=docs
            assert all(score>0 for _,score in ranking)
            assert ranking==sorted(ranking,key=lambda item:(-item[1],item[0]))
            hit=int(bool(set(ids)&rel[r['query_id']]))
            assert hit==int(r['hit_'+method])
            totals[method]+=hit
            hits.append(hit)
            orders.append(ids)
        same_order+=int(orders[0]==orders[1])
        category={(1,1):'both',(1,0):'only_A',(0,1):'only_B',(0,0):'neither'}[tuple(hits)]
        assert category==r['category']
        categories[category]+=1
    delta=100*(totals['B']-totals['A'])/n
    summary=[{'method':method,'documents':len(docs),'queries':n,'successes':totals[method],
              'hit_at_3':totals[method]/n,'delta_B_minus_A_pp':delta} for method in ('A','B')]
    write_csv(ROOT/'results'/'summary.csv',list(summary[0]),summary)
    write_csv(ROOT/'results'/'categories.csv',['category','count'],
              [{'category':key,'count':categories[key]} for key in ('both','only_A','only_B','neither')])
    print('Проверено:',n,'запросов. Совпадающие выдачи:',same_order)
    print(summary,dict(categories),sep='\n')

if __name__=='__main__':
    main()
