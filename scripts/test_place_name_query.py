import sys
import os

# Add parent directory to path so trends can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import trends

def run_tests():
    # Test 1: Verify New York diplomatic mission preserves complete "New York"
    un_topic = "Pakistan’s new UN envoy presents credentials to secretary general in New York"
    un_query = trends.extract_high_action_words_for_query(un_topic)
    print("UN New York Query:", un_query)
    assert "New" in un_query, "New must be present in UN New York query!"
    assert "York" in un_query, "York must be present in UN New York query!"
    assert "New York" in un_query, "New York must appear consecutively in UN query!"
    assert "credentials" in un_query, "credentials must be in UN query!"
    assert "Pakistan's" in un_query or "Pakistan" in un_query, "Pakistan must be in UN query!"

    # Test 2: Qeshm Island compound place
    island_topic = "US carries out 'defensive' strikes on Iran's Qeshm Island despite Trump signals progress in talks"
    terms = [
        "us iran carries out defensive",
        "us iran defensive strikes irans",
        "us iran irans qeshm island",
        "us iran island despite trump",
        "us iran trump signals progress",
        "us iran progress talks",
        "us iran justifies qeshm island"
    ]

    extracted_query_standalone = trends.extract_high_action_words_for_query(island_topic)
    print("Standalone Query:", extracted_query_standalone)

    extracted_query_with_terms = trends.extract_high_action_words_for_query(island_topic, terms_list=terms)
    print("Query with Terms:", extracted_query_with_terms)

    # Verify that 'Qeshm Island' is preserved in both cases
    assert "Qeshm" in extracted_query_standalone, "Qeshm must be present in standalone query!"
    assert "Island" in extracted_query_standalone, "Island must be present in standalone query!"
    assert "Qeshm" in extracted_query_with_terms, "Qeshm must be present in query with terms!"
    assert "Island" in extracted_query_with_terms, "Island must be present in query with terms!"

    # Verify that auxiliary verb 'carries' is not in the query
    assert "carries" not in extracted_query_standalone.lower().split(), "carries should not be in standalone query!"
    assert "carries" not in extracted_query_with_terms.lower().split(), "carries should not be in query with terms!"

    # Test 3: Taiwan Strait
    strait_topic = "Chinese navy warships transit Taiwan Strait amid regional air defense drills"
    strait_query = trends.extract_high_action_words_for_query(strait_topic)
    print("Strait Query:", strait_query)
    assert "Taiwan" in strait_query, "Taiwan must be in strait query!"
    assert "Strait" in strait_query, "Strait must be in strait query!"

    # Test 4: New Delhi diplomatic summit
    delhi_topic = "Indian and French leaders hold bilateral summit in New Delhi"
    delhi_query = trends.extract_high_action_words_for_query(delhi_topic)
    print("New Delhi Query:", delhi_query)
    assert "New" in delhi_query, "New must be in New Delhi query!"
    assert "Delhi" in delhi_query, "Delhi must be in New Delhi query!"
    assert "New Delhi" in delhi_query, "New Delhi must appear consecutively in query!"

    # Test 5: West Bank incursion
    west_bank_topic = "Protests erupt across West Bank following military incursion"
    west_bank_query = trends.extract_high_action_words_for_query(west_bank_topic)
    print("West Bank Query:", west_bank_query)
    assert "West" in west_bank_query, "West must be in West Bank query!"
    assert "Bank" in west_bank_query, "Bank must be in West Bank query!"
    assert "West Bank" in west_bank_query, "West Bank must appear consecutively in query!"

    # Test 6: Financial inclusion percentages (71% and 27%)
    inclusion_topic = "Pakistan's financial inclusion reaches 71%, gender gap narrows to 27%: SBP governor"
    inclusion_query = trends.extract_high_action_words_for_query(inclusion_topic)
    print("Financial Inclusion Query:", inclusion_query)
    assert "71%" in inclusion_query, "71% must be present in financial inclusion query!"
    assert "27%" in inclusion_query, "27% must be present in financial inclusion query!"
    assert "Pakistan's" in inclusion_query or "Pakistan" in inclusion_query, "Pakistan must be in query!"
    assert "SBP" in inclusion_query, "SBP must be in query!"

    # Test 7: Currency amounts ($4B funding)
    funding_topic = "Trump says US will stop $4B funding to Israel at end of 2026"
    funding_query = trends.extract_high_action_words_for_query(funding_topic)
    print("Currency Funding Query:", funding_query)
    assert "$4B" in funding_query, "$4B must be in currency funding query!"

    # Test 8: Decimal percentages (5.4% inflation)
    inflation_topic = "Pakistan inflation drops to 5.4% in February, lowest in six years"
    inflation_query = trends.extract_high_action_words_for_query(inflation_topic)
    print("Inflation Decimal Query:", inflation_query)
    assert "5.4%" in inflation_query, "5.4% must be in inflation decimal query!"

    # Test 9: Technical ranges (500km missile)
    range_topic = "India tests 500km range extended missile in Bay of Bengal"
    range_query = trends.extract_high_action_words_for_query(range_topic)
    print("Defense Range Query:", range_query)
    assert "500km" in range_query, "500km must be in defense range query!"

    print("ALL PLACE NAME QUERY TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
