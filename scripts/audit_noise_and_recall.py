import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import trends

with open("keywords.json", "r", encoding="utf-8") as f:
    kw_data = json.load(f)

with open("raw_sources.json", "r", encoding="utf-8") as f:
    raw_data = json.load(f)

topics = kw_data.get("topics", [])
news_intel = raw_data.get("news_sources_intel", {})

print(f"Total topics: {len(topics)}")

# 1. Audit Precision (Potential noise in multi-source topics)
print("\n=== AUDITING POTENTIAL PRECISION NOISE ===")
flagged_topics = []
for idx, topic in enumerate(topics):
    sources = topic.get("sources", [])
    if len(sources) <= 1:
        continue
    topic_label = topic.get("label", "")
    primary_title = sources[0].get("title", "")
    for s_idx, source in enumerate(sources[1:], 1):
        s_title = source.get("title", "")
        # Compute similarity
        sim_score = trends.compute_similarity_score_for_correlation(topic_label, s_title)
        
        # Check conflicts
        is_inflation_conflict = trends.check_domestic_inflation_vs_naval_security_conflict(topic_label, s_title)
        is_diplo_conflict = trends.check_diplomatic_talks_vs_oil_market_conflict(topic_label, s_title)
        is_env_conflict = trends.check_environmental_climate_vs_commercial_oil_conflict(topic_label, s_title)
        is_dam_conflict = trends.check_dam_protest_vs_engineering_study_conflict(topic_label, s_title)
        is_media_conflict = trends.check_media_censorship_vs_privacy_conflict(topic_label, s_title)
        is_mil_conflict = trends.check_military_branch_and_domain_conflict(topic_label, s_title)
        
        reasons = []
        if is_inflation_conflict: reasons.append("inflation_vs_naval")
        if is_diplo_conflict: reasons.append("diplo_vs_oil")
        if is_env_conflict: reasons.append("env_vs_oil")
        if is_dam_conflict: reasons.append("dam_protest_vs_study")
        if is_media_conflict: reasons.append("media_censorship_vs_privacy")
        if is_mil_conflict: reasons.append("military_branch_domain")
        if sim_score < 0.35: reasons.append(f"low_sim_{sim_score:.2f}")
        
        if len(reasons) > 0:
            flagged_topics.append({
                "pos": idx + 1,
                "label": topic_label,
                "bad_source": f"[{source.get('source_name')}] {s_title}",
                "reasons": reasons
            })

print(f"Total flagged precision issues: {len(flagged_topics)}")
for item in flagged_topics[:20]:
    print(f"\n[Topic {item['pos']}]: {item['label'][:85]}")
    print(f"  Flagged source: {item['bad_source'][:85]}")
    print(f"  Reasons: {', '.join(item['reasons'])}")

# 2. Audit Recall (Checking if stories reported by 2+ outlets in raw_sources were correctly clustered)
print("\n=== AUDITING RECALL ACROSS RAW SOURCES ===")
clusters = raw_data.get("story_clusters", [])
multi_source_clusters = [c for c in clusters if len(c.get("headlines", [])) > 1]
print(f"Total story clusters: {len(clusters)}")
print(f"Multi-source clusters (2+ headlines): {len(multi_source_clusters)}")

# Check how many multi-source clusters correspond to a multi-source topic in keywords.json
matched_multi_clusters = 0
for cluster in multi_source_clusters:
    rep = cluster.get("representative_headline", "")
    cluster_hls = set(cluster.get("headlines", []))
    # Find in topics
    found_topic = None
    for topic in topics:
        topic_hls = {s.get("title") for s in topic.get("sources", [])}
        if len(cluster_hls.intersection(topic_hls)) >= 2:
            found_topic = topic
            break
    if found_topic:
        matched_multi_clusters += 1

print(f"Multi-source clusters preserved as multi-source topics: {matched_multi_clusters} / {len(multi_source_clusters)} ({matched_multi_clusters/max(1, len(multi_source_clusters))*100:.1f}%)")
