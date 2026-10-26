"""
Audit script to inspect topic labels and their correlated sources.
Checks semantic similarity, country/locality actor alignment,
and flags potential false positive noise or potential missed sources.
"""

import os
import sys
import json

current_script_dir = os.path.dirname(os.path.abspath(__file__))
project_root_dir = os.path.dirname(current_script_dir)
if project_root_dir not in sys.path:
    sys.path.insert(0, project_root_dir)

import trends


def audit_keywords_sources():
    keywords_file_path = os.path.join(project_root_dir, "keywords.json")
    if not os.path.exists(keywords_file_path):
        print("keywords.json not found.")
        return

    with open(keywords_file_path, "r", encoding="utf-8") as f:
        keywords_data = json.load(f)

    topics_list = keywords_data.get("topics", [])
    print(f"Total topics: {len(topics_list)}")

    multi_source_topics = []
    for topic_index in range(len(topics_list)):
        topic_item = topics_list[topic_index]
        if len(topic_item.get("sources", [])) > 1:
            multi_source_topics.append((topic_index, topic_item))

    print(f"Total multi-source topics: {len(multi_source_topics)}")

    suspicious_correlations_list = []

    for original_index, topic_entry in multi_source_topics:
        topic_label = topic_entry.get("label", "")
        primary_source_headline = topic_entry.get("source_headline", "")
        sources_list = topic_entry.get("sources", [])
        is_geo_live = topic_entry.get("is_geo_frontpage_topic", False)

        # Skip geo frontpage topic since it bundles liveblog timeline updates by design
        if is_geo_live:
            continue

        topic_countries = trends.extract_country_actors_from_text(topic_label)
        topic_localities = trends.extract_specific_localities_from_text(topic_label)

        for source_index in range(len(sources_list)):
            source_item = sources_list[source_index]
            source_title = source_item.get("title", "")
            source_publisher = source_item.get("source_name", "")

            # Check similarity with topic label
            sim_with_label = trends.compute_similarity_score_for_correlation(topic_label, source_title)
            
            # Check similarity with primary source headline if available
            sim_with_primary = 1.0
            if primary_source_headline:
                sim_with_primary = trends.compute_similarity_score_for_correlation(primary_source_headline, source_title)

            # Check country actors
            source_countries = trends.extract_country_actors_from_text(source_title)
            unshared_topic_countries = topic_countries - source_countries
            unshared_source_countries = source_countries - topic_countries

            # Check localities
            source_localities = trends.extract_specific_localities_from_text(source_title)
            conflicting_localities = False
            if len(topic_localities) > 0 and len(source_localities) > 0:
                if len(topic_localities.intersection(source_localities)) == 0:
                    conflicting_localities = True

            # Flag if similarity is low or actors conflict
            is_suspicious = False
            reason_list = []

            if min(sim_with_label, sim_with_primary) < 0.40:
                is_suspicious = True
                reason_list.append(f"low_similarity({min(sim_with_label, sim_with_primary):.2f})")

            if conflicting_localities:
                is_suspicious = True
                reason_list.append(f"locality_conflict(topic={topic_localities}, src={source_localities})")

            # Filter casualty nationalities from country conflicts
            filtered_unshared_source = set()
            for sc in unshared_source_countries:
                if not trends.check_is_country_casualty_or_detainee(source_title, sc):
                    filtered_unshared_source.add(sc)

            if len(unshared_topic_countries) > 0 and len(filtered_unshared_source) > 0:
                is_suspicious = True
                reason_list.append(f"country_conflict(topic={unshared_topic_countries}, src={filtered_unshared_source})")

            if is_suspicious:
                suspicious_correlations_list.append({
                    "topic_index": original_index,
                    "topic_label": topic_label,
                    "primary_headline": primary_source_headline,
                    "source_publisher": source_publisher,
                    "source_title": source_title,
                    "similarity_label": sim_with_label,
                    "similarity_primary": sim_with_primary,
                    "reasons": reason_list
                })

    print(f"\nSuspicious source correlations detected: {len(suspicious_correlations_list)}")
    for item in suspicious_correlations_list[:25]:
        print(f"\n[Topic {item['topic_index']}] {item['topic_label']}")
        if item['primary_headline']:
            print(f"  Primary: {item['primary_headline']}")
        print(f"  Source: [{item['source_publisher']}] {item['source_title']}")
        print(f"  Reasons: {', '.join(item['reasons'])}")


if __name__ == "__main__":
    audit_keywords_sources()
