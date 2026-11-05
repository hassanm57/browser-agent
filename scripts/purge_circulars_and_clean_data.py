import os
import sys
import json
import sqlite3

# Ensure UTF-8 output encoding for Windows consoles
sys.stdout.reconfigure(encoding='utf-8')

# Add parent directory to path so trends can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import trends

def clean_topic_list(topic_objects_list):
    # Procedurally cleans a list of topic dictionaries by:
    # 1. Dropping navigation, tagline, letterhead, and circular noise topics.
    # 2. Stripping trailing web domain suffixes (such as '- mod.gov.in') from labels and source headlines.
    # 3. Regenerating clean boolean queries if they contained domain names.
    cleaned_topics_list = []
    discarded_topics_count = 0

    for single_topic_dictionary in topic_objects_list:
        original_topic_label = single_topic_dictionary.get("label", "")
        original_source_headline = single_topic_dictionary.get("source_headline", "")

        # Check if the topic label is noise
        is_label_noise = (
            trends.is_navigation_or_tagline_noise(original_topic_label) or
            trends.is_topic_irrelevant_noise(original_topic_label)
        )
        
        # Check if source headline is noise
        is_source_noise = trends.is_navigation_or_tagline_noise(original_source_headline) if original_source_headline else False

        if is_label_noise or is_source_noise:
            discarded_topics_count = discarded_topics_count + 1
            continue

        # Clean trailing domain suffixes from topic label and source headline
        cleaned_topic_label = trends.clean_headline_for_topic_label(original_topic_label)
        cleaned_source_headline = trends.clean_and_sanitize_raw_headline(original_source_headline)

        single_topic_dictionary["label"] = cleaned_topic_label
        if original_source_headline:
            single_topic_dictionary["source_headline"] = cleaned_source_headline

        # Regenerate query if it previously contained domain tokens
        existing_query_string = single_topic_dictionary.get("boolean_query", "")
        if "mod.gov" in existing_query_string.lower() or "pib" in existing_query_string.lower() or "nic.in" in existing_query_string.lower():
            single_topic_dictionary["boolean_query"] = trends.extract_high_action_words_for_query(
                cleaned_topic_label,
                existing_query_string,
                single_topic_dictionary.get("terms", []),
                cleaned_source_headline
            )

        cleaned_topics_list.append(single_topic_dictionary)

    return cleaned_topics_list, discarded_topics_count


def clean_raw_sources_dictionary(raw_sources_data):
    # Procedurally cleans raw_sources.json data:
    # 1. Filters news_sources_intel headlines to remove letterheads and circulars.
    # 2. Strips trailing domain suffixes from surviving headlines.
    # 3. Filters story_clusters to drop junk letterhead clusters.
    if not isinstance(raw_sources_data, dict):
        return raw_sources_data

    # Clean news_sources_intel
    news_sources_intel = raw_sources_data.get("news_sources_intel", {})
    cleaned_news_sources_intel = {}
    for source_name_key in news_sources_intel:
        headlines_list = news_sources_intel[source_name_key]
        cleaned_headlines_list = []
        for raw_headline_string in headlines_list:
            if trends.is_navigation_or_tagline_noise(raw_headline_string):
                continue
            sanitized_headline = trends.clean_and_sanitize_raw_headline(raw_headline_string)
            if sanitized_headline and sanitized_headline not in cleaned_headlines_list:
                cleaned_headlines_list.append(sanitized_headline)
        cleaned_news_sources_intel[source_name_key] = cleaned_headlines_list
    raw_sources_data["news_sources_intel"] = cleaned_news_sources_intel

    # Clean story_clusters
    story_clusters_list = raw_sources_data.get("story_clusters", [])
    cleaned_story_clusters_list = []
    for cluster_item in story_clusters_list:
        representative_headline = cluster_item.get("representative_headline", "")
        if trends.is_navigation_or_tagline_noise(representative_headline):
            continue
        cleaned_representative = trends.clean_and_sanitize_raw_headline(representative_headline)
        cluster_item["representative_headline"] = cleaned_representative

        # Also clean individual headlines in the cluster
        raw_cluster_headlines = cluster_item.get("headlines", [])
        cleaned_cluster_headlines = []
        for single_cluster_headline in raw_cluster_headlines:
            if not trends.is_navigation_or_tagline_noise(single_cluster_headline):
                cleaned_cluster_headlines.append(trends.clean_and_sanitize_raw_headline(single_cluster_headline))
        cluster_item["headlines"] = cleaned_cluster_headlines

        cleaned_story_clusters_list.append(cluster_item)
    raw_sources_data["story_clusters"] = cleaned_story_clusters_list

    return raw_sources_data


def process_all_files_and_database():
    print("[1] Purging and cleaning keywords.json...")
    with open("keywords.json", "r", encoding="utf-8") as keywords_file:
        keywords_payload = json.load(keywords_file)

    original_topics_list = keywords_payload.get("topics", [])
    cleaned_topics, discarded_count = clean_topic_list(original_topics_list)
    keywords_payload["topics"] = cleaned_topics
    keywords_payload["total_topics"] = len(cleaned_topics)

    with open("keywords.json", "w", encoding="utf-8") as keywords_file:
        json.dump(keywords_payload, keywords_file, indent=2, ensure_ascii=False)
    print(f"  -> Cleaned keywords.json: retained {len(cleaned_topics)} topics (discarded {discarded_count} noise topics).")

    print("[2] Purging and cleaning raw_sources.json...")
    with open("raw_sources.json", "r", encoding="utf-8") as raw_sources_file:
        raw_sources_payload = json.load(raw_sources_file)

    cleaned_raw_sources = clean_raw_sources_dictionary(raw_sources_payload)
    with open("raw_sources.json", "w", encoding="utf-8") as raw_sources_file:
        json.dump(cleaned_raw_sources, raw_sources_file, indent=2, ensure_ascii=False)
    print("  -> Cleaned raw_sources.json successfully.")

    print("[3] Cleaning SQLite database intelligence_records.db...")
    database_file_path = os.path.join("app", "backend", "intelligence_records.db")
    if os.path.exists(database_file_path):
        connection = sqlite3.connect(database_file_path)
        cursor = connection.cursor()

        # Update pipeline_runs
        cursor.execute("SELECT id, keywords_json, raw_sources_json FROM pipeline_runs WHERE keywords_json IS NOT NULL")
        all_runs = cursor.fetchall()
        for run_id, run_keywords_text, run_raw_sources_text in all_runs:
            try:
                run_keywords_payload = json.loads(run_keywords_text)
                if isinstance(run_keywords_payload, dict) and "topics" in run_keywords_payload:
                    run_topics = run_keywords_payload["topics"]
                    cleaned_run_topics, _ = clean_topic_list(run_topics)
                    run_keywords_payload["topics"] = cleaned_run_topics
                    run_keywords_payload["total_topics"] = len(cleaned_run_topics)
                    updated_keywords_text = json.dumps(run_keywords_payload, ensure_ascii=False)
                elif isinstance(run_keywords_payload, list):
                    cleaned_run_topics, _ = clean_topic_list(run_keywords_payload)
                    updated_keywords_text = json.dumps(cleaned_run_topics, ensure_ascii=False)
                else:
                    updated_keywords_text = run_keywords_text

                # Update raw sources if present
                updated_raw_sources_text = run_raw_sources_text
                if run_raw_sources_text:
                    run_raw_sources_payload = json.loads(run_raw_sources_text)
                    cleaned_run_raw_sources = clean_raw_sources_dictionary(run_raw_sources_payload)
                    updated_raw_sources_text = json.dumps(cleaned_run_raw_sources, ensure_ascii=False)

                cursor.execute("""
                    UPDATE pipeline_runs
                    SET keywords_json = ?, raw_sources_json = ?
                    WHERE id = ?
                """, (updated_keywords_text, updated_raw_sources_text, run_id))
            except Exception as update_error:
                print(f"  Warning: Failed to update run #{run_id}: {update_error}")

        # Clean articles_history
        cursor.execute("SELECT id, headline_text FROM articles_history")
        articles = cursor.fetchall()
        deleted_article_ids = []
        updated_articles = []
        for article_id, headline_text in articles:
            if trends.is_navigation_or_tagline_noise(headline_text):
                deleted_article_ids.append(article_id)
            else:
                cleaned_headline_text = trends.clean_and_sanitize_raw_headline(headline_text)
                if cleaned_headline_text != headline_text:
                    updated_articles.append((cleaned_headline_text, article_id))

        for article_id_to_delete in deleted_article_ids:
            cursor.execute("DELETE FROM articles_history WHERE id = ?", (article_id_to_delete,))
        for new_headline_text, article_id_to_update in updated_articles:
            cursor.execute("UPDATE articles_history SET headline_text = ? WHERE id = ?", (new_headline_text, article_id_to_update))

        connection.commit()
        connection.close()
        print(f"  -> Cleaned SQLite DB: updated pipeline runs, deleted {len(deleted_article_ids)} noise articles, updated {len(updated_articles)} articles.")

    print("\nPurge and data cleaning completed successfully!")

if __name__ == "__main__":
    process_all_files_and_database()
