"""
Regression test for headline cleaning, publisher stripping, section tag stripping,
and navigation noise detection to ensure no authentic news headlines are dropped.
"""

import os
import sys

current_script_directory = os.path.dirname(os.path.abspath(__file__))
project_root_directory = os.path.dirname(current_script_directory)
if project_root_directory not in sys.path:
    sys.path.insert(0, project_root_directory)

import trends


def test_headline_cleaning_and_publisher_stripping():
    test_cases_list = [
        {
            "raw": "Melania Trump helps truce in Ukrainian city: 'Would've been impossible without me' | World News",
            "expected_cleaned": "Melania Trump helps truce in Ukrainian city: 'Would've been impossible without me'",
            "should_be_nav_noise": False
        },
        {
            "raw": "PM Modi congratulates ‘dear friend’ Lula da Silva for Brazil election win, says looking forward to expanding ties | India News",
            "expected_cleaned": "PM Modi congratulates ‘dear friend’ Lula da Silva for Brazil election win, says looking forward to expanding ties",
            "should_be_nav_noise": False
        },
        {
            "raw": "The economic test of stability - Pakistan Observer",
            "expected_cleaned": "The economic test of stability",
            "should_be_nav_noise": False
        },
        {
            "raw": "From Rooftops To Reform: Pakistan’s Solar Revolution - The Friday Times",
            "expected_cleaned": "From Rooftops To Reform: Pakistan’s Solar Revolution",
            "should_be_nav_noise": False
        },
        {
            "raw": "Former army chief Abdul Waheed Kakar passes away in Rawalpindi: ISPR",
            "expected_cleaned": "Former army chief Abdul Waheed Kakar passes away in Rawalpindi",
            "should_be_nav_noise": False
        },
        {
            "raw": "Chandrayaan-2 precisely inserted in defined lunar orbit: ISRO Chairman",
            "expected_cleaned": "Chandrayaan-2 precisely inserted in defined lunar orbit",
            "should_be_nav_noise": False
        },
        {
            "raw": "Latest Defence News | India Defence Updates | World Defence News",
            "expected_cleaned": "Latest Defence News | India Defence Updates | World Defence News",
            "should_be_nav_noise": True
        },
        {
            "raw": "The Hindu ePaper | Daily News and Current Affairs - The Hindu ePaper",
            "expected_cleaned": "The Hindu ePaper | Daily News and Current Affairs",
            "should_be_nav_noise": True
        }
    ]

    all_passed = True
    for case_item in test_cases_list:
        raw_text = case_item["raw"]
        expected_cleaned = case_item["expected_cleaned"]
        expected_nav_noise = case_item["should_be_nav_noise"]

        actual_cleaned = trends.clean_and_sanitize_raw_headline(raw_text)
        actual_nav_noise = trends.is_navigation_or_tagline_noise(actual_cleaned)

        if actual_cleaned != expected_cleaned:
            print(f"FAILED Cleaned check for '{raw_text}':")
            print(f"  Expected: '{expected_cleaned}'")
            print(f"  Got:      '{actual_cleaned}'")
            all_passed = False
        else:
            print(f"PASSED Cleaning: '{actual_cleaned[:50]}...'")

        if actual_nav_noise != expected_nav_noise:
            print(f"FAILED Nav noise check for '{actual_cleaned}':")
            print(f"  Expected: {expected_nav_noise}, Got: {actual_nav_noise}")
            all_passed = False
        else:
            print(f"PASSED Nav check (is_noise={actual_nav_noise}): '{actual_cleaned[:50]}...'")

    if all_passed:
        print("\nALL HEADLINE CLEANING & RECALL TESTS PASSED SUCCESSFULLY!")
    else:
        print("\nSOME TESTS FAILED.")
        sys.exit(1)


if __name__ == "__main__":
    test_headline_cleaning_and_publisher_stripping()
