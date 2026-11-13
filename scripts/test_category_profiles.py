import os
import sys
import unittest
from fastapi.testclient import TestClient

# Ensure project root is in sys.path
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT_DIRECTORY not in sys.path:
    sys.path.insert(0, PROJECT_ROOT_DIRECTORY)

import category_manager
from app.backend.main import app
import trends


class CategoryProfilesVerificationTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)

    def test_01_registry_loads_all_four_categories(self):
        categories = category_manager.get_available_categories_list()
        slugs = [cat.get("slug") for cat in categories]
        self.assertIn("defence", slugs)
        self.assertIn("research", slugs)
        self.assertIn("sports", slugs)
        self.assertIn("health", slugs)
        self.assertEqual(len(slugs), 4)

        # Check Sports definition
        sports_cat = None
        for cat in categories:
            if cat.get("slug") == "sports":
                sports_cat = cat
                break
        self.assertIsNotNone(sports_cat)
        self.assertEqual(sports_cat.get("name"), "Sports & Athletics")
        self.assertEqual(sports_cat.get("ui_theme", {}).get("badge"), "SPORTS INTEL")

        # Check Health definition
        health_cat = None
        for cat in categories:
            if cat.get("slug") == "health":
                health_cat = cat
                break
        self.assertIsNotNone(health_cat)
        self.assertEqual(health_cat.get("name"), "Health & Medicine")
        self.assertEqual(health_cat.get("ui_theme", {}).get("badge"), "HEALTH INTEL")

    def test_02_sources_loading_and_mainstream_media_presence(self):
        defence_sources = category_manager.load_category_sources("defence")
        research_sources = category_manager.load_category_sources("research")
        sports_sources = category_manager.load_category_sources("sports")
        health_sources = category_manager.load_category_sources("health")

        self.assertGreaterEqual(len(defence_sources), 90)
        self.assertGreaterEqual(len(research_sources), 35)
        self.assertGreaterEqual(len(sports_sources), 28)
        self.assertGreaterEqual(len(health_sources), 25)

        # Verify standalone and mainstream media feeds in Sports
        sports_urls = [s.get("url", "") for s in sports_sources]
        has_espn = any("espn.com" in u for u in sports_urls)
        has_cricinfo = any("cricinfo.com" in u for u in sports_urls)
        has_skysports = any("skysports.com" in u for u in sports_urls)
        has_dawn_sports = any("dawn.com" in u for u in sports_urls)
        has_tribune_sports = any("tribune.com.pk" in u for u in sports_urls)
        has_bbc_sports = any("bbci.co.uk" in u or "bbc.com" in u for u in sports_urls)

        self.assertTrue(has_espn, "ESPN feed must be present in sports sources")
        self.assertTrue(has_cricinfo, "ESPNcricinfo feed must be present in sports sources")
        self.assertTrue(has_skysports, "Sky Sports feed must be present in sports sources")
        self.assertTrue(has_dawn_sports, "Dawn Sports feed must be present in sports sources")
        self.assertTrue(has_tribune_sports, "Express Tribune Sports feed must be present in sports sources")
        self.assertTrue(has_bbc_sports, "BBC Sport feed must be present in sports sources")

        # Verify standalone and mainstream media feeds in Health
        health_urls = [s.get("url", "") for s in health_sources]
        has_who = any("who.int" in u for u in health_urls)
        has_cdc = any("cdc.gov" in u for u in health_urls)
        has_lancet = any("thelancet.com" in u for u in health_urls)
        has_nejm = any("nejm.org" in u for u in health_urls)
        has_bbc_health = any("bbci.co.uk" in u or "bbc.com" in u for u in health_urls)
        has_reuters_health = any("reuters.com" in u for u in health_urls)

        self.assertTrue(has_who, "WHO feed must be present in health sources")
        self.assertTrue(has_cdc, "CDC feed must be present in health sources")
        self.assertTrue(has_lancet, "The Lancet feed must be present in health sources")
        self.assertTrue(has_nejm, "NEJM feed must be present in health sources")
        self.assertTrue(has_bbc_health, "BBC Health feed must be present in health sources")
        self.assertTrue(has_reuters_health, "Reuters Healthcare feed must be present in health sources")

    def test_03_active_category_switching_all_four(self):
        for slug in ["sports", "health", "research", "defence"]:
            success, msg = category_manager.set_active_category_slug(slug)
            self.assertTrue(success, f"Failed to switch to {slug}")
            self.assertEqual(category_manager.get_active_category_slug(), slug)

    def test_04_category_relevance_and_cross_category_noise_isolation(self):
        defence_hl = "Pakistan Army tests Shaheen-III ballistic missile in operational exercise"
        research_hl = "Astronomers discover high-energy neutrino emission from active galactic nucleus"
        sports_hl = "Real Madrid defeats Manchester City in Champions League quarter-final thriller"
        health_hl = "FDA approves novel mRNA immunotherapy treatment for advanced melanoma"
        noise_hl = "Celebrity chef reveals recipe for crispy chocolate chip cookies"

        # Under defence:
        self.assertTrue(trends.is_headline_relevant_to_category(defence_hl, "defence"))
        self.assertFalse(trends.is_headline_relevant_to_category(sports_hl, "defence"))
        self.assertFalse(trends.is_headline_relevant_to_category(noise_hl, "defence"))

        # Under research:
        self.assertTrue(trends.is_headline_relevant_to_category(research_hl, "research"))
        self.assertFalse(trends.is_headline_relevant_to_category(noise_hl, "research"))

        # Under sports:
        self.assertTrue(trends.is_headline_relevant_to_category(sports_hl, "sports"))
        self.assertFalse(trends.is_headline_relevant_to_category(defence_hl, "sports"))
        self.assertFalse(trends.is_headline_relevant_to_category(noise_hl, "sports"))

        # Under health:
        self.assertTrue(trends.is_headline_relevant_to_category(health_hl, "health"))
        self.assertFalse(trends.is_headline_relevant_to_category(defence_hl, "health"))
        self.assertFalse(trends.is_headline_relevant_to_category(noise_hl, "health"))

    def test_05_category_api_endpoints_and_new_direct_endpoints(self):
        # GET /api/categories
        resp = self.client.get("/api/categories")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("active_category", data)
        self.assertIn("categories", data)
        self.assertEqual(len(data["categories"]), 4)

        # GET /api/categories/sports
        resp_sports = self.client.get("/api/categories/sports")
        self.assertEqual(resp_sports.status_code, 200)
        sports_data = resp_sports.json()
        self.assertEqual(sports_data.get("slug"), "sports")
        self.assertEqual(sports_data.get("name"), "Sports & Athletics")
        self.assertGreaterEqual(sports_data.get("total_sources"), 25)

        # GET /api/categories/health
        resp_health = self.client.get("/api/categories/health")
        self.assertEqual(resp_health.status_code, 200)
        health_data = resp_health.json()
        self.assertEqual(health_data.get("slug"), "health")
        self.assertEqual(health_data.get("name"), "Health & Medicine")
        self.assertGreaterEqual(health_data.get("total_sources"), 25)

        # GET /api/categories/sports/sources
        resp_ss = self.client.get("/api/categories/sports/sources")
        self.assertEqual(resp_ss.status_code, 200)
        self.assertGreaterEqual(len(resp_ss.json()), 25)

        # GET /api/categories/health/sources
        resp_hs = self.client.get("/api/categories/health/sources")
        self.assertEqual(resp_hs.status_code, 200)
        self.assertGreaterEqual(len(resp_hs.json()), 25)

        # Switch back to defence
        resp = self.client.post("/api/categories/active", json={"category": "defence"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json().get("active_category"), "defence")

    def test_06_sort_topics_no_geo_tv_in_sports_or_health(self):
        sample_topics = [
            {
                "label": "Real Madrid claims 15th Champions League crown at Wembley",
                "category": "sports",
                "boolean_query": "Real Madrid Champions League Wembley",
                "terms": ["real madrid", "champions league"],
                "sources": [{"source_name": "Sky Sports", "url": "https://www.skysports.com"}]
            },
            {
                "label": "WHO announces breakthrough clinical protocol for malaria eradication",
                "category": "health",
                "boolean_query": "WHO clinical protocol malaria",
                "terms": ["who", "malaria eradication"],
                "sources": [{"source_name": "WHO News", "url": "https://www.who.int"}]
            }
        ]

        # For Sports: Geo TV must NEVER be injected at position 2
        sorted_sports = trends.sort_topics_by_editorial_importance(list(sample_topics), category_slug="sports")
        labels_sports = [t.get("label", "").lower() for t in sorted_sports]
        for l in labels_sports:
            self.assertNotIn("geo tv", l)
            self.assertNotIn("saudi arabia destroys ballistic missile", l)

        # For Health: Geo TV must NEVER be injected at position 2
        sorted_health = trends.sort_topics_by_editorial_importance(list(sample_topics), category_slug="health")
        labels_health = [t.get("label", "").lower() for t in sorted_health]
        for l in labels_health:
            self.assertNotIn("geo tv", l)
            self.assertNotIn("saudi arabia destroys ballistic missile", l)

    def test_07_fallback_topics_generation_for_sports_and_health(self):
        fake_sports_intel = {
            "ESPN Top Headlines": ["Arsenal defeats Chelsea 3-1 in London Derby to top Premier League"],
            "Dawn Sports": ["Pakistan cricket team announces squad for ICC T20 World Cup tournament"]
        }
        fallback_sports = trends.generate_fallback_topics_from_headlines(
            fake_sports_intel,
            country_name_string="Worldwide",
            target_topics_count=2,
            category_slug="sports"
        )
        self.assertEqual(len(fallback_sports), 2)
        self.assertEqual(fallback_sports[0]["category"], "general_sports")

        fake_health_intel = {
            "WHO News Releases": ["WHO issues global guidance on preventing antimicrobial resistance in clinical care"],
            "The Lancet Current": ["Phase 3 trial demonstrates efficacy of new Alzheimer immunotherapy antibody"]
        }
        fallback_health = trends.generate_fallback_topics_from_headlines(
            fake_health_intel,
            country_name_string="Worldwide",
            target_topics_count=2,
            category_slug="health"
        )
        self.assertEqual(len(fallback_health), 2)
        self.assertEqual(fallback_health[0]["category"], "clinical_medicine")


if __name__ == "__main__":
    unittest.main()
