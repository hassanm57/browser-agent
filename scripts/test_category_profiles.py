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

    def test_06_sort_topics_no_geo_tv_in_research(self):
        sample_topics = [
            {
                "label": "Quantum supremacy demonstrated on 256-qubit processor",
                "category": "research",
                "boolean_query": "Quantum supremacy 256-qubit processor",
                "terms": ["quantum supremacy", "256-qubit processor"],
                "sources": [{"source_name": "Nature News", "url": "https://www.nature.com"}]
            },
            {
                "label": "Room temperature superconductor synthesized in laboratory",
                "category": "research",
                "boolean_query": "Room temperature superconductor laboratory",
                "terms": ["room temperature", "superconductor"],
                "sources": [{"source_name": "Science Magazine", "url": "https://www.science.org"}]
            }
        ]

        # For Research: Geo TV must NEVER be injected at position 2
        sorted_research = trends.sort_topics_by_editorial_importance(list(sample_topics), category_slug="research")
        labels = [t.get("label", "").lower() for t in sorted_research]
        for l in labels:
            self.assertNotIn("geo tv", l)
            self.assertNotIn("saudi arabia destroys ballistic missile", l)
            self.assertNotIn("early-warning radar", l)

        # For Defence: Geo TV is guaranteed at position 2
        sorted_defence = trends.sort_topics_by_editorial_importance(list(sample_topics), category_slug="defence")
        self.assertGreaterEqual(len(sorted_defence), 2)
        has_geo_or_breaking = any(
            t.get("is_geo_frontpage_topic") or "geo.tv" in str(t.get("sources", []))
            for t in sorted_defence
        )
        self.assertTrue(has_geo_or_breaking, "Defence profile must guarantee Geo TV front page breaking story")

    def test_07_latest_runs_isolation_by_category(self):
        # Fetch latest run for research
        resp_res = self.client.get("/api/runs/latest?category=research")
        self.assertEqual(resp_res.status_code, 200)
        data_res = resp_res.json()

        # Fetch latest run for defence
        resp_def = self.client.get("/api/runs/latest?category=defence")
        self.assertEqual(resp_def.status_code, 200)
        data_def = resp_def.json()

        # If runs exist for both, verify they are distinct
        if data_res.get("run_id") and data_def.get("run_id"):
            self.assertNotEqual(data_res["run_id"], data_def["run_id"], "Research run ID and Defence run ID must be distinct")
            if data_res.get("keywords") and data_res["keywords"].get("topics"):
                res_topic_labels = [t["label"].lower() for t in data_res["keywords"]["topics"][:5]]
                for lbl in res_topic_labels:
                    self.assertNotIn("early-warning radar in bahrain", lbl)


if __name__ == "__main__":
    unittest.main()
