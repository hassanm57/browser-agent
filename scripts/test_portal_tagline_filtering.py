import sys
import os

# Add parent directory to path so trends can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import trends

def run_tests():
    print("[1] Testing rogue section headers and portal taglines...")
    rogue_headline_1 = "International News, Latest News, Breaking News"
    rogue_headline_2 = "US News: US News, Top News in India, US election news, Business news, Sports & International News"
    rogue_headline_3 = "Daily Times - Latest Pakistan News, World, Business, Sports, Lifestyle"

    # Test is_navigation_or_tagline_noise
    assert trends.is_navigation_or_tagline_noise(rogue_headline_1) is True, "Failed to filter rogue headline 1 in navigation noise!"
    assert trends.is_navigation_or_tagline_noise(rogue_headline_2) is True, "Failed to filter rogue headline 2 in navigation noise!"
    assert trends.is_navigation_or_tagline_noise(rogue_headline_3) is True, "Failed to filter rogue headline 3 in navigation noise!"
    print("  -> is_navigation_or_tagline_noise correctly caught all rogue headlines.")

    # Test is_topic_irrelevant_noise
    assert trends.is_topic_irrelevant_noise(rogue_headline_1) is True, "Failed to filter rogue headline 1 in topic noise!"
    assert trends.is_topic_irrelevant_noise(rogue_headline_2) is True, "Failed to filter rogue headline 2 in topic noise!"
    print("  -> is_topic_irrelevant_noise correctly caught all rogue headlines.")

    # Test query extraction on rogue headline
    query_result = trends.extract_high_action_words_for_query(rogue_headline_1)
    print("  -> Query result for rogue headline:", query_result)
    assert query_result != "International", "Query must not be single word 'International'!"
    assert len(query_result.split()) >= 2 or query_result == "defense intelligence update", "Query must have at least 2 words or fallback!"

    print("[2] Verifying legitimate defense news is NOT falsely rejected...")
    real_headlines = [
        "US carries out 'defensive' strikes on Iran's Qeshm Island despite Trump signals progress in talks",
        "Pakistan test-fires indigenously developed ballistic missile system with 400km range",
        "Indian Navy commissions third Kalvari-class Scorpene submarine at Naval Dockyard",
        "Chinese warships transit Taiwan Strait amid regional air defense drills"
    ]
    for legit_hl in real_headlines:
        assert trends.is_navigation_or_tagline_noise(legit_hl) is False, f"Legitimate headline falsely rejected by navigation noise: {legit_hl}"
        assert trends.is_topic_irrelevant_noise(legit_hl) is False, f"Legitimate headline falsely rejected by topic noise: {legit_hl}"

    print("  -> All legitimate defense headlines preserved correctly.")
    print("\nALL PORTAL TAGLINE & QUERY TESTS PASSED 100%!")

if __name__ == "__main__":
    run_tests()
