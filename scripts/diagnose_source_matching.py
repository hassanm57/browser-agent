"""
Fast diagnostic script using batch embeddings to inspect candidate headlines
for single-source topics and check for false negatives (missed sources) or false positives (noise).
"""

import os
import sys
import json
import numpy as np

current_script_dir = os.path.dirname(os.path.abspath(__file__))
project_root_dir = os.path.dirname(current_script_dir)
if project_root_dir not in sys.path:
    sys.path.insert(0, project_root_dir)

import trends


def diagnose_matching_fast():
    with open(os.path.join(project_root_dir, "raw_sources.json"), "r", encoding="utf-8") as f:
        raw_data = json.load(f)
    with open(os.path.join(project_root_dir, "keywords.json"), "r", encoding="utf-8") as f:
        kw_data = json.load(f)

    topics = kw_data.get("topics", [])
    raw_meta = raw_data.get("headline_sources_metadata", {})
    all_raw_headlines = list(raw_meta.keys())

    single_source_topics = [t for t in topics if len(t.get("sources", [])) == 1 and not t.get("is_geo_frontpage_topic")]
    print(f"Total topics: {len(topics)}")
    print(f"Total single-source topics: {len(single_source_topics)}")
    print(f"Total raw headlines: {len(all_raw_headlines)}")

    model = trends.get_sentence_transformer_model()
    if model is None:
        print("SentenceTransformer model not available.")
        return

    print("Encoding all raw headlines in batch...")
    raw_vectors = model.encode(all_raw_headlines, normalize_embeddings=True, show_progress_bar=False, batch_size=128)

    sample_topics = single_source_topics[:50]
    sample_topic_labels = [t.get("label", "") for t in sample_topics]
    topic_vectors = model.encode(sample_topic_labels, normalize_embeddings=True, show_progress_bar=False, batch_size=64)

    # Compute cosine similarity matrix: (num_topics, num_raw_headlines)
    sim_matrix = np.dot(topic_vectors, raw_vectors.T)

    near_miss_candidates = []

    for t_idx in range(len(sample_topics)):
        topic = sample_topics[t_idx]
        label = sample_topic_labels[t_idx]
        prim_src = topic.get("sources", [])[0].get("title", "")
        topic_countries = trends.extract_country_actors_from_text(label)
        topic_localities = trends.extract_specific_localities_from_text(label)

        for h_idx in range(len(all_raw_headlines)):
            raw_h = all_raw_headlines[h_idx]
            if raw_h == prim_src:
                continue

            sim = float(sim_matrix[t_idx, h_idx])
            if 0.42 <= sim <= 0.85:
                raw_countries = trends.extract_country_actors_from_text(raw_h)
                raw_localities = trends.extract_specific_localities_from_text(raw_h)

                near_miss_candidates.append({
                    "topic_label": label,
                    "primary_source": prim_src,
                    "candidate_headline": raw_h,
                    "candidate_source": raw_meta.get(raw_h, {}).get("source_name", "Unknown"),
                    "similarity": sim,
                    "topic_countries": list(topic_countries),
                    "candidate_countries": list(raw_countries),
                    "topic_localities": list(topic_localities),
                    "candidate_localities": list(raw_localities)
                })

    print(f"\nFound {len(near_miss_candidates)} candidate pairs (similarity 0.42 - 0.85):")
    near_miss_candidates.sort(key=lambda x: x["similarity"], reverse=True)

    for item in near_miss_candidates[:30]:
        print(f"\n--- Similarity: {item['similarity']:.3f} ---")
        print(f"Topic:     {item['topic_label']}")
        print(f"Primary:   {item['primary_source']}")
        print(f"Candidate: [{item['candidate_source']}] {item['candidate_headline']}")
        print(f"Countries: Topic={item['topic_countries']}, Cand={item['candidate_countries']}")
        print(f"Locality:  Topic={item['topic_localities']}, Cand={item['candidate_localities']}")


if __name__ == "__main__":
    diagnose_matching_fast()
