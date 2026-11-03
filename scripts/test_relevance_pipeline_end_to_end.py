import sys
import os
import json

# Add parent directory to path so trends can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import trends

def test_noise_filtering():
    print("[1] Testing noise filtering rules...")
    sports_cases = [
        "IND vs NZ: Shreyas Iyer blames bowling & fielding after India's back-to-back losses",
        "IPL 2026 auction: franchises finalize retained players and purse balance",
        "BCCI announces squad for upcoming test series against Australia"
    ]
    for headline in sports_cases:
        is_filtered = trends.is_entertainment_or_lifestyle_noise(headline)
        assert is_filtered is True, f"Failed to filter sports headline: {headline}"

    food_cases = [
        "Mutton Kunna Recipe | Lunch & Dinner - Food Tribune",
        "Authentic Chicken Biryani Recipe for Festive Dinners",
        "Traditional Dum Pukht Cooking Techniques Explained"
    ]
    for headline in food_cases:
        is_filtered = trends.is_entertainment_or_lifestyle_noise(headline)
        assert is_filtered is True, f"Failed to filter culinary headline: {headline}"

    tagline_cases = [
        "Daily Times - Latest Pakistan News, World, Business, Sports, Lifestyle"
    ]
    for headline in tagline_cases:
        is_filtered = trends.is_navigation_or_tagline_noise(headline)
        assert is_filtered is True, f"Failed to filter tagline headline: {headline}"

    print("  -> Noise filtering tests passed!")

def test_query_place_names():
    print("[2] Testing query place name preservation...")
    # Test case 1: The user's exact problem case (Qeshm Island)
    topic_1 = "US carries out 'defensive' strikes on Iran's Qeshm Island despite Trump signals progress in talks"
    query_1 = trends.extract_high_action_words_for_query(topic_1)
    print("  -> Query 1:", query_1)
    assert "Qeshm" in query_1, "Expected 'Qeshm' in query!"
    assert "Island" in query_1, "Expected 'Island' in query!"
    assert "carries" not in query_1.lower().split(), "Did not expect filler verb 'carries' in query!"

    # Test case 2: Taiwan Strait
    topic_2 = "US Navy guided-missile destroyer transits Taiwan Strait in freedom of navigation patrol"
    query_2 = trends.extract_high_action_words_for_query(topic_2)
    print("  -> Query 2:", query_2)
    assert "Taiwan" in query_2, "Expected 'Taiwan' in query!"
    assert "Strait" in query_2, "Expected 'Strait' in query!"

    # Test case 3: Strait of Hormuz
    topic_3 = "Iran IRGC naval gunboats shadow oil tanker in the Strait of Hormuz"
    query_3 = trends.extract_high_action_words_for_query(topic_3)
    print("  -> Query 3:", query_3)
    assert "Hormuz" in query_3, "Expected 'Hormuz' in query!"

    print("  -> Place name query tests passed!")

def test_synthesized_topic_validation_gate():
    print("[3] Testing synthesized topic validation gate...")
    raw_topics = [
        {
            "label": "Mutton Kunna Recipe | Lunch & Dinner - Food Tribune",
            "category": "politics",
            "boolean_query": "mutton kunna recipe food",
            "terms": ["mutton kunna recipe", "food tribune dinner"]
        },
        {
            "label": "IND vs NZ: Shreyas Iyer blames bowling & fielding after India's back-to-back losses",
            "category": "defense",
            "boolean_query": "shreyas iyer bowling fielding",
            "terms": ["shreyas iyer losses", "india bowling fielding"]
        },
        {
            "label": "US carries out 'defensive' strikes on Iran's Qeshm Island",
            "category": "defense",
            "boolean_query": "US defensive strikes Iran Qeshm Island",
            "terms": ["US strikes Iran Qeshm", "defensive strikes Qeshm Island", "US military strike Iran"]
        }
    ]

    validated_topics = trends.validate_and_sanitize_synthesized_topics(raw_topics)
    print(f"  -> Input topics: {len(raw_topics)}, Validated topics remaining: {len(validated_topics)}")

    # Only the genuine defense topic should remain!
    assert len(validated_topics) == 1, f"Expected exactly 1 valid topic, got {len(validated_topics)}"
    assert "Qeshm Island" in validated_topics[0]["label"], "Expected the defense topic to be preserved!"
    print("  -> Synthesized topic validation gate tests passed!")

def test_sources_configuration():
    print("[4] Testing sources configuration...")
    sources_file_path = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "sources.json"))
    with open(sources_file_path, "r", encoding="utf-8") as file_handle:
        sources_list = json.load(file_handle)

    found_tribune = False
    found_reuters = False
    for source in sources_list:
        if source.get("name") == "The Express Tribune":
            found_tribune = True
            assert "pakistan" in source.get("url", ""), "Express Tribune URL should be refined to /pakistan!"
        if source.get("name") == "Reuters World News":
            found_reuters = True
            assert "/world" in source.get("url", ""), "Reuters URL should be refined to /world/!"

    assert found_tribune is True, "The Express Tribune not found in sources.json!"
    assert found_reuters is True, "Reuters World News not found in sources.json!"
    print("  -> Sources configuration tests passed!")

if __name__ == "__main__":
    test_noise_filtering()
    test_query_place_names()
    test_synthesized_topic_validation_gate()
    test_sources_configuration()
    print("\n==========================================")
    print("ALL END-TO-END PIPELINE TESTS PASSED 100%!")
    print("==========================================")
