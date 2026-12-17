"""Проверка распакованной коллекции SciFact (BEIR), без изменения данных."""
import csv
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parents[1]
# Суммы SHA-256 именно тех файлов, которые предоставила студентка.
HASHES = {
    'corpus.jsonl': 'dec31c8182f3d744c7d2c09423756fd1d17cbef75808db13ba01cc0aab4d1ac6',
    'queries.jsonl': '8ff84a7c903f722981cd8d595c022660140c51867b27608a6d4910db86080313',
    'test.tsv': '0864bb985e0ca2367ba217977e72004d549054b2b06666ed9d4825ac7c21284c',
}

def write_csv(path, fields, rows):
    with path.open('w', encoding='utf-8', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def read_jsonl(path):
    with path.open(encoding='utf-8') as f:
        return [json.loads(line) for line in f]

def prepare(source):
    for name, expected in HASHES.items():
        path = source/name
        if not path.exists():
            path = source/'qrels'/name
        actual = hashlib.sha256(path.read_bytes()).hexdigest()
        assert actual == expected, f'Не совпадает SHA-256: {path}'
    docs = read_jsonl(source/'corpus.jsonl')
    queries_all = read_jsonl(source/'queries.jsonl')
    rel_path = source/'test.tsv'
    if not rel_path.exists():
        rel_path = source/'qrels'/'test.tsv'
    with rel_path.open(encoding='utf-8', newline='') as f:
        rels = [{'query_id': r['query-id'], 'doc_id': r['corpus-id'], 'score': int(r['score'])}
                for r in csv.DictReader(f, delimiter='\t')]
    doc_ids = {d['_id'] for d in docs}
    test_ids = {r['query_id'] for r in rels}
    queries = [q for q in queries_all if q['_id'] in test_ids]
    assert len(docs) == len(doc_ids) == 5183
    assert len(queries_all) == len({q['_id'] for q in queries_all}) == 1109
    assert len(queries) == len(test_ids) == 300
    assert len(rels) == len({(r['query_id'],r['doc_id']) for r in rels})
    assert all(r['doc_id'] in doc_ids for r in rels)
    assert {r['query_id'] for r in rels if r['score'] > 0} == test_ids
    assert all(d['text'].strip() for d in docs)
    assert all(q['text'].strip() for q in queries)
    data = ROOT/'data'
    write_csv(data/'document_ids.csv', ['doc_id'], [{'doc_id': x} for x in sorted(doc_ids)])
    write_csv(data/'query_ids.csv', ['query_id'], [{'query_id': x} for x in sorted(test_ids)])
    write_csv(data/'qrels.csv', ['query_id','doc_id','score'], sorted(rels,key=lambda r:(r['query_id'],r['doc_id'])))
    info = {'documents':len(docs), 'all_queries':len(queries_all), 'test_queries':len(queries), 'test_qrels':len(rels),
            'scores':dict(Counter(r['score'] for r in rels)), 'sha256':HASHES,
            'python':sys.version.split()[0]}
    (data/'manifest.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
    return {d['_id']:d.get('title','')+' '+d['text'] for d in docs}, {q['_id']:q['text'] for q in queries}, rels

if __name__ == '__main__':
    docs,queries,rels = prepare(Path(sys.argv[1]))
    print(f'Документы: {len(docs)}, тестовые запросы: {len(queries)}, оценки: {len(rels)}')
