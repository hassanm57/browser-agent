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

    def test_01_registry_loads_all_seven_categories(self):
        categories = category_manager.get_available_categories_list()
        slugs = [cat.get("slug") for cat in categories]
        self.assertIn("defence", slugs)
        self.assertIn("research", slugs)
        self.assertIn("sports", slugs)
        self.assertIn("health", slugs)
        self.assertIn("finance", slugs)
        self.assertIn("technology", slugs)
        self.assertIn("entertainment", slugs)
        self.assertEqual(len(slugs), 7)

        # Check Sports definition
        sports_cat = next((cat for cat in categories if cat.get("slug") == "sports"), None)
        self.assertIsNotNone(sports_cat)
        self.assertEqual(sports_cat.get("name"), "Sports & Athletics")
        self.assertEqual(sports_cat.get("ui_theme", {}).get("badge"), "SPORTS INTEL")

        # Check Health definition
        health_cat = next((cat for cat in categories if cat.get("slug") == "health"), None)
        self.assertIsNotNone(health_cat)
        self.assertEqual(health_cat.get("name"), "Health & Medicine")
        self.assertEqual(health_cat.get("ui_theme", {}).get("badge"), "HEALTH INTEL")

        # Check Finance definition
        finance_cat = next((cat for cat in categories if cat.get("slug") == "finance"), None)
        self.assertIsNotNone(finance_cat)
        self.assertEqual(finance_cat.get("name"), "Finance & Markets")
        self.assertEqual(finance_cat.get("ui_theme", {}).get("badge"), "FINANCE INTEL")

        # Check Technology definition
        tech_cat = next((cat for cat in categories if cat.get("slug") == "technology"), None)
        self.assertIsNotNone(tech_cat)
        self.assertEqual(tech_cat.get("name"), "Technology & Computing")
        self.assertEqual(tech_cat.get("ui_theme", {}).get("badge"), "TECH INTEL")

        # Check Entertainment definition
        ent_cat = next((cat for cat in categories if cat.get("slug") == "entertainment"), None)
        self.assertIsNotNone(ent_cat)
        self.assertEqual(ent_cat.get("name"), "Entertainment & Culture")
        self.assertEqual(ent_cat.get("ui_theme", {}).get("badge"), "ENTERTAINMENT INTEL")

    def test_02_sources_loading_and_mainstream_media_presence(self):
        defence_sources = category_manager.load_category_sources("defence")
        research_sources = category_manager.load_category_sources("research")
        sports_sources = category_manager.load_category_sources("sports")
        health_sources = category_manager.load_category_sources("health")
        finance_sources = category_manager.load_category_sources("finance")
        tech_sources = category_manager.load_category_sources("technology")
        ent_sources = category_manager.load_category_sources("entertainment")

        self.assertGreaterEqual(len(defence_sources), 90)
        self.assertGreaterEqual(len(research_sources), 35)
        self.assertGreaterEqual(len(sports_sources), 28)
        self.assertGreaterEqual(len(health_sources), 25)
        self.assertGreaterEqual(len(finance_sources), 28)
        self.assertGreaterEqual(len(tech_sources), 28)
        self.assertGreaterEqual(len(ent_sources), 28)

        # Verify standalone and mainstream media feeds in Sports
        sports_urls = [s.get("url", "") for s in sports_sources]
        self.assertTrue(any("espn.com" in u for u in sports_urls), "ESPN missing in sports")
        self.assertTrue(any("cricinfo.com" in u for u in sports_urls), "Cricinfo missing in sports")
        self.assertTrue(any("skysports.com" in u for u in sports_urls), "Sky Sports missing in sports")
        self.assertTrue(any("dawn.com" in u for u in sports_urls), "Dawn Sports missing in sports")
        self.assertTrue(any("tribune.com.pk" in u for u in sports_urls), "Tribune Sports missing in sports")
        self.assertTrue(any("bbci.co.uk" in u or "bbc.com" in u for u in sports_urls), "BBC Sports missing in sports")

        # Verify standalone and mainstream media feeds in Health
        health_urls = [s.get("url", "") for s in health_sources]
        self.assertTrue(any("who.int" in u for u in health_urls), "WHO missing in health")
        self.assertTrue(any("cdc.gov" in u for u in health_urls), "CDC missing in health")
        self.assertTrue(any("thelancet.com" in u for u in health_urls), "Lancet missing in health")
        self.assertTrue(any("bbci.co.uk" in u or "bbc.com" in u for u in health_urls), "BBC Health missing in health")
        self.assertTrue(any("reuters.com" in u for u in health_urls), "Reuters missing in health")

        # Verify standalone and mainstream media feeds in Finance
        finance_urls = [s.get("url", "") for s in finance_sources]
        self.assertTrue(any("cnbc.com" in u for u in finance_urls), "CNBC missing in finance")
        self.assertTrue(any("ft.com" in u for u in finance_urls), "FT missing in finance")
        self.assertTrue(any("marketwatch.com" in u or "dowjones" in u for u in finance_urls), "MarketWatch missing in finance")
        self.assertTrue(any("brecorder.com" in u for u in finance_urls), "Business Recorder missing in finance")
        self.assertTrue(any("dawn.com" in u for u in finance_urls), "Dawn Business missing in finance")
        self.assertTrue(any("reuters.com" in u for u in finance_urls), "Reuters missing in finance")

        # Verify standalone and mainstream media feeds in Technology
        tech_urls = [s.get("url", "") for s in tech_sources]
        self.assertTrue(any("techcrunch.com" in u for u in tech_urls), "TechCrunch missing in tech")
        self.assertTrue(any("theverge.com" in u for u in tech_urls), "The Verge missing in tech")
        self.assertTrue(any("bleepingcomputer.com" in u for u in tech_urls), "BleepingComputer missing in tech")
        self.assertTrue(any("bbci.co.uk" in u or "bbc.com" in u for u in tech_urls), "BBC Tech missing in tech")
        self.assertTrue(any("dawn.com" in u for u in tech_urls), "Dawn Tech missing in tech")

        # Verify standalone and mainstream media feeds in Entertainment
        ent_urls = [s.get("url", "") for s in ent_sources]
        self.assertTrue(any("variety.com" in u for u in ent_urls), "Variety missing in entertainment")
        self.assertTrue(any("deadline.com" in u for u in ent_urls), "Deadline missing in entertainment")
        self.assertTrue(any("ign" in u for u in ent_urls), "IGN missing in entertainment")
        self.assertTrue(any("dawn.com" in u for u in ent_urls), "Dawn Images missing in entertainment")
        self.assertTrue(any("tribune.com.pk" in u for u in ent_urls), "Tribune Entertainment missing in entertainment")

    def test_03_active_category_switching_all_seven(self):
        for slug in ["sports", "health", "finance", "technology", "entertainment", "research", "defence"]:
            success, msg = category_manager.set_active_category_slug(slug)
            self.assertTrue(success, f"Failed to switch to {slug}")
            self.assertEqual(category_manager.get_active_category_slug(), slug)

    def test_04_category_relevance_and_cross_category_noise_isolation(self):
        defence_hl = "Pakistan Army tests Shaheen-III ballistic missile in operational exercise"
        research_hl = "Astronomers discover high-energy neutrino emission from active galactic nucleus"
        sports_hl = "Real Madrid defeats Manchester City in Champions League quarter-final thriller"
        health_hl = "FDA approves novel mRNA immunotherapy treatment for advanced melanoma"
        finance_hl = "Federal Reserve cuts interest rates by 25 basis points as inflation cools"
        tech_hl = "Nvidia announces next-generation Blackwell AI chip architecture with enterprise cloud"
        ent_hl = "Warner Bros reveals new trailer for blockbuster cinema release starring lead actor"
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

        # Under finance:
        self.assertTrue(trends.is_headline_relevant_to_category(finance_hl, "finance"))
        self.assertFalse(trends.is_headline_relevant_to_category(defence_hl, "finance"))

        # Under technology:
        self.assertTrue(trends.is_headline_relevant_to_category(tech_hl, "technology"))
        self.assertFalse(trends.is_headline_relevant_to_category(defence_hl, "technology"))

        # Under entertainment:
        self.assertTrue(trends.is_headline_relevant_to_category(ent_hl, "entertainment"))
        self.assertFalse(trends.is_headline_relevant_to_category(defence_hl, "entertainment"))

    def test_05_category_api_endpoints_and_new_direct_endpoints(self):
        # GET /api/categories
        resp = self.client.get("/api/categories")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("active_category", data)
        self.assertIn("categories", data)
        self.assertEqual(len(data["categories"]), 7)

        # Direct profile endpoints for all 3 new categories
        for slug in ["finance", "technology", "entertainment"]:
            resp_cat = self.client.get(f"/api/categories/{slug}")
            self.assertEqual(resp_cat.status_code, 200)
            cat_data = resp_cat.json()
            self.assertEqual(cat_data.get("slug"), slug)
            self.assertGreaterEqual(cat_data.get("total_sources"), 25)

            resp_sources = self.client.get(f"/api/categories/{slug}/sources")
            self.assertEqual(resp_sources.status_code, 200)
            self.assertGreaterEqual(len(resp_sources.json()), 25)

        # Switch back to defence
        resp = self.client.post("/api/categories/active", json={"category": "defence"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json().get("active_category"), "defence")

    def test_06_sort_topics_no_geo_tv_in_non_defence_categories(self):
        sample_topics = [
            {
                "label": "Wall Street rallies as Federal Reserve signals interest rate cuts",
                "category": "markets_stocks",
                "boolean_query": "Wall Street Federal Reserve interest rates",
                "terms": ["wall street", "interest rates"],
                "sources": [{"source_name": "Bloomberg Markets", "url": "https://www.bloomberg.com"}]
            },
            {
                "label": "Nvidia unveils new Blackwell microarchitecture for enterprise cloud",
                "category": "semiconductors",
                "boolean_query": "Nvidia Blackwell semiconductor cloud",
                "terms": ["nvidia", "blackwell"],
                "sources": [{"source_name": "TechCrunch", "url": "https://techcrunch.com"}]
            }
        ]

        for cat in ["finance", "technology", "entertainment", "sports", "health"]:
            sorted_res = trends.sort_topics_by_editorial_importance(list(sample_topics), category_slug=cat)
            labels = [t.get("label", "").lower() for t in sorted_res]
            for l in labels:
                self.assertNotIn("geo tv", l)
                self.assertNotIn("saudi arabia destroys ballistic missile", l)

    def test_07_fallback_topics_generation_for_new_categories(self):
        fake_finance_intel = {
            "CNBC Business News": ["Federal Reserve holds benchmark rate steady as inflation figures cool"],
            "MarketWatch Top Stories": ["S&P 500 reaches new record close powered by big tech earnings"]
        }
        fallback_fin = trends.generate_fallback_topics_from_headlines(
            fake_finance_intel,
            country_name_string="Worldwide",
            target_topics_count=2,
            category_slug="finance"
        )
        self.assertEqual(len(fallback_fin), 2)
        self.assertEqual(fallback_fin[0]["category"], "markets_stocks")

        fake_tech_intel = {
            "TechCrunch Enterprise": ["Cloud providers unveil next-generation accelerated compute clusters"],
            "BleepingComputer": ["Cybersecurity researchers uncover major zero-day exploit in enterprise servers"]
        }
        fallback_tech = trends.generate_fallback_topics_from_headlines(
            fake_tech_intel,
            country_name_string="Worldwide",
            target_topics_count=2,
            category_slug="technology"
        )
        self.assertEqual(len(fallback_tech), 2)
        self.assertEqual(fallback_tech[0]["category"], "general_tech")

        fake_ent_intel = {
            "Variety Film": ["Blockbuster sequel shatters opening weekend box office records worldwide"],
            "IGN Gaming": ["Major studio announces release date and gameplay trailer for anticipated RPG"]
        }
        fallback_ent = trends.generate_fallback_topics_from_headlines(
            fake_ent_intel,
            country_name_string="Worldwide",
            target_topics_count=2,
            category_slug="entertainment"
        )
        self.assertEqual(len(fallback_ent), 2)
        self.assertEqual(fallback_ent[0]["category"], "general_entertainment")


if __name__ == "__main__":
    unittest.main()
