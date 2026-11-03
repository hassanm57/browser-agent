import sys
import os

# Add parent directory to path so trends can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import trends

def run_tests():
    topic = "US carries out 'defensive' strikes on Iran's Qeshm Island despite Trump signals progress in talks"
    terms = [
        "us iran carries out defensive",
        "us iran defensive strikes irans",
        "us iran irans qeshm island",
        "us iran island despite trump",
        "us iran trump signals progress",
        "us iran progress talks",
        "us iran justifies qeshm island"
    ]

    extracted_query_standalone = trends.extract_high_action_words_for_query(topic)
    print("Standalone Query:", extracted_query_standalone)

    extracted_query_with_terms = trends.extract_high_action_words_for_query(topic, terms_list=terms)
    print("Query with Terms:", extracted_query_with_terms)

    # Verify that 'Qeshm Island' is preserved in both cases
    assert "Qeshm" in extracted_query_standalone, "Qeshm must be present in standalone query!"
    assert "Island" in extracted_query_standalone, "Island must be present in standalone query!"
    assert "Qeshm" in extracted_query_with_terms, "Qeshm must be present in query with terms!"
    assert "Island" in extracted_query_with_terms, "Island must be present in query with terms!"

    # Verify that auxiliary verb 'carries' is not in the query
    assert "carries" not in extracted_query_standalone.lower().split(), "carries should not be in standalone query!"
    assert "carries" not in extracted_query_with_terms.lower().split(), "carries should not be in query with terms!"

    # Test another place name case: Taiwan Strait
    strait_topic = "Chinese navy warships transit Taiwan Strait amid regional air defense drills"
    strait_query = trends.extract_high_action_words_for_query(strait_topic)
    print("Strait Query:", strait_query)
    assert "Taiwan" in strait_query, "Taiwan must be in strait query!"
    assert "Strait" in strait_query, "Strait must be in strait query!"

    print("ALL PLACE NAME QUERY TESTS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    run_tests()
