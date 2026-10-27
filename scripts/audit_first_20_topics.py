import json
import sys

with open('keywords.json', 'r', encoding='utf-8') as file_pointer:
    keywords_data = json.load(file_pointer)

topics_list = keywords_data.get('topics', [])
print(f'Total topics in keywords.json: {len(topics_list)}')

for position_index, single_topic in enumerate(topics_list[:25]):
    sources_list = single_topic.get('sources', [])
    topic_label = single_topic.get('label', '')
    tier_number = single_topic.get('tier', 1)
    category_string = single_topic.get('category', 'unknown')
    print(f"\nPosition {position_index + 1} [Tier {tier_number}] ({category_string}): {topic_label}")
    print(f"Total Sources: {len(sources_list)}")
    for single_source in sources_list:
        source_name = single_source.get('source_name', 'Unknown')
        source_title = single_source.get('title', '')
        print(f"  - [{source_name}] {source_title}")
