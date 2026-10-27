import json

with open('keywords.json', 'r', encoding='utf-8') as f:
    kw = json.load(f)

topics = kw.get('topics', [])
print(f'Total topics: {len(topics)}')

source_counts = {}
for t in topics:
    cnt = len(t.get('sources', []))
    source_counts[cnt] = source_counts.get(cnt, 0) + 1

for cnt in sorted(source_counts.keys()):
    print(f'Topics with {cnt} sources: {source_counts[cnt]}')

print('\n--- Top 25 Multi-Source Topics ---')
multi_topics = [t for t in topics if len(t.get('sources', [])) > 1]
for i, t in enumerate(multi_topics[:25]):
    print(f"\n[Topic {i+1}] {t.get('label')}")
    print(f"Category: {t.get('category')} | Sources: {len(t.get('sources', []))}")
    for s in t.get('sources', []):
        print(f"  * [{s.get('source_name')}] {s.get('title')}")
