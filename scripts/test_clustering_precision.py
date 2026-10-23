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


if __name__ == "__main__":
    first_test_passed = test_gwadar_versus_karak_clustering_separation()
    second_test_passed = test_country_pact_actor_conflict()

    if first_test_passed and second_test_passed:
        print("\nALL PRECISION CLUSTERING TESTS PASSED SUCCESSFULLY!")
        sys.exit(0)
    else:
        print("\nTESTS FAILED!")
        sys.exit(1)
