import json

with open('keywords.json', 'r', encoding='utf-8') as f:
    kw = json.load(f)

with open('raw_sources.json', 'r', encoding='utf-8') as f:
    raw = json.load(f)

topics = kw.get('topics', [])
raw_meta = raw.get('headline_sources_metadata', {})

new_sources_names = {
    "The War Zone", "Shephard Media", "C4ISRNET", "The Aviationist", "Aviation Week",
    "GlobalSecurity.org", "RUSI (Royal United Services Institute)", "Institute for the Study of War (ISW)",
    "International Crisis Group", "Jamestown Foundation", "Lowy Institute", "East Asia Forum",
    "38 North", "Small Wars Journal", "Military Times", "RUSI", "ISW", "The Jamestown Foundation"
}

# Count raw headlines from each new source
raw_counts = {}
for h, m in raw_meta.items():
    sname = m.get('source_name', '')
    if sname in new_sources_names:
        raw_counts[sname] = raw_counts.get(sname, 0) + 1

print("--- Raw Ingested Articles per New Source ---")
for sname, cnt in sorted(raw_counts.items(), key=lambda x: x[1], reverse=True):
    print(f"  {sname}: {cnt} articles")

# Count how many articles from these sources appear in topics
correlated_counts = {}
topics_with_new_sources = []
for t_idx, t in enumerate(topics):
    has_new = False
    for s in t.get('sources', []):
        sname = s.get('source_name', '')
        if sname in new_sources_names:
            correlated_counts[sname] = correlated_counts.get(sname, 0) + 1
            has_new = True
    if has_new:
        topics_with_new_sources.append(t)

print(f"\n--- Correlated Articles per New Source (Total Topics with new sources: {len(topics_with_new_sources)}) ---")
for sname, cnt in sorted(correlated_counts.items(), key=lambda x: x[1], reverse=True):
    print(f"  {sname}: {cnt} correlated")

print("\n--- Sample Topics with New Sources ---")
for t in topics_with_new_sources[:15]:
    print(f"\n[{t.get('label')}] (Sources: {len(t.get('sources', []))})")
    for s in t.get('sources', []):
        print(f"  * [{s.get('source_name')}] {s.get('title')}")
