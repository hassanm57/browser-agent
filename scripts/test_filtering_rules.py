import sys
import os

# Add parent directory to path so trends can be imported
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

import trends

def run_tests():
    sports_headline = "IND vs NZ: Shreyas Iyer blames bowling & fielding after India's back-to-back losses"
    filtered_sports = trends.is_entertainment_or_lifestyle_noise(sports_headline)
    print("Sports Headline Filtered:", filtered_sports)
    assert filtered_sports is True, "Sports headline should be filtered!"

    food_headline = "Mutton Kunna Recipe | Lunch & Dinner - Food Tribune"
    filtered_food = trends.is_entertainment_or_lifestyle_noise(food_headline)
    print("Food Headline Filtered:", filtered_food)
    assert filtered_food is True, "Food headline should be filtered!"

    viral_headline = "Indian woman climbs 100-foot tower to marry lover, comes down after online nikah"
    filtered_viral = trends.is_entertainment_or_lifestyle_noise(viral_headline)
    print("Viral Trivia Headline Filtered:", filtered_viral)
    assert filtered_viral is True, "Viral trivia headline should be filtered!"

    tagline_headline = "Daily Times - Latest Pakistan News, World, Business, Sports, Lifestyle"
    filtered_tagline = trends.is_navigation_or_tagline_noise(tagline_headline)
    print("Tagline Noise Headline Filtered:", filtered_tagline)
    assert filtered_tagline is True, "Website tagline banner headline should be filtered!"

if __name__ == "__main__":
    run_tests()
    print("ALL TESTS PASSED")
