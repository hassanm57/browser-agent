import sys
import os

# Add parent directory to path so trends can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import trends

def run_tests():
    print("[1] Testing web domain suffix stripping from headlines...")
    
    # Test stripping '- mod.gov.in'
    raw_headline_mod = "MOD signs a deal for dual role Surface-to-Surface BrahMos missile with BAPL - mod.gov.in"
    cleaned_headline = trends.clean_and_sanitize_raw_headline(raw_headline_mod)
    expected_cleaned_headline = "MOD signs a deal for dual role Surface-to-Surface BrahMos missile with BAPL"
    print(f"  Raw:     '{raw_headline_mod}'")
    print(f"  Cleaned: '{cleaned_headline}'")
    assert cleaned_headline == expected_cleaned_headline, f"Failed! Expected '{expected_cleaned_headline}', got '{cleaned_headline}'"
    
    # Test clean_headline_for_topic_label
    topic_label = trends.clean_headline_for_topic_label(raw_headline_mod)
    assert "mod.gov.in" not in topic_label, f"Topic label still contains domain: {topic_label}"
    assert topic_label == expected_cleaned_headline, f"Topic label mismatch: {topic_label}"

    # Test clean_headline_text_for_similarity
    similarity_text = trends.clean_headline_text_for_similarity(raw_headline_mod)
    assert "mod.gov.in" not in similarity_text, f"Similarity text still contains domain: {similarity_text}"

    # Test additional domain suffixes
    test_cases_domains = [
        (
            "Indian Army conducts high altitude winter exercise in Ladakh - indianarmy.nic.in",
            "Indian Army conducts high altitude winter exercise in Ladakh"
        ),
        (
            "Defence Ministry approves procurement of armed drones - pib.gov.in",
            "Defence Ministry approves procurement of armed drones"
        ),
        (
            "Air Force deploys fighter jets to forward airbases | thehindu.com",
            "Air Force deploys fighter jets to forward airbases"
        ),
        (
            "Pakistan Navy inducts new guided missile frigate - dawn.com",
            "Pakistan Navy inducts new guided missile frigate"
        ),
    ]

    for raw_test_input, expected_test_output in test_cases_domains:
        actual_output = trends.clean_and_sanitize_raw_headline(raw_test_input)
        assert actual_output == expected_test_output, f"Failed for '{raw_test_input}'. Got '{actual_output}'"

    print("  -> Domain suffix stripping verified successfully for all test cases.")

    print("\n[2] Testing rejection of government letterheads and bureaucratic circulars...")
    
    letterhead_sample_1 = "“33” pib.nic.in mod.nic.in PRESS INFORMATION BUREAU (DEFENCE WING) GOVERNMENT OF INDIA ‘हर काम दे - mod.gov.in"
    circular_sample_2 = "Posting & transfers at the level of Deputy Secretary & Director in MoD - mod.gov.in"
    posting_sample_3 = "Appoint of Shri Brajesh Kumar Pandey, IRSEE (1996) as CVO, Bharat Electronics Ltd. (BEL), Bengaluru"
    notice_sample_4 = "Please place this circular on the official website for internal circulation"

    # Test that is_navigation_or_tagline_noise detects these
    assert trends.is_navigation_or_tagline_noise(letterhead_sample_1) is True, f"Failed to reject letterhead: {letterhead_sample_1}"
    assert trends.is_navigation_or_tagline_noise(circular_sample_2) is True, f"Failed to reject circular: {circular_sample_2}"
    assert trends.is_navigation_or_tagline_noise(posting_sample_3) is True, f"Failed to reject posting: {posting_sample_3}"
    assert trends.is_navigation_or_tagline_noise(notice_sample_4) is True, f"Failed to reject notice: {notice_sample_4}"
    
    # Test that is_topic_irrelevant_noise also catches these
    assert trends.is_topic_irrelevant_noise(letterhead_sample_1) is True, f"is_topic_irrelevant_noise failed for letterhead: {letterhead_sample_1}"
    assert trends.is_topic_irrelevant_noise(circular_sample_2) is True, f"is_topic_irrelevant_noise failed for circular: {circular_sample_2}"
    assert trends.is_topic_irrelevant_noise(posting_sample_3) is True, f"is_topic_irrelevant_noise failed for posting: {posting_sample_3}"
    print("  -> Government letterhead scraps and internal postings correctly identified as noise.")

    print("\n[3] Verifying legitimate defence topics are NOT rejected...")
    legitimate_defence_headlines = [
        "MOD signs a deal for dual role Surface-to-Surface BrahMos missile with BAPL",
        "US carries out 'defensive' strikes on Iran's Qeshm Island despite Trump signals progress in talks",
        "Pakistan test-fires indigenously developed ballistic missile system with 400km range",
        "Indian Navy commissions third Kalvari-class Scorpene submarine at Naval Dockyard",
        "Chinese warships transit Taiwan Strait amid regional air defense drills"
    ]

    for legitimate_headline in legitimate_defence_headlines:
        assert trends.is_navigation_or_tagline_noise(legitimate_headline) is False, f"False rejection in navigation noise: {legitimate_headline}"
        assert trends.is_topic_irrelevant_noise(legitimate_headline) is False, f"False rejection in topic noise: {legitimate_headline}"

    print("  -> All legitimate defence news preserved without false positives.")
    print("\nALL DOMAIN STRIPPING AND CIRCULAR FILTERING TESTS PASSED 100%!")

if __name__ == "__main__":
    run_tests()
