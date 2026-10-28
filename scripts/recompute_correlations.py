"""
Recomputes story clusters and topic correlations for all current news sources
using the updated NER gazetteers, locality conflict checks, and tightened thresholds.
"""

import sys
import os
import json

current_script_dir = os.path.dirname(os.path.abspath(__file__))
project_root_dir = os.path.dirname(current_script_dir)
if project_root_dir not in sys.path:
    sys.path.insert(0, project_root_dir)

import trends
from app.backend import database as backend_database


def recompute_and_save_pipeline_intelligence():
    raw_sources_path = os.path.join(project_root_dir, "raw_sources.json")
    keywords_path = os.path.join(project_root_dir, "keywords.json")

    with open(raw_sources_path, "r", encoding="utf-8") as f:
        raw_sources_data = json.load(f)

    with open(keywords_path, "r", encoding="utf-8") as f:
        keywords_data = json.load(f)

    # 1. Re-cluster all raw news sources
    print("Re-clustering all raw news sources with updated precision engine...")
    news_intel = raw_sources_data.get("news_sources_intel", {})
    headline_meta_map = raw_sources_data.get("headline_sources_metadata", {})

    print(f"Total sources in news_intel: {len(news_intel)}")
    new_story_clusters = trends.group_headlines_into_story_clusters(
        news_intel,
        similarity_threshold=0.50,
        headline_sources_metadata_map=headline_meta_map
    )

    raw_sources_data["story_clusters"] = new_story_clusters
    trends.global_last_computed_story_clusters = new_story_clusters

    # Save updated raw_sources.json
    with open(raw_sources_path, "w", encoding="utf-8") as f:
        json.dump(raw_sources_data, f, indent=2)
    print(f"Updated {raw_sources_path} with {len(new_story_clusters)} story clusters.")

    # 2. Re-correlate all topics with sources
    print("Re-correlating topics with sources...")
    topics_list = keywords_data.get("topics", [])
    updated_topics = trends.correlate_topics_with_sources(
        topics_list=topics_list,
        headline_sources_metadata_map=headline_meta_map,
        curated_x_sources_tweets=None,
        story_clusters_list=new_story_clusters
    )

    # 3. Topic deduplication using cosine similarity to consolidate multi-outlet reporting
    print("Running topic deduplication...")
    updated_topics = trends.deduplicate_synthesized_topics_using_cosine_similarity(
        topics_list=updated_topics,
        similarity_threshold=0.55
    )

    # 4. Sort by editorial importance and strictly lock Geo TV at position 2
    updated_topics = trends.sort_topics_by_editorial_importance(updated_topics)
    updated_topics = trends.ensure_geo_tv_at_position_two(updated_topics)

    keywords_data["topics"] = updated_topics
    keywords_data["total_topics"] = len(updated_topics)

    # Save updated keywords.json
    with open(keywords_path, "w", encoding="utf-8") as f:
        json.dump(keywords_data, f, indent=2)
    print(f"Updated {keywords_path} with {len(updated_topics)} topics.")

    # 4. Update the latest run in SQLite database with sanitized intelligence data
    # We use update_pipeline_run_intelligence_data so the run's original execution timestamps are not corrupted
    all_runs = backend_database.get_all_pipeline_runs()
    if len(all_runs) > 0:
        latest_run_id = all_runs[0]["id"]
        backend_database.update_pipeline_run_intelligence_data(
            run_identifier=latest_run_id,
            raw_sources_string=json.dumps(raw_sources_data),
            keywords_string=json.dumps(keywords_data),
            log_output_string="Recomputed with precision NER gazetteers and clustering guardrails."
        )
        print(f"Updated SQLite pipeline run #{latest_run_id} with sanitized intelligence without mutating timestamps.")

    # Verify Gwadar topic in updated keywords
    for idx, t in enumerate(updated_topics):
        if "gwadar" in t.get("label", "").lower():
            print(f"\n--- Gwadar Topic Found at Index {idx} ---")
            print("Label:", t.get("label"))
            print(f"Sources Count: {len(t.get('sources', []))}")
            for s in t.get("sources", []):
                print(f"  - [{s.get('source_name')}] {s.get('title')}")


if __name__ == "__main__":
    recompute_and_save_pipeline_intelligence()
