"""Методы A и B по протоколу v1.0; без сторонних библиотек."""
import json
import math
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path
from prepare_data import ROOT, prepare, write_csv

def tokenize(text):
    return re.findall(r'[a-z0-9]+', text.lower())

def build_idf(doc_tokens):
    df = Counter()
    for tokens in doc_tokens.values():
        df.update(set(tokens))
    return {term: math.log(len(doc_tokens)/count) for term,count in df.items()}

def tfidf(tokens, idf):
    return {term:count*idf[term] for term,count in Counter(tokens).items()
            if term in idf and idf[term] > 0}

def norm(vector):
    return math.sqrt(math.fsum(weight**2 for weight in vector.values()))

def cosine(query, document, q_norm, d_norm):
    if not q_norm or not d_norm:
        return 0.0
    dot = math.fsum(weight*document.get(term,0) for term,weight in query.items())
    return dot/(q_norm*d_norm)

def rank(scores):
    return sorted(((doc_id,score) for doc_id,score in scores.items() if score > 0),
                  key=lambda item:(-item[1],item[0]))

def score_a(query_tokens, doc_sets):
    query = set(query_tokens)
    return {doc_id:len(query & words) for doc_id,words in doc_sets.items()}

def score_b(query_vector, vectors, norms):
    q_norm = norm(query_vector)
    return {doc_id:cosine(query_vector,v,q_norm,norms[doc_id]) for doc_id,v in vectors.items()}

def hit_at_3(ranking, relevant):
    return int(any(doc_id in relevant for doc_id,_ in ranking[:3]))

def run(source):
    docs, queries, qrels = prepare(source)
    relevant = defaultdict(set)
    for row in qrels:
        if row['score'] > 0:
            relevant[row['query_id']].add(row['doc_id'])
    doc_tokens = {key:tokenize(text) for key,text in docs.items()}
    doc_sets = {key:set(tokens) for key,tokens in doc_tokens.items()}
    idf = build_idf(doc_tokens)
    vectors = {key:tfidf(tokens,idf) for key,tokens in doc_tokens.items()}
    norms = {key:norm(v) for key,v in vectors.items()}
    results = []
    examples = {}
    for qid, text in sorted(queries.items()):
        rel = relevant[qid]
        tokens = tokenize(text)
        q_vector = tfidf(tokens,idf)
        a,b = score_a(tokens,doc_sets),score_b(q_vector,vectors,norms)
        ra,rb = rank(a),rank(b)
        ha,hb = hit_at_3(ra,rel),hit_at_3(rb,rel)
        category = {(1,1):'both',(1,0):'only_A',(0,1):'only_B',(0,0):'neither'}[ha,hb]
        results.append({'query_id':qid,'relevant_ids':json.dumps(sorted(rel)),
                        'top3_A':json.dumps(ra[:3]),'top3_B':json.dumps(rb[:3]),
                        'hit_A':ha,'hit_B':hb,'category':category})
        if category not in examples:
            positions_a = {key:i for i,(key,_) in enumerate(ra,1)}
            positions_b = {key:i for i,(key,_) in enumerate(rb,1)}
            ids = rel | {key for key,_ in ra[:3]+rb[:3]}
            details=[]
            for key in sorted(ids):
                common = sorted(set(tokens)&doc_sets[key])
                details.append({'doc_id':key,'known_relevant':key in rel,
                                'rank_A':positions_a.get(key),'rank_B':positions_b.get(key),
                                'score_A':a[key],'score_B':b[key],'common_terms':common,
                                'doc_norm':norms[key],
                                'term_weights':{t:{'idf':idf[t],'query':q_vector.get(t,0),'document':vectors[key].get(t,0)} for t in common}})
            examples[category]={'query_id':qid,'relevant_ids':sorted(rel),'query_norm':norm(q_vector),'documents':details}
    out = ROOT/'results'
    write_csv(out/'per_query_results.csv', list(results[0]), results)
    (out/'error_examples.json').write_text(json.dumps(examples,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'Сохранено {len(results)} строк, размер словаря: {len(idf)}')

if __name__ == '__main__':
    run(Path(sys.argv[1]))
