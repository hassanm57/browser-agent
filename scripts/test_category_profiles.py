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

    def test_01_registry_loads_both_categories(self):
        categories = category_manager.get_available_categories_list()
        slugs = [cat.get("slug") for cat in categories]
        self.assertIn("defence", slugs)
        self.assertIn("research", slugs)

        # Check Research definition
        research_cat = None
        for cat in categories:
            if cat.get("slug") == "research":
                research_cat = cat
                break
        self.assertIsNotNone(research_cat)
        self.assertEqual(research_cat.get("name"), "Science & Research")
        self.assertEqual(research_cat.get("ui_theme", {}).get("badge"), "RESEARCH INTEL")

    def test_02_sources_loading(self):
        defence_sources = category_manager.load_category_sources("defence")
        research_sources = category_manager.load_category_sources("research")

        self.assertGreaterEqual(len(defence_sources), 90)
        self.assertGreaterEqual(len(research_sources), 30)

        # Check specific research sources
        research_urls = [s.get("url", "") for s in research_sources]
        has_nature = any("nature.com" in u for u in research_urls)
        has_science = any("science.org" in u for u in research_urls)
        has_phys = any("phys.org" in u for u in research_urls)
        has_mit = any("technologyreview.com" in u for u in research_urls)

        self.assertTrue(has_nature, "Nature feed must be present in research sources")
        self.assertTrue(has_science, "Science feed must be present in research sources")
        self.assertTrue(has_phys, "Phys.org feed must be present in research sources")
        self.assertTrue(has_mit, "MIT Tech Review feed must be present in research sources")

    def test_03_active_category_switching(self):
        # Switch to research
        success, msg = category_manager.set_active_category_slug("research")
        self.assertTrue(success)
        self.assertEqual(category_manager.get_active_category_slug(), "research")

        # Switch back to defence
        success, msg = category_manager.set_active_category_slug("defence")
        self.assertTrue(success)
        self.assertEqual(category_manager.get_active_category_slug(), "defence")

    def test_04_category_relevance_filtering(self):
        # Defence headline
        defence_hl = "Pakistan Army tests Shaheen-III ballistic missile in operational exercise"
        # Research headline
        research_hl = "Astronomers discover high-energy neutrino emission from active galactic nucleus"
        # Pure noise headline
        noise_hl = "Celebrity chef reveals recipe for crispy chocolate chip cookies"

        # Under defence category:
        self.assertTrue(trends.is_headline_relevant_to_category(defence_hl, "defence"))
        self.assertFalse(trends.is_headline_relevant_to_category(noise_hl, "defence"))

        # Under research category:
        self.assertTrue(trends.is_headline_relevant_to_category(research_hl, "research"))
        self.assertFalse(trends.is_headline_relevant_to_category(noise_hl, "research"))

    def test_05_category_api_endpoints(self):
        # GET /api/categories
        resp = self.client.get("/api/categories")
        self.assertEqual(resp.status_code, 200)
        data = resp.json()
        self.assertIn("active_category", data)
        self.assertIn("categories", data)
        self.assertGreaterEqual(len(data["categories"]), 2)

        # GET /api/categories/active
        resp = self.client.get("/api/categories/active")
        self.assertEqual(resp.status_code, 200)
        active_data = resp.json()
        self.assertIn("active_category", active_data)
        self.assertIn("config", active_data)

        # POST /api/categories/active to 'research'
        resp = self.client.post("/api/categories/active", json={"category": "research"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json().get("active_category"), "research")

        # Verify active category via GET
        resp = self.client.get("/api/categories/active")
        self.assertEqual(resp.json().get("active_category"), "research")

        # GET /api/sources?category=research
        resp = self.client.get("/api/sources?category=research")
        self.assertEqual(resp.status_code, 200)
        sources = resp.json()
        self.assertGreaterEqual(len(sources), 30)

        # GET /api/sources?category=defence
        resp = self.client.get("/api/sources?category=defence")
        self.assertEqual(resp.status_code, 200)
        def_sources = resp.json()
        self.assertGreaterEqual(len(def_sources), 90)

        # Switch back to defence
        resp = self.client.post("/api/categories/active", json={"category": "defence"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json().get("active_category"), "defence")


if __name__ == "__main__":
    unittest.main()
