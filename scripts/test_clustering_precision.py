"""
Test script to verify precision of clustering and topic-source correlation.
Specifically validates:
1. Gwadar attack headlines and Karak attack headlines are NOT clustered together.
2. Gwadar topics do not attach Karak sources.
3. Multilateral pacts (e.g. Turkey-Qatar-Indonesia-Pakistan) do not attach Kuwait or Libya pacts.
"""

import sys
import os

# Add parent directory to path so trends can be imported directly
current_script_directory = os.path.dirname(os.path.abspath(__file__))
parent_project_directory = os.path.dirname(current_script_directory)
if parent_project_directory not in sys.path:
    sys.path.insert(0, parent_project_directory)

import trends


def test_gwadar_versus_karak_clustering_separation():
    # Verify that tactical security incidents in distinct districts form separate clusters
    sample_intel_dictionary = {
        "Dawn": [
            "Three terrorists killed as forces foil attack in Gwadar"
        ],
        "Express Tribune": [
            "3 terrorists killed as security forces foil attack on construction camp in Gwadar: state media"
        ],
        "Geo TV": [
            "Four policemen, including DSP CTD, martyred in Karak terrorist attack",
            "4 cops including DSP martyred, 2 terrorists killed during exchange of fire in KP's Karak: police"
        ],
        "The Nation": [
            "Three Militants Killed as Security Forces Foil Attack on Construction Camp in Gwadar"
        ],
        "Pakistan Today": [
            "Two terrorists killed as DSP, SHO among four policemen martyred in Karak Operation",
            "Three militants killed, seven surrounded in ongoing Gwadar operations"
        ],
        "Daily Times": [
            "DSP among four cops martyred, two terrorists killed in Karak attack"
        ]
    }

    resulting_clusters = trends.group_headlines_into_story_clusters(
        sample_intel_dictionary,
        similarity_threshold=0.50
    )

    print(f"Total clusters produced: {len(resulting_clusters)}")
    for cluster_index in range(len(resulting_clusters)):
        cluster_item = resulting_clusters[cluster_index]
        print(f"Cluster {cluster_index} Representative: {cluster_item.get('representative_headline')}")
        for member_headline in cluster_item.get("headlines", []):
            print(f"   - {member_headline}")

    # Assert that no cluster contains both Gwadar and Karak headlines
    for single_cluster in resulting_clusters:
        cluster_headlines = single_cluster.get("headlines", [])
        has_gwadar_mention = False
        has_karak_mention = False
        for single_headline in cluster_headlines:
            headline_lower = single_headline.lower()
            if "gwadar" in headline_lower:
                has_gwadar_mention = True
            if "karak" in headline_lower:
                has_karak_mention = True

        if has_gwadar_mention and has_karak_mention:
            print("FAILED: Cluster contains both Gwadar and Karak headlines!")
            return False

    print("PASSED: Gwadar and Karak cleanly separated into different clusters.")
    return True


def test_country_pact_actor_conflict():
    # Verify that different bilateral agreements do not merge together
    sample_pact_dictionary = {
        "Source A": [
            "Pakistan, Turkiye, Qatar and Indonesia sign pact to bolster defence cooperation"
        ],
        "Source B": [
            "Turkey, Qatar, Pakistan And Indonesia Sign Defence Cooperation Pact To Boost Joint Capabilities"
        ],
        "Source C": [
            "Kuwait-Pakistan Defence Pact: Is a New Gulf Military Alliance Emerging"
        ],
        "Source D": [
            "Pakistani, Libyan commanders discuss increasing military, security cooperation"
        ]
    }

    resulting_pact_clusters = trends.group_headlines_into_story_clusters(
        sample_pact_dictionary,
        similarity_threshold=0.50
    )

    print(f"Total pact clusters produced: {len(resulting_pact_clusters)}")
    for single_cluster in resulting_pact_clusters:
        headlines_list = single_cluster.get("headlines", [])
        has_turkey_or_qatar = False
        has_kuwait = False
        has_libya = False
        for single_headline in headlines_list:
            lower_text = single_headline.lower()
            if "turkiye" in lower_text or "turkey" in lower_text or "qatar" in lower_text:
                has_turkey_or_qatar = True
            if "kuwait" in lower_text:
                has_kuwait = True
            if "libya" in lower_text or "libyan" in lower_text:
                has_libya = True

        if has_turkey_or_qatar and (has_kuwait or has_libya):
            print("FAILED: Multilateral pact cluster merged with Kuwait or Libya!")
            return False

    print("PASSED: Multilateral defense pacts cleanly isolated from separate bilateral talks.")
    return True


def test_casualty_nationality_cluster_merging():
    # Verify that victim/casualty nationalities do not trigger false country conflict
    sample_casualty_dictionary = {
        "Dawn": [
            "Three Pakistani workers killed in Oman industrial explosion"
        ],
        "Reuters": [
            "Oman industrial zone explosion leaves three dead and several injured"
        ],
        "Express Tribune": [
            "Pakistani nationals among victims of Oman plant blast"
        ]
    }

    resulting_casualty_clusters = trends.group_headlines_into_story_clusters(
        sample_casualty_dictionary,
        similarity_threshold=0.50
    )

    print(f"Total casualty clusters produced: {len(resulting_casualty_clusters)}")
    # We expect these 3 headlines to group into 1 cluster because Pakistan is a victim nationality, not a sovereign combatant
    if len(resulting_casualty_clusters) == 1:
        print("PASSED: Casualty nationalities do not cause false country conflict separation.")
        return True
    else:
        print(f"FAILED: Expected 1 cluster, but got {len(resulting_casualty_clusters)} clusters.")
        return False


def test_topic_deduplication_with_locality_protection():
    # Verify that topics with different cities never merge during deduplication,
    # but topics with the same event and locality merge seamlessly
    sample_topics_list = [
        {
            "label": "Three terrorists killed as forces foil attack in Gwadar",
            "terms": ["gwadar", "terrorists killed", "forces foil attack"],
            "sources": [{"title": "Three terrorists killed as forces foil attack in Gwadar", "url": "https://dawn.com/1"}]
        },
        {
            "label": "Four policemen martyred in Karak terrorist attack",
            "terms": ["karak", "dsp martyred", "policemen martyred"],
            "sources": [{"title": "Four policemen martyred in Karak terrorist attack", "url": "https://geo.tv/1"}]
        },
        {
            "label": "DPM Ishaq Dar departs for Istanbul ahead of R-4 bloc diplomatic talks",
            "terms": ["dpm dar", "istanbul", "r4 bloc", "diplomatic talks"],
            "sources": [{"title": "DPM Ishaq Dar departs for Istanbul ahead of R-4 bloc", "url": "https://dawn.com/2"}]
        },
        {
            "label": "Turkish foreign minister to host top diplomats in R-4 Istanbul meeting",
            "terms": ["turkish foreign minister", "istanbul", "r-4 meeting"],
            "sources": [{"title": "Turkish foreign minister to host top diplomats in R-4 meeting in Istanbul", "url": "https://tribune.com.pk/2"}]
        }
    ]

    deduped_topics = trends.deduplicate_synthesized_topics_using_cosine_similarity(
        sample_topics_list,
        similarity_threshold=0.55
    )

    print(f"Topics before deduplication: {len(sample_topics_list)}, after deduplication: {len(deduped_topics)}")

    # We expect exactly 3 topics:
    # 1. Gwadar topic (preserved)
    # 2. Karak topic (preserved, must NOT merge with Gwadar)
    # 3. Merged Istanbul R-4 topic (Dawn + Tribune sources merged)
    has_gwadar_topic = False
    has_karak_topic = False
    has_istanbul_topic = False
    istanbul_sources_count = 0

    for single_topic in deduped_topics:
        lbl_lower = single_topic.get("label", "").lower()
        if "gwadar" in lbl_lower:
            has_gwadar_topic = True
        if "karak" in lbl_lower:
            has_karak_topic = True
        if "istanbul" in lbl_lower:
            has_istanbul_topic = True
            istanbul_sources_count = len(single_topic.get("sources", []))

    if has_gwadar_topic and has_karak_topic and has_istanbul_topic and istanbul_sources_count >= 2 and len(deduped_topics) == 3:
        print("PASSED: Topic deduplication cleanly merges same-city topics and isolates disjoint-city topics.")
        return True
    else:
        print(f"FAILED: Topic deduplication returned unexpected state (gwadar: {has_gwadar_topic}, karak: {has_karak_topic}, istanbul: {has_istanbul_topic}, istanbul_sources: {istanbul_sources_count})")
        return False


def test_roundup_and_digest_exclusion():
    # Verify that multi-story roundups, newsletters, and podcasts are excluded from clustering
    test_roundup_headlines = [
        "10/25/26 National Security and Korean News and Commentary",
        "Bunker Talk: Let's Talk About All The Things We Did And Didn't Cover This Week",
        "Podcast: Hello MAX 10, Auf Wiedersehen A346 - Aviation Week",
        "Week in Review: Middle East Diplomatic Maneuvers"
    ]
    test_legitimate_headlines = [
        "North Korea tests submarine-launched cruise missile in East Sea",
        "US and Denmark sign bilateral defense pact for joint military training"
    ]

    for roundup_hl in test_roundup_headlines:
        if not trends.is_roundup_or_newsletter_title(roundup_hl):
            print(f"FAILED: Expected roundup detector to flag: {roundup_hl}")
            return False

    for legit_hl in test_legitimate_headlines:
        if trends.is_roundup_or_newsletter_title(legit_hl):
            print(f"FAILED: Legitimate headline erroneously flagged as roundup: {legit_hl}")
            return False

    # Verify clustering exclusion
    sample_cluster_dict = {
        "Source A": ["North Korea tests submarine-launched cruise missile in East Sea"],
        "Source B": ["10/25/26 National Security and Korean News and Commentary"],
        "Source C": ["North Korea conducts test of new strategic cruise missile: KCNA"]
    }
    resulting_clusters = trends.group_headlines_into_story_clusters(sample_cluster_dict, similarity_threshold=0.50)

    for cluster in resulting_clusters:
        for headline in cluster.get("headlines", []):
            if "National Security and Korean News" in headline:
                print("FAILED: Digest roundup headline was included in story clusters!")
                return False

    print("PASSED: Multi-story roundups and newsletters are cleanly excluded from clustering.")
    return True


def test_military_branch_and_domain_conflict():
    # Verify that distinct military service branches (e.g. Marine Corps vs Army)
    # and distinct domains (e.g. naval anti-ship missile vs cyber) do not falsely cluster
    marine_headline = "U.S. Marine Corps Stands Up First NMESIS Anti-ship Missile Battalion"
    army_cyber_headline = "US Army to stand up second expeditionary cyber battalion in coming months"
    marine_second_headline = "Marine Corps Battalion Redesignates as First Medium Missile Battalion"

    # Branch and domain conflict must be detected between Marine Corps anti-ship and Army cyber
    if not trends.check_military_branch_and_domain_conflict(marine_headline, army_cyber_headline):
        print("FAILED: Expected military branch and domain conflict to be True between Marines and Army cyber!")
        return False

    # Legitimate same-service headlines must NOT conflict
    if trends.check_military_branch_and_domain_conflict(marine_headline, marine_second_headline):
        print("FAILED: Erroneously detected conflict between two Marine Corps missile battalion headlines!")
        return False

    # Verify clustering isolation
    sample_branch_dict = {
        "Source A": [marine_headline],
        "Source B": [army_cyber_headline],
        "Source C": [marine_second_headline]
    }
    resulting_clusters = trends.group_headlines_into_story_clusters(sample_branch_dict, similarity_threshold=0.50)

    # We expect 2 separate clusters: 1 for Marine missile battalion, 1 for Army cyber battalion
    for cluster in resulting_clusters:
        headlines = cluster.get("headlines", [])
        has_marines = False
        has_army_cyber = False
        for hl in headlines:
            if "Marine Corps" in hl:
                has_marines = True
            if "cyber battalion" in hl:
                has_army_cyber = True
        if has_marines and has_army_cyber:
            print("FAILED: Marine Corps anti-ship battalion and Army cyber battalion merged into the same cluster!")
            return False

    print("PASSED: Military branch and tactical domain conflicts are cleanly isolated into separate clusters.")
    return True


def test_geo_position_two_duplicate_purging_and_source_consolidation():
    # Verify that ensure_geo_tv_at_position_two guarantees:
    # 1. Geo TV topic is strictly at index 1 (Position 2)
    # 2. Any duplicate topic sharing the exact breaking event is purged from topics_list
    # 3. Sources from the duplicate topic are seamlessly merged into Position 2
    mock_topics_input = [
        {
            "label": "Asim Munir heads to Tehran for high-level Makkah Pact talks",
            "tier": 1,
            "sources": [{"title": "Asim Munir in Tehran", "url": "https://dawn.com/munir"}]
        },
        {
            "label": "Saudi-led coalition says it struck Houthi missile launchers, storage facilities in Yemen",
            "is_geo_frontpage_topic": True,
            "is_live_breaking_banner": True,
            "tier": 1,
            "sources": [
                {
                    "title": "Saudi-led coalition says it struck Houthi missile launchers",
                    "source_name": "Geo TV Front Page",
                    "url": "https://www.geo.tv/liveblog/israeliran-war-live-updates"
                }
            ]
        },
        {
            "label": "Saudi-led coalition says it struck Houthi missile launchers, storage facilities in Yemen",
            "tier": 2,
            "sources": [
                {
                    "title": "US orders embassy staff to leave Saudi Arabia amid escalating Houthi strikes",
                    "source_name": "Geo TV",
                    "url": "https://geo.tv/us-orders"
                },
                {
                    "title": "Dawn of Yemen Offensive Sees 753 Strikes",
                    "source_name": "Indian Defence News",
                    "url": "https://indiandefencenews.info/yemen-strikes"
                }
            ]
        },
        {
            "label": "Former army chief Abdul Waheed Kakar passes away in Rawalpindi",
            "tier": 2,
            "sources": [{"title": "Former army chief dies", "url": "https://dawn.com/kakar"}]
        }
    ]

    result_topics = trends.ensure_geo_tv_at_position_two(mock_topics_input)

    # Topic at index 1 must be Geo TV Topic 2
    if len(result_topics) != 3:
        print(f"FAILED: Expected 3 topics after deduplicating Geo TV topic, but got {len(result_topics)}!")
        return False

    position_two_topic = result_topics[1]
    if not position_two_topic.get("is_geo_frontpage_topic"):
        print("FAILED: Topic at index 1 is not the Geo TV front page topic!")
        return False

    # Check sources merged into Position 2
    pos_two_sources = position_two_topic.get("sources", [])
    has_geo_front = False
    has_geo_us_orders = False
    has_indian_defence = False
    for single_source in pos_two_sources:
        src_url = single_source.get("url", "")
        if "israeliran-war-live-updates" in src_url:
            has_geo_front = True
        if "us-orders" in src_url:
            has_geo_us_orders = True
        if "yemen-strikes" in src_url:
            has_indian_defence = True

    if not (has_geo_front and has_geo_us_orders and has_indian_defence):
        print(f"FAILED: Sources were not properly consolidated into Position 2: {pos_two_sources}")
        return False

    # Check that position 3 is Abdul Waheed Kakar, NOT duplicate Saudi coalition
    position_three_label = result_topics[2].get("label", "")
    if "Abdul Waheed Kakar" not in position_three_label:
        print(f"FAILED: Topic at index 2 should be Abdul Waheed Kakar, but got: {position_three_label}")
        return False

    print("PASSED: Geo TV Position 2 successfully purges duplicate breaking topics and merges their sources.")
    return True


def test_correlate_topics_with_cluster_members_country_actors():
    # Verify that correlate_topics_with_sources safely evaluates cluster member country actors
    # without raising UnboundLocalError on cluster_countries or attaching incompatible countries
    sample_topic = {
        "label": "Pakistan and Iran agree to strengthen border security and trade",
        "tier": 1,
        "terms": ["pakistan", "iran", "border security", "trade"],
        "sources": []
    }

    primary_headline = "Pakistan and Iran agree to strengthen border security and trade"
    cluster_member_matching = "Tehran and Islamabad hold joint border security talks"
    cluster_member_incompatible = "China and Russia conduct joint naval patrol in Sea of Japan"

    mock_story_clusters = [
        {
            "cluster_id": 1,
            "representative_headline": primary_headline,
            "headlines": [
                primary_headline,
                cluster_member_matching,
                cluster_member_incompatible
            ],
            "articles": [
                {"headline": primary_headline, "source_name": "Dawn", "url": "https://dawn.com/1"},
                {"headline": cluster_member_matching, "source_name": "Geo TV", "url": "https://geo.tv/2"},
                {"headline": cluster_member_incompatible, "source_name": "Reuters", "url": "https://reuters.com/3"}
            ]
        }
    ]

    mock_headline_meta_map = {
        primary_headline: {"source_name": "Dawn", "url": "https://dawn.com/1"},
        cluster_member_matching: {"source_name": "Geo TV", "url": "https://geo.tv/2"},
        cluster_member_incompatible: {"source_name": "Reuters", "url": "https://reuters.com/3"}
    }

    try:
        correlated_topics = trends.correlate_topics_with_sources(
            topics_list=[sample_topic],
            headline_sources_metadata_map=mock_headline_meta_map,
            story_clusters_list=mock_story_clusters
        )
    except Exception as runtime_error:
        print(f"FAILED: correlate_topics_with_sources raised an unhandled exception: {runtime_error}")
        return False

    if len(correlated_topics) == 0:
        print("FAILED: No correlated topics returned!")
        return False

    attached_sources = correlated_topics[0].get("sources", [])
    has_china_russia = False
    for single_source in attached_sources:
        source_title_lower = single_source.get("title", "").lower()
        if "china and russia" in source_title_lower:
            has_china_russia = True

    if has_china_russia:
        print("FAILED: Incompatible China-Russia cluster member was wrongfully attached to Pakistan-Iran topic!")
        return False

    print("PASSED: Cluster member country actor validation runs cleanly without UnboundLocalError.")
    return True


def test_bidirectional_naval_vs_inflation_conflict():
    # Verify that naval military actions and domestic inflation/economic complaints do not cluster,
    # regardless of which headline is passed first or second.
    naval_security_headline = "US Navy destroyer intercepts missile attack in Red Sea and Strait of Hormuz"
    domestic_inflation_headline = "US Congressman Suhas Subramanyam calls for end to Iran war to curb domestic inflation"

    forward_conflict_result = trends.check_domestic_inflation_vs_naval_security_conflict(
        domestic_inflation_headline,
        naval_security_headline
    )
    reverse_conflict_result = trends.check_domestic_inflation_vs_naval_security_conflict(
        naval_security_headline,
        domestic_inflation_headline
    )

    if not forward_conflict_result:
        print("FAILED: check_domestic_inflation_vs_naval_security_conflict failed in forward direction!")
        return False

    if not reverse_conflict_result:
        print("FAILED: check_domestic_inflation_vs_naval_security_conflict failed in reverse direction!")
        return False

    print("PASSED: Bidirectional naval security vs domestic inflation conflict correctly detected.")
    return True


def test_geo_liveblog_sub_article_filtering():
    # Verify that the Geo TV Front Page breaking topic preserves its main liveblog
    # and relevant military updates, but filters out completely unrelated sub-articles
    # such as Israeli domestic elections or Yemen internal skirmishes.
    main_geo_topic = {
        "label": "US plans 'short, intense' military campaign against Iran after midterm elections",
        "category": "defense",
        "is_geo_frontpage_topic": True,
        "is_live_breaking_banner": True,
        "tier": 1,
        "sources": [
            {
                "title": "US plans 'short, intense' military campaign against Iran after midterm elections",
                "source_name": "Geo TV Front Page",
                "url": "https://www.geo.tv/liveblog/israeliran-war-live-updates"
            },
            {
                "title": "US military assets mobilize in Gulf ahead of planned Iran operations",
                "source_name": "Geo TV Liveblog",
                "url": "https://www.geo.tv/latest/688001-us-mobilizes-assets"
            },
            {
                "title": "Netanyahu, Eisenkot stake rival claims to lead Israel after deadlocked vote",
                "source_name": "Geo TV Liveblog",
                "url": "https://www.geo.tv/latest/688002-netanyahu-eisenkot-deadlock"
            },
            {
                "title": "Yemen's army accuses Houthis of disfiguring soldiers' bodies",
                "source_name": "Geo TV Liveblog",
                "url": "https://www.geo.tv/latest/688003-yemen-army-accuses-houthis"
            }
        ]
    }

    mock_metadata = {
        "US plans 'short, intense' military campaign against Iran after midterm elections": {
            "source_name": "Geo TV",
            "url": "https://www.geo.tv/liveblog/israeliran-war-live-updates"
        }
    }

    correlated_topics = trends.correlate_topics_with_sources(
        topics_list=[main_geo_topic],
        headline_sources_metadata_map=mock_metadata
    )

    if len(correlated_topics) == 0:
        print("FAILED: No correlated topics returned for Geo Front Page!")
        return False

    final_sources = correlated_topics[0].get("sources", [])
    attached_titles = [s.get("title") for s in final_sources]

    # Verify that unrelated articles are NOT present
    for title in attached_titles:
        title_lower = title.lower()
        if "netanyahu" in title_lower or "eisenkot" in title_lower or "disfiguring" in title_lower:
            print(f"FAILED: Unrelated sub-article was not filtered out: {title}")
            return False

    # Verify that the main anchor source is preserved
    has_anchor = False
    for title in attached_titles:
        if "military campaign against iran" in title.lower():
            has_anchor = True
            break

    if not has_anchor:
        print("FAILED: Main anchor headline was unexpectedly removed!")
        return False

    print("PASSED: Unrelated liveblog sub-articles successfully filtered from Geo Front Page topic.")
    return True


def test_tier_2_cross_cluster_candidate_matching():
    # Verify that a Tier 2 topic with a single source is able to find and attach
    # high-similarity matching articles from other outlets when they cover the exact same event.
    sample_tier_2_topic = {
        "label": "Saudi’s Risky Houthi Gamble: Tehran Talks, Pakistani General, And A $1 Billion Houthi Package",
        "tier": 2,
        "source_headline": "Saudi’s Risky Houthi Gamble: Tehran Talks, Pakistani General, And A $1 Billion Houthi Package",
        "sources": [
            {
                "title": "Saudi’s Risky Houthi Gamble: Tehran Talks, Pakistani General, And A $1 Billion Houthi Package",
                "source_name": "The Diplomat",
                "url": "https://thediplomat.com/2026/10/saudi-houthi-gamble"
            }
        ]
    }

    mock_metadata = {
        "Saudi’s Risky Houthi Gamble: Tehran Talks, Pakistani General, And A $1 Billion Houthi Package": {
            "source_name": "The Diplomat",
            "url": "https://thediplomat.com/2026/10/saudi-houthi-gamble"
        },
        "Saudi Arabia offered Houthis $1 billion in Iran-mediated ceasefire proposal: Report | World News": {
            "source_name": "Hindustan Times",
            "url": "https://hindustantimes.com/world-news/saudi-houthis-1-billion"
        },
        "Unrelated Story: Japan unveils new high-speed bullet train line": {
            "source_name": "Japan Times",
            "url": "https://japantimes.co.jp/train"
        }
    }

    correlated_topics = trends.correlate_topics_with_sources(
        topics_list=[sample_tier_2_topic],
        headline_sources_metadata_map=mock_metadata
    )

    if len(correlated_topics) == 0:
        print("FAILED: No correlated topics returned for Tier 2 candidate matching!")
        return False

    sources = correlated_topics[0].get("sources", [])
    attached_titles = [s.get("title") for s in sources]

    # Verify that the high-similarity Hindustan Times sister article was attached
    has_ht_article = False
    for title in attached_titles:
        if "1 billion in iran-mediated ceasefire proposal" in title.lower():
            has_ht_article = True
            break

    if not has_ht_article:
        print("FAILED: Hindustan Times sister article was not attached to Tier 2 topic!")
        return False

    # Verify that the unrelated Japan story was NOT attached
    has_japan_article = False
    for title in attached_titles:
        if "bullet train" in title.lower():
            has_japan_article = True
            break

    if has_japan_article:
        print("FAILED: Unrelated Japan story was wrongfully attached to Saudi-Houthi topic!")
        return False

    print("PASSED: Verified cross-cluster candidate matching successfully attached sister article to Tier 2 topic.")
    return True


def test_institutional_defense_apparatus_country_extraction():
    # Verify that defense apparatus, leadership titles, and institutional organs
    # correctly map to their sovereign nation actors so country conflict checks are accurate.
    pentagon_headline = "Pentagon estimates Iran war bill exceeds 47 billion dollars"
    extracted_us_iran = trends.extract_country_actors_from_text(pentagon_headline)
    if "us" not in extracted_us_iran or "iran" not in extracted_us_iran:
        print(f"FAILED: Pentagon headline did not detect us and iran! Detected: {extracted_us_iran}")
        return False

    raksha_headline = "Raksha Mantri reviews border security readiness"
    extracted_india = trends.extract_country_actors_from_text(raksha_headline)
    if "india" not in extracted_india:
        print(f"FAILED: Raksha Mantri headline did not detect india! Detected: {extracted_india}")
        return False

    kremlin_headline = "Kremlin issues statement on diplomatic talks"
    extracted_russia = trends.extract_country_actors_from_text(kremlin_headline)
    if "russia" not in extracted_russia:
        print(f"FAILED: Kremlin headline did not detect russia! Detected: {extracted_russia}")
        return False

    idf_headline = "IDF conducts airstrikes following border incident"
    extracted_israel = trends.extract_country_actors_from_text(idf_headline)
    if "israel" not in extracted_israel:
        print(f"FAILED: IDF headline did not detect israel! Detected: {extracted_israel}")
        return False

    pla_headline = "PLA naval taskforce enters Taiwan Strait"
    extracted_china_taiwan = trends.extract_country_actors_from_text(pla_headline)
    if "china" not in extracted_china_taiwan or "taiwan" not in extracted_china_taiwan:
        print(f"FAILED: PLA headline did not detect china and taiwan! Detected: {extracted_china_taiwan}")
        return False

    print("PASSED: Institutional defense apparatus terms correctly extract sovereign country actors.")
    return True


def test_asymmetric_country_actor_sister_article_attachment():
    # Verify that a sister headline with zero conflicting countries and high semantic similarity
    # successfully attaches to a multi-country topic instead of being dropped.
    sample_multi_country_topic = {
        "label": "US estimates Iran war cost could exceed $47 billion in prolonged conflict",
        "topic": "US-Iran War Cost Estimate",
        "sources": [
            {
                "title": "US estimates Iran war cost could exceed $47 billion in prolonged conflict",
                "url": "https://www.reuters.com/world/us-iran-war-cost-47bn",
                "source_name": "Reuters"
            }
        ]
    }

    mock_metadata = {
        "Iran war bill could cross $47 billion: report": {
            "source_name": "Geo TV",
            "title": "Iran war bill could cross $47 billion: report",
            "url": "https://www.geo.tv/world/iran-war-bill-cross-47bn",
            "country": "international"
        },
        "Russia and China finalize Power of Siberia gas transit route": {
            "source_name": "Dawn",
            "title": "Russia and China finalize Power of Siberia gas transit route",
            "url": "https://www.dawn.com/news/china-russia-gas-pipeline",
            "country": "international"
        }
    }

    correlated_topics = trends.correlate_topics_with_sources(
        topics_list=[sample_multi_country_topic],
        headline_sources_metadata_map=mock_metadata
    )

    if len(correlated_topics) == 0:
        print("FAILED: No correlated topics returned for asymmetric country test!")
        return False

    sources = correlated_topics[0].get("sources", [])
    attached_titles = [s.get("title") for s in sources]

    # Verify that the Geo TV sister headline was attached
    has_geo_article = False
    for title in attached_titles:
        if "iran war bill could cross" in title.lower():
            has_geo_article = True
            break

    if not has_geo_article:
        print("FAILED: Sister headline with zero conflicting countries was not attached to multi-country topic!")
        return False

    # Verify that the conflicting Russia-China story was NOT attached
    has_russia_china = False
    for title in attached_titles:
        if "siberia gas transit" in title.lower():
            has_russia_china = True
            break

    if has_russia_china:
        print("FAILED: Conflicting Russia-China headline was wrongfully attached!")
        return False

    print("PASSED: Zero-conflict sister headline with high similarity attaches cleanly to multi-country topic.")
    return True


def test_apostrophe_and_contraction_preservation_in_queries():
    # Verify that contractions and apostrophes are cleanly preserved and never split into separate fluff words
    headline_with_curly_quotes = (
        "‘We’re technology-savvy’: DG ISPR says Pakistan ahead of India, "
        "Afghan Taliban in operational readiness"
    )
    terms_list = [
        "dg ispr pakistan technology-savvy ahead india",
        "dg ispr pakistan india afghan taliban",
        "dg ispr pakistan taliban operational readiness"
    ]
    extracted_query = trends.extract_high_action_words_for_query(
        label_text_string=headline_with_curly_quotes,
        terms_list=terms_list
    )

    if "We re" in extracted_query:
        print(f"FAILED: Contraction was improperly split into 'We re': {extracted_query!r}")
        return False

    if "We're" not in extracted_query:
        print(f"FAILED: 'We\\'re' was not preserved in query: {extracted_query!r}")
        return False

    # Verify possessives like Pakistan's or Israel's
    possessive_headline = "Pakistan's air force intercepts hostile surveillance drone"
    possessive_query = trends.extract_high_action_words_for_query(possessive_headline)
    if "Pakistan's" not in possessive_query:
        print(f"FAILED: Possessive 'Pakistan\\'s' was lost: {possessive_query!r}")
        return False

    # Verify repair helper
    test_repair_cases = [
        ("We re technology-savvy DG ISPR", "We're technology-savvy DG ISPR"),
        ("don t launch missile", "don't launch missile"),
        ("it s operational", "it's operational"),
        ("Pakistan ' s defense", "Pakistan's defense")
    ]
    for broken_input, expected_repair in test_repair_cases:
        actual_repair = trends.repair_split_contractions_and_apostrophes(broken_input)
        if actual_repair != expected_repair:
            print(f"FAILED: repair_split_contractions_and_apostrophes({broken_input!r}) -> {actual_repair!r}, expected {expected_repair!r}")
            return False

    print("PASSED: English contractions and apostrophes are cleanly preserved in search queries.")
    return True


if __name__ == "__main__":
    first_test_passed = test_gwadar_versus_karak_clustering_separation()
    second_test_passed = test_country_pact_actor_conflict()
    third_test_passed = test_casualty_nationality_cluster_merging()
    fourth_test_passed = test_topic_deduplication_with_locality_protection()
    fifth_test_passed = test_roundup_and_digest_exclusion()
    sixth_test_passed = test_military_branch_and_domain_conflict()
    seventh_test_passed = test_geo_position_two_duplicate_purging_and_source_consolidation()
    eighth_test_passed = test_correlate_topics_with_cluster_members_country_actors()
    ninth_test_passed = test_bidirectional_naval_vs_inflation_conflict()
    tenth_test_passed = test_geo_liveblog_sub_article_filtering()
    eleventh_test_passed = test_tier_2_cross_cluster_candidate_matching()
    twelfth_test_passed = test_institutional_defense_apparatus_country_extraction()
    thirteenth_test_passed = test_asymmetric_country_actor_sister_article_attachment()
    fourteenth_test_passed = test_apostrophe_and_contraction_preservation_in_queries()

    if (first_test_passed and second_test_passed and third_test_passed and
            fourth_test_passed and fifth_test_passed and sixth_test_passed and
            seventh_test_passed and eighth_test_passed and ninth_test_passed and
            tenth_test_passed and eleventh_test_passed and twelfth_test_passed and
            thirteenth_test_passed and fourteenth_test_passed):
        print("\nALL PRECISION CLUSTERING TESTS PASSED SUCCESSFULLY!")
        sys.exit(0)
    else:
        print("\nTESTS FAILED!")
        sys.exit(1)
