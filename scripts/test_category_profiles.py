import json
import os
import sys
import tempfile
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

    def test_08_dedicated_category_endpoints_and_domain_shortcuts(self):
        # Verify system health check is untouched and returns status ok
        system_health_response = self.client.get("/api/health")
        self.assertEqual(system_health_response.status_code, 200)
        self.assertEqual(system_health_response.json().get("status"), "ok")

        all_category_slugs = ["defence", "research", "sports", "health", "finance", "technology", "entertainment"]

        # 1. Test parameterized /api/categories/{category_slug}/config and /runs
        for current_category_slug in all_category_slugs:
            configuration_response = self.client.get(f"/api/categories/{current_category_slug}/config")
            self.assertEqual(configuration_response.status_code, 200, f"Failed config for {current_category_slug}")
            configuration_data = configuration_response.json()
            self.assertIn("profile_slug", configuration_data)
            self.assertEqual(configuration_data.get("profile_slug"), current_category_slug)
            self.assertIn("relevance_keywords", configuration_data)

            runs_response = self.client.get(f"/api/categories/{current_category_slug}/runs")
            self.assertEqual(runs_response.status_code, 200, f"Failed runs for {current_category_slug}")
            self.assertIsInstance(runs_response.json(), list)

        # 2. Test dedicated activation endpoint
        activate_response = self.client.post("/api/categories/technology/activate")
        self.assertEqual(activate_response.status_code, 200)
        self.assertEqual(activate_response.json().get("active_category"), "technology")
        self.assertEqual(category_manager.get_active_category_slug(), "technology")

        # Reset active back to defence
        category_manager.set_active_category_slug("defence")

        # 3. Test direct domain shortcut endpoints for all domains
        shortcut_domain_list = ["sports", "finance", "technology", "entertainment", "research", "defence"]
        for domain_slug in shortcut_domain_list:
            profile_response = self.client.get(f"/api/{domain_slug}")
            self.assertEqual(profile_response.status_code, 200, f"Failed profile for /api/{domain_slug}")

            sources_response = self.client.get(f"/api/{domain_slug}/sources")
            self.assertEqual(sources_response.status_code, 200, f"Failed sources for /api/{domain_slug}/sources")
            self.assertGreaterEqual(len(sources_response.json()), 25)

            config_response = self.client.get(f"/api/{domain_slug}/config")
            self.assertEqual(config_response.status_code, 200, f"Failed config for /api/{domain_slug}/config")

            runs_response = self.client.get(f"/api/{domain_slug}/runs")
            self.assertEqual(runs_response.status_code, 200, f"Failed runs for /api/{domain_slug}/runs")

        # 4. Test Health & Medicine domain shortcuts mapped to /api/health-intel
        health_profile_response = self.client.get("/api/health-intel")
        self.assertEqual(health_profile_response.status_code, 200)

        health_sources_response = self.client.get("/api/health-intel/sources")
        self.assertEqual(health_sources_response.status_code, 200)
        self.assertGreaterEqual(len(health_sources_response.json()), 25)

        health_config_response = self.client.get("/api/health-intel/config")
        self.assertEqual(health_config_response.status_code, 200)

        health_runs_response = self.client.get("/api/health-intel/runs")
        self.assertEqual(health_runs_response.status_code, 200)

    def test_09_defence_top_trends_excludes_vapes_cricket_and_stale_news(self):
        from app.backend.main import extract_curated_top_trends

        vape_headline = "Fact-check: Has Punjab banned the sale of vapes and nicotine pouches?"
        cricket_headline_1 = "SRY gene test mandatory for women cricketers at Olympics 2028"
        cricket_headline_2 = "Marco Jansen's IPL exit: why rival T20 leagues tempt overseas players"
        dinosaur_headline = "Buried for 70 Million Years, Paleontologists Discover Hundreds of Dinosaur Eggs"
        stale_biden_headline = "AJK president lauds Joe Biden for urging India to restore people's rights in IOJ&K"
        portal_header = "Department of Defence - India Ministry of Defence"

        # 1. Verify trends.py guardrails reject noise headlines under defence
        self.assertTrue(trends.is_entertainment_or_lifestyle_noise(vape_headline))
        self.assertTrue(trends.is_entertainment_or_lifestyle_noise(cricket_headline_1))
        self.assertTrue(trends.is_entertainment_or_lifestyle_noise(cricket_headline_2))
        self.assertTrue(trends.is_entertainment_or_lifestyle_noise(dinosaur_headline))
        self.assertFalse(trends.is_headline_relevant_to_category(vape_headline, "defence"))
        self.assertFalse(trends.is_headline_relevant_to_category(cricket_headline_1, "defence"))
        self.assertFalse(trends.is_headline_relevant_to_category(cricket_headline_2, "defence"))

        # 2. Verify extract_curated_top_trends dynamically ranks latest trending defence news first
        #    and excludes vapes, cricket, stale archives, and portal headers even when placed at index 0
        mock_raw_intel = {
            "category_profile": "defence",
            "collected_at": "2026-12-09T12:00:00",
            "news_sources_intel": {
                "Geo TV Front Page": [
                    vape_headline,
                    "Iran says US sanctions won't raise diplomatic leverage"
                ],
                "Pakistan Observer": [cricket_headline_1],
                "The Indian Express": [cricket_headline_2],
                "Indian Defence Review RSS": [dinosaur_headline],
                "The Express Tribune Breaking RSS": [stale_biden_headline],
                "Ministry of Defence India": [portal_header],
                "Dawn News": [
                    "Saudi Kingdom Tower damaged, 13 injured in latest Houthi attack on Riyadh landmark",
                    "Bangladesh summons India diplomat over alleged drone incursion"
                ]
            },
            "headline_sources_metadata": {
                "Saudi Kingdom Tower damaged, 13 injured in latest Houthi attack on Riyadh landmark": {
                    "source_name": "Dawn News",
                    "url": "https://www.dawn.com/news/houthi-riyadh",
                    "is_new": True,
                    "first_seen_at": "2026-12-09T11:30:00"
                },
                "Bangladesh summons India diplomat over alleged drone incursion": {
                    "source_name": "Dawn News",
                    "url": "https://www.dawn.com/news/drone-incursion",
                    "is_new": True,
                    "first_seen_at": "2026-12-09T11:00:00"
                },
                "Iran says US sanctions won't raise diplomatic leverage": {
                    "source_name": "Geo TV World",
                    "url": "https://www.geo.tv/latest/iran-sanctions",
                    "is_new": False,
                    "first_seen_at": "2026-12-01T08:00:00"
                }
            },
            "story_clusters": [
                {
                    "cluster_id": 1,
                    "representative_headline": "Saudi Kingdom Tower damaged, 13 injured in latest Houthi attack on Riyadh landmark",
                    "headline_count": 12,
                    "multi_source": True,
                    "is_fresh": True,
                    "fresh_headlines_count": 12,
                    "source_names": ["Dawn News", "Reuters", "BBC World", "Geo TV World"],
                    "articles": [
                        {
                            "headline": "Saudi Kingdom Tower damaged, 13 injured in latest Houthi attack on Riyadh landmark",
                            "source_name": "Dawn News",
                            "url": "https://www.dawn.com/news/houthi-riyadh",
                            "is_fresh": True,
                            "first_seen_at": "2026-12-09T11:30:00"
                        }
                    ]
                },
                {
                    "cluster_id": 2,
                    "representative_headline": portal_header,
                    "headline_count": 13,
                    "multi_source": True,
                    "is_fresh": True,
                    "fresh_headlines_count": 13,
                    "source_names": ["Ministry of Defence India"],
                    "articles": []
                }
            ]
        }

        curated_results = extract_curated_top_trends(mock_raw_intel, requested_limit=10, category_slug="defence")
        returned_headlines = [item["headline"] for item in curated_results]

        # None of the off-topic, cricket, vape, dinosaur, stale, or portal items should appear
        for banned_item in [vape_headline, cricket_headline_1, cricket_headline_2, dinosaur_headline, stale_biden_headline, portal_header]:
            self.assertNotIn(banned_item, returned_headlines)

        # The freshest multi-source breaking defence story must rank #1
        self.assertGreaterEqual(len(curated_results), 2)
        self.assertEqual(
            curated_results[0]["headline"],
            "Saudi Kingdom Tower damaged, 13 injured in latest Houthi attack on Riyadh landmark"
        )
        self.assertEqual(
            curated_results[0]["source_url"],
            "https://www.dawn.com/news/houthi-riyadh"
        )

    def test_10_latest_run_falls_back_to_last_successful_after_failed_run(self):
        import json as json_module
        from app.backend.database import (
            create_new_pipeline_run,
            complete_pipeline_run_with_data,
            update_pipeline_run_status,
            delete_pipeline_run_by_id
        )

        # Use an isolated synthetic category name so real runs are untouched
        test_category_name = "_test_ux_fallback_cat"
        good_run_id = None
        failed_run_id = None

        try:
            good_run_id = create_new_pipeline_run(
                "Worldwide",
                run_type_name="fresh",
                category_profile_name=test_category_name
            )
            sample_raw_payload = {
                "category_profile": test_category_name,
                "country": "Worldwide",
                "news_sources_intel": {
                    "Dawn News": ["Pakistan Navy conducts missile firing drill in Arabian Sea"]
                },
                "headline_sources_metadata": {
                    "Pakistan Navy conducts missile firing drill in Arabian Sea": {
                        "source_name": "Dawn News",
                        "url": "https://www.dawn.com/news/9999991/pakistan-navy-missile-drill",
                        "is_new": True
                    }
                },
                "story_clusters": []
            }
            sample_keywords_payload = {
                "category_profile": test_category_name,
                "country": "Worldwide",
                "total_topics": 1,
                "topics": [
                    {
                        "label": "Pakistan Navy conducts missile firing drill in Arabian Sea",
                        "category": "defense",
                        "tier": 1,
                        "terms": ["Pakistan Navy missile firing drill Arabian Sea"],
                        "boolean_query": "Pakistan Navy missile drill",
                        "sources": [
                            {
                                "title": "Pakistan Navy conducts missile firing drill in Arabian Sea",
                                "source_name": "Dawn News",
                                "url": "https://www.dawn.com/news/9999991/pakistan-navy-missile-drill"
                            }
                        ]
                    }
                ]
            }
            complete_pipeline_run_with_data(
                good_run_id,
                json_module.dumps(sample_raw_payload),
                json_module.dumps(sample_keywords_payload),
                "Completed run log"
            )

            # Now create a newer run that crashes/fails with zero saved artifacts
            failed_run_id = create_new_pipeline_run(
                "Worldwide",
                run_type_name="incremental",
                category_profile_name=test_category_name
            )
            update_pipeline_run_status(failed_run_id, "error", "Simulated pipeline crash")

            latest_response = self.client.get(f"/api/runs/latest?category={test_category_name}")
            self.assertEqual(latest_response.status_code, 200)
            latest_body = latest_response.json()

            # Must automatically fall back to good_run_id instead of returning empty/null data
            self.assertEqual(latest_body.get("run_id"), good_run_id)
            self.assertEqual(latest_body.get("status"), "completed")
            self.assertTrue(latest_body.get("is_fallback_to_last_successful"))
            self.assertEqual(latest_body.get("latest_attempted_run_id"), failed_run_id)
            self.assertEqual(latest_body.get("latest_attempted_status"), "error")
            self.assertIsNotNone(latest_body.get("raw_sources"))
            self.assertIsNotNone(latest_body.get("keywords"))
            self.assertEqual(len(latest_body["keywords"]["topics"]), 1)
        finally:
            if failed_run_id is not None:
                delete_pipeline_run_by_id(failed_run_id)
            if good_run_id is not None:
                delete_pipeline_run_by_id(good_run_id)

    def test_11_article_url_extraction_handles_nested_dom_and_prefers_direct_article_links(self):
        from bs4 import BeautifulSoup
        from app.backend.main import extract_curated_top_trends

        # 1. Verify homepage/section detection vs specific article URLs
        self.assertTrue(trends.is_homepage_or_section_url("https://www.csis.org/"))
        self.assertTrue(trends.is_homepage_or_section_url("https://www.geo.tv/category/world"))
        self.assertTrue(trends.is_homepage_or_section_url("https://www.thenews.com.pk/latest/category/world"))
        self.assertTrue(trends.is_homepage_or_section_url("https://www.defencexp.com/"))
        self.assertTrue(trends.is_homepage_or_section_url("https://feeds.bbci.co.uk/news/world/rss.xml"))

        self.assertFalse(trends.is_homepage_or_section_url("https://www.csis.org/analysis/starlink-restrictions-ukraine-explained"))
        self.assertFalse(trends.is_homepage_or_section_url("https://www.geo.tv/latest/598712-houthi-attack-riyadh-landmark"))
        self.assertFalse(trends.is_homepage_or_section_url("https://www.thenews.com.pk/latest/1289456-china-russia-strategic-ties"))
        self.assertFalse(trends.is_homepage_or_section_url("https://www.dawn.com/news/1984321"))

        # 2. Test child <a> inside <h2> (CSIS / DefenceXP / Atlantic Council pattern)
        child_link_html = """
        <div class="card">
            <h2><a href="/analysis/starlink-restrictions-ukraine-explained">Starlink Restrictions in Ukraine, Explained</a></h2>
        </div>
        """
        soup_child = BeautifulSoup(child_link_html, "html.parser")
        h2_tag = soup_child.find("h2")
        extracted_child_url = trends.extract_best_article_url_for_html_tag(
            h2_tag,
            "https://www.csis.org/",
            "Starlink Restrictions in Ukraine, Explained"
        )
        self.assertEqual(extracted_child_url, "https://www.csis.org/analysis/starlink-restrictions-ukraine-explained")

        # 3. Test multi-level ancestor <a> wrapping <div><h3> (The News / Geo TV card pattern)
        ancestor_link_html = """
        <a href="/latest/1289456-china-russia-strategic-ties">
            <div class="story-box">
                <h3>China, Russia outline next steps in their strategic partnership</h3>
            </div>
        </a>
        """
        soup_ancestor = BeautifulSoup(ancestor_link_html, "html.parser")
        h3_tag = soup_ancestor.find("h3")
        extracted_ancestor_url = trends.extract_best_article_url_for_html_tag(
            h3_tag,
            "https://www.thenews.com.pk/latest/category/world",
            "China, Russia outline next steps in their strategic partnership"
        )
        self.assertEqual(extracted_ancestor_url, "https://www.thenews.com.pk/latest/1289456-china-russia-strategic-ties")

        # 4. Test sibling stretched-link <a> inside an <article> card
        sibling_link_html = """
        <article class="post-card">
            <a href="/2026/12/hangor-class-vs-kalvari-class-submarines/" class="card-overlay"></a>
            <div class="card-body">
                <h2>Hangor-Class vs Kalvari-Class: Submarine Capability Comparison</h2>
            </div>
        </article>
        """
        soup_sibling = BeautifulSoup(sibling_link_html, "html.parser")
        h2_sibling = soup_sibling.find("h2")
        extracted_sibling_url = trends.extract_best_article_url_for_html_tag(
            h2_sibling,
            "https://www.defencexp.com/",
            "Hangor-Class vs Kalvari-Class: Submarine Capability Comparison"
        )
        self.assertEqual(
            extracted_sibling_url,
            "https://www.defencexp.com/2026/12/hangor-class-vs-kalvari-class-submarines/"
        )

        # 5. Verify extract_curated_top_trends prefers specific article URLs over homepage URLs in clusters and non-defence
        cluster_with_mixed_urls = {
            "category_profile": "defence",
            "collected_at": "2026-12-11T10:00:00",
            "news_sources_intel": {
                "Geo TV World": ["At least 13 injured in Houthi attack on Riyadh landmark"]
            },
            "headline_sources_metadata": {
                "At least 13 injured in Houthi attack on Riyadh landmark": {
                    "source_name": "Geo TV World",
                    "url": "https://www.geo.tv/category/world",
                    "is_new": True
                }
            },
            "story_clusters": [
                {
                    "cluster_id": 1,
                    "representative_headline": "At least 13 injured in Houthi attack on Riyadh landmark",
                    "headline_count": 2,
                    "multi_source": True,
                    "is_fresh": True,
                    "fresh_headlines_count": 2,
                    "source_names": ["Geo TV World", "Dawn News"],
                    "articles": [
                        {
                            "headline": "At least 13 injured in Houthi attack on Riyadh landmark",
                            "source_name": "Geo TV World",
                            "url": "https://www.geo.tv/category/world",
                            "is_fresh": True
                        },
                        {
                            "headline": "Saudi Kingdom Tower damaged, 13 injured in latest Houthi attack on Riyadh landmark",
                            "source_name": "Dawn News",
                            "url": "https://www.dawn.com/news/1984500/houthi-attack-riyadh",
                            "is_fresh": True
                        }
                    ]
                }
            ]
        }
        defence_top = extract_curated_top_trends(cluster_with_mixed_urls, requested_limit=5, category_slug="defence")
        self.assertEqual(len(defence_top), 1)
        self.assertEqual(defence_top[0]["source_url"], "https://www.dawn.com/news/1984500/houthi-attack-riyadh")

        sports_raw = {
            "category_profile": "sports",
            "news_sources_intel": {
                "ESPN Top Headlines": ["Real Madrid defeats Manchester City in Champions League thriller"]
            },
            "headline_sources_metadata": {
                "Real Madrid defeats Manchester City in Champions League thriller": {
                    "source_name": "ESPN Top Headlines",
                    "url": "https://www.espn.com/soccer/story/_/id/44556677/real-madrid-man-city"
                }
            },
            "story_clusters": []
        }
        sports_top = extract_curated_top_trends(sports_raw, requested_limit=5, category_slug="sports")
        self.assertEqual(len(sports_top), 1)
        self.assertEqual(
            sports_top[0]["source_url"],
            "https://www.espn.com/soccer/story/_/id/44556677/real-madrid-man-city"
        )

    def test_12_x_cookie_normalization_mirroring_and_headless_guards(self):
        from app.backend import cookie_manager
        from unittest.mock import patch

        # 1. Cookie-Editor / Firefox extension export format must normalize cleanly for CDP
        #    (strips partitionKey: null, storeId, hostOnly, firstPartyDomain; maps expirationDate -> expires;
        #     maps sameSite no_restriction -> None with secure=True; drops sameSite=unspecified)
        raw_extension_cookies = [
            {
                "name": "auth_token",
                "value": "dummy_auth_token_value",
                "domain": ".twitter.com",
                "path": "/",
                "expirationDate": 1893456000.5,
                "hostOnly": False,
                "httpOnly": True,
                "secure": False,
                "session": False,
                "sameSite": "no_restriction",
                "storeId": "0",
                "firstPartyDomain": "",
                "partitionKey": None
            },
            {
                "name": "ct0",
                "value": "dummy_ct0_value",
                "domain": ".twitter.com",
                "path": "/",
                "expirationDate": 1893456000.5,
                "httpOnly": False,
                "secure": True,
                "session": False,
                "sameSite": "lax",
                "partitionKey": None
            },
            {
                "name": "guest_id",
                "value": "v1%3A123456",
                "domain": ".x.com",
                "path": "/",
                "expires": -1,
                "httpOnly": False,
                "secure": True,
                "sameSite": "unspecified",
                "partitionKey": None
            }
        ]

        normalized_state = cookie_manager.normalize_storage_state_payload(raw_extension_cookies)
        normalized_cookies = normalized_state["cookies"]

        # Verify zero banned CDP keys remain and values are strictly valid
        for normalized_item in normalized_cookies:
            self.assertNotIn("partitionKey", normalized_item)
            self.assertNotIn("expirationDate", normalized_item)
            self.assertNotIn("storeId", normalized_item)
            self.assertNotIn("hostOnly", normalized_item)
            self.assertNotIn("firstPartyDomain", normalized_item)
            if "sameSite" in normalized_item:
                self.assertIn(normalized_item["sameSite"], ["Strict", "Lax", "None"])
            if "expires" in normalized_item:
                self.assertGreater(normalized_item["expires"], 0)

        # Verify .twitter.com auth_token and ct0 were automatically mirrored onto .x.com
        x_auth_cookies = []
        x_ct0_cookies = []
        guest_cookies = []
        for normalized_item in normalized_cookies:
            if normalized_item["name"] == "auth_token" and normalized_item["domain"] == ".x.com":
                x_auth_cookies.append(normalized_item)
            if normalized_item["name"] == "ct0" and normalized_item["domain"] == ".x.com":
                x_ct0_cookies.append(normalized_item)
            if normalized_item["name"] == "guest_id":
                guest_cookies.append(normalized_item)

        self.assertEqual(len(x_auth_cookies), 1)
        self.assertEqual(x_auth_cookies[0]["sameSite"], "None")
        self.assertTrue(x_auth_cookies[0]["secure"])
        self.assertAlmostEqual(x_auth_cookies[0]["expires"], 1893456000.5)

        self.assertEqual(len(x_ct0_cookies), 1)
        self.assertEqual(x_ct0_cookies[0]["sameSite"], "Lax")

        self.assertEqual(len(guest_cookies), 1)
        self.assertNotIn("sameSite", guest_cookies[0])
        self.assertNotIn("expires", guest_cookies[0])

        # 2. Portable relative path always uses POSIX forward slashes (safe across Windows -> Linux)
        self.assertEqual(
            cookie_manager.build_portable_relative_cookie_path("cookies\\account_2.json"),
            "cookies/account_2.json"
        )

        # 3. Cross-platform resolution handles Windows backslashes and auto-discovers copied files
        with tempfile.TemporaryDirectory() as temporary_cookies_dir:
            copied_cookie_file = os.path.join(temporary_cookies_dir, "my_copied_twitter_cookies.json")
            with open(copied_cookie_file, "w", encoding="utf-8") as cookie_writer:
                json.dump(raw_extension_cookies, cookie_writer)

            with patch.object(cookie_manager, "COOKIES_DIRECTORY_PATH", temporary_cookies_dir):
                with patch.dict(os.environ, {"X_COOKIE_FILE_PATH": ""}, clear=False):
                    # Resolving a Windows-style backslash path finds the file by basename inside cookies/
                    resolved_from_win_path = cookie_manager.resolve_existing_cookie_file_path(
                        "cookies\\my_copied_twitter_cookies.json"
                    )
                    self.assertEqual(os.path.abspath(resolved_from_win_path), os.path.abspath(copied_cookie_file))

                    # Auto-discovery finds the copied file even when account_default.json does not exist
                    auto_discovered_path = cookie_manager.resolve_existing_cookie_file_path(
                        "cookies/account_default.json"
                    )
                    self.assertEqual(os.path.abspath(auto_discovered_path), os.path.abspath(copied_cookie_file))

        # 4. Interactive GUI login fails fast on headless Linux without DISPLAY (never hangs 300s)
        with patch.object(sys, "platform", "linux"):
            with patch.dict(os.environ, {"DISPLAY": "", "WAYLAND_DISPLAY": ""}, clear=False):
                self.assertFalse(cookie_manager.is_interactive_gui_display_available())
                headless_login_result = cookie_manager._sync_interactive_login_worker("test_headless_acc", timeout_seconds=5)
                self.assertFalse(headless_login_result.get("success", True))
                self.assertIn("headless server", headless_login_result.get("error", "").lower())

    def test_13_keyword_count_consistency_no_run_accumulation_and_failed_run_fallback(self):
        from app.backend.database import (
            create_new_pipeline_run,
            complete_pipeline_run_with_data,
            update_pipeline_run_status,
            delete_pipeline_run_by_id,
        )
        from app.backend.main import build_flat_keywords_list

        # 1. Verify incremental merging NEVER carries forward old Tier 2 topics across runs (no 7,000+ snowball)
        previous_run_topics = [
            {"label": "US Navy Carrier Group Enters Red Sea", "category": "defense", "tier": 1, "terms": ["US Navy Red Sea", "Carrier group Red Sea"]},
            {"label": "India Tests Agni Prime Ballistic Missile", "category": "defense", "tier": 1, "terms": ["India Agni Prime test", "Agni Prime missile"]},
        ]
        # Simulate 400 old Tier 2 topics from a prior run
        for stale_index in range(400):
            previous_run_topics.append({
                "label": f"Old Archive Tier 2 Story {stale_index}",
                "category": "defense",
                "tier": 2,
                "terms": [f"old archive term {stale_index} a", f"old archive term {stale_index} b"]
            })

        fresh_run_topics = [
            {"label": "NATO Conducts Baltic Air Defense Exercise", "category": "defense", "tier": 1, "terms": ["NATO Baltic air defense", "Baltic air defense drill"]},
        ]

        merged_after_run = trends.merge_fresh_topics_with_cached_topics(fresh_run_topics, previous_run_topics)
        self.assertLessEqual(len(merged_after_run), 15)
        for merged_item in merged_after_run:
            self.assertNotEqual(merged_item.get("tier"), 2)
            self.assertFalse(str(merged_item.get("label", "")).startswith("Old Archive Tier 2 Story"))

        # 2. Verify canonical unique keyword count matches build_flat_keywords_list case-insensitively
        duplicate_topics_fixture = [
            {"label": "Topic One", "category": "defense", "tier": 1, "terms": ["F-35 Fighter Sale", "f-35 fighter sale", "Saudi F-35 Deal"]},
            {"label": "Topic Two", "category": "defense", "tier": 2, "terms": ["Saudi F-35 Deal", "Red Sea Naval Patrol", "  "]}
        ]
        canonical_count = trends.count_unique_keywords_in_topics(duplicate_topics_fixture)
        flat_list = build_flat_keywords_list({"topics": duplicate_topics_fixture})
        self.assertEqual(canonical_count, 3)
        self.assertEqual(len(flat_list), canonical_count)

        # 3. Verify /api/runs/latest, /api/runs/{id}, and /api/keywords report identical total_keywords
        #    and fall back to the last completed run when a newer run fails OR completes with empty data
        test_cat_slug = "_test_kw_consistency_cat"
        good_run_id = None
        empty_completed_id = None
        failed_run_id = None
        try:
            good_run_id = create_new_pipeline_run("Worldwide", run_type_name="fresh", category_profile_name=test_cat_slug)
            good_raw = {
                "category_profile": test_cat_slug,
                "news_sources_intel": {"Defense News": ["US Navy deploys destroyer to Red Sea"]},
                "headline_sources_metadata": {},
                "story_clusters": []
            }
            good_kw = {
                "category_profile": test_cat_slug,
                "generated_at": "2026-12-18T10:00:00",
                "country": "Worldwide",
                "sources_consulted": ["Defense News"],
                "total_topics": len(duplicate_topics_fixture),
                "total_keywords": canonical_count,
                "topics": duplicate_topics_fixture
            }
            complete_pipeline_run_with_data(good_run_id, json.dumps(good_raw), json.dumps(good_kw), "good run log")

            # Add an empty shell completed run + a failed run after it
            empty_completed_id = create_new_pipeline_run("Worldwide", run_type_name="incremental", category_profile_name=test_cat_slug)
            complete_pipeline_run_with_data(empty_completed_id, json.dumps({"news_sources_intel": {}}), json.dumps({"topics": []}), "empty run")

            failed_run_id = create_new_pipeline_run("Worldwide", run_type_name="incremental", category_profile_name=test_cat_slug)
            update_pipeline_run_status(failed_run_id, "error", "Simulated crash")

            latest_resp = self.client.get(f"/api/runs/latest?category={test_cat_slug}")
            self.assertEqual(latest_resp.status_code, 200)
            latest_body = latest_resp.json()
            self.assertEqual(latest_body["run_id"], good_run_id)
            self.assertTrue(latest_body["is_fallback_to_last_successful"])
            self.assertEqual(latest_body["keywords"]["total_keywords"], 3)
            self.assertEqual(latest_body["keywords"]["total_topics"], 2)

            single_resp = self.client.get(f"/api/runs/{good_run_id}")
            self.assertEqual(single_resp.status_code, 200)
            self.assertEqual(single_resp.json()["keywords"]["total_keywords"], 3)

            kw_endpoint_resp = self.client.get(f"/api/keywords?run_id={good_run_id}")
            self.assertEqual(kw_endpoint_resp.status_code, 200)
            self.assertEqual(kw_endpoint_resp.json()["total_keywords"], 3)
        finally:
            for cleanup_id in [failed_run_id, empty_completed_id, good_run_id]:
                if cleanup_id is not None:
                    delete_pipeline_run_by_id(cleanup_id)

    def test_14_long_lived_cookie_persistence_and_token_import(self):
        import time as time_module
        from app.backend import cookie_manager
        from app.backend.database import get_all_settings, update_setting_value, sync_settings_to_env_file

        # 1. Verify session-only or short-lived auth_token/ct0 are upgraded to long-lived persistent cookies (>= 90 days)
        short_lived_cookies = [
            {
                "name": "auth_token",
                "value": "dummy_long_auth_token_value_123456",
                "domain": ".x.com",
                "path": "/",
                "session": True,
                "httpOnly": True,
                "secure": True,
                "sameSite": "None"
            },
            {
                "name": "ct0",
                "value": "dummy_long_ct0_value_1234567890",
                "domain": ".x.com",
                "path": "/",
                "expires": time_module.time() + 3600,
                "httpOnly": False,
                "secure": True,
                "sameSite": "Lax"
            }
        ]
        normalized = cookie_manager.normalize_storage_state_payload(short_lived_cookies)
        min_expected_expiry = time_module.time() + (90 * 24 * 60 * 60)
        x_auth_found = False
        x_ct0_found = False
        for item in normalized["cookies"]:
            if item["domain"] == ".x.com" and item["name"] == "auth_token":
                x_auth_found = True
                self.assertIn("expires", item)
                self.assertGreaterEqual(item["expires"], min_expected_expiry)
            if item["domain"] == ".x.com" and item["name"] == "ct0":
                x_ct0_found = True
                self.assertIn("expires", item)
                self.assertGreaterEqual(item["expires"], min_expected_expiry)
        self.assertTrue(x_auth_found)
        self.assertTrue(x_ct0_found)

        # 2. Verify POST /api/cookies/import-tokens creates dual-domain long-lived cookies & restores previous active setting
        previous_active_cookie_path = get_all_settings().get("x_cookie_file_path", "")
        test_account_name = "_test_token_import_acc"
        try:
            resp = self.client.post(
                "/api/cookies/import-tokens",
                json={
                    "account_name": test_account_name,
                    "auth_token": "test_auth_token_abcdef1234567890",
                    "ct0": "test_ct0_token_abcdef1234567890"
                }
            )
            self.assertEqual(resp.status_code, 200)
            body = resp.json()
            self.assertTrue(body["result"]["success"])
            self.assertTrue(body["result"]["has_auth_token"])
            self.assertTrue(body["result"]["has_ct0"])
            self.assertGreaterEqual(body["result"]["x_cookies_count"], 4)
        finally:
            cookie_manager.delete_cookie_account(test_account_name)
            update_setting_value("x_cookie_file_path", previous_active_cookie_path)
            sync_settings_to_env_file({"x_cookie_file_path": previous_active_cookie_path})

    def test_15_firefox_cookies_sqlite_wal_extraction_and_sync_endpoint(self):
        import sqlite3
        import time as time_module
        from unittest.mock import patch
        from app.backend import cookie_manager
        from app.backend.database import get_all_settings, update_setting_value, sync_settings_to_env_file

        previous_active_cookie_path = get_all_settings().get("x_cookie_file_path", "")
        test_account_name = "_test_firefox_sync_acc"

        with tempfile.TemporaryDirectory() as fake_firefox_profile_dir:
            fake_cookies_db = os.path.join(fake_firefox_profile_dir, "cookies.sqlite")
            # Keep connection open in WAL mode just like a live running Firefox browser!
            live_ff_conn = sqlite3.connect(fake_cookies_db)
            try:
                live_ff_conn.execute("PRAGMA journal_mode=WAL")
                live_ff_conn.execute("""
                    CREATE TABLE moz_cookies (
                        id INTEGER PRIMARY KEY,
                        name TEXT,
                        value TEXT,
                        host TEXT,
                        path TEXT,
                        expiry INTEGER,
                        isSecure INTEGER,
                        isHttpOnly INTEGER,
                        sameSite INTEGER
                    )
                """)
                future_exp = int(time_module.time() + 3600)
                live_ff_conn.execute(
                    "INSERT INTO moz_cookies (name, value, host, path, expiry, isSecure, isHttpOnly, sameSite) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    ("auth_token", "ff_live_auth_token_9876543210", ".x.com", "/", future_exp, 1, 1, 0)
                )
                live_ff_conn.execute(
                    "INSERT INTO moz_cookies (name, value, host, path, expiry, isSecure, isHttpOnly, sameSite) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    ("ct0", "ff_live_ct0_token_9876543210", ".x.com", "/", future_exp, 1, 0, 1)
                )
                live_ff_conn.execute(
                    "INSERT INTO moz_cookies (name, value, host, path, expiry, isSecure, isHttpOnly, sameSite) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    ("twid", "u%3D123456789", ".x.com", "/", future_exp, 1, 0, 0)
                )
                live_ff_conn.commit()

                # 1. Direct read while Firefox WAL connection is still open must succeed
                extracted = cookie_manager.read_x_cookies_from_firefox_sqlite(fake_cookies_db)
                names_found = [c["name"] for c in extracted]
                self.assertIn("auth_token", names_found)
                self.assertIn("ct0", names_found)
                self.assertIn("twid", names_found)

                # 2. Both /api/cookies/sync-firefox and /api/cookies/interactive-login capture it seamlessly
                with patch.object(cookie_manager, "find_firefox_cookie_databases", return_value=[fake_cookies_db]):
                    sync_resp = self.client.post(
                        "/api/cookies/sync-firefox",
                        json={"account_name": test_account_name}
                    )
                    self.assertEqual(sync_resp.status_code, 200)
                    sync_body = sync_resp.json()
                    self.assertTrue(sync_body["result"]["success"])
                    self.assertTrue(sync_body["result"]["has_auth_token"])
                    self.assertTrue(sync_body["result"]["has_ct0"])
                    self.assertEqual(sync_body["result"]["source"], "firefox")

                    login_resp = self.client.post(
                        "/api/cookies/interactive-login",
                        json={"account_name": test_account_name, "timeout_seconds": 10, "prefer_firefox_tab": True}
                    )
                    self.assertEqual(login_resp.status_code, 200)
                    login_body = login_resp.json()
                    self.assertTrue(login_body["result"]["success"])
                    self.assertTrue(login_body["result"]["captured_existing"])
            finally:
                live_ff_conn.close()
                cookie_manager.delete_cookie_account(test_account_name)
                update_setting_value("x_cookie_file_path", previous_active_cookie_path)
                sync_settings_to_env_file({"x_cookie_file_path": previous_active_cookie_path})

    def test_16_browse_linux_cookie_directory_and_import_path_and_upload(self):
        import base64
        from app.backend import cookie_manager
        from app.backend.database import get_all_settings, update_setting_value, sync_settings_to_env_file

        previous_active_cookie_path = get_all_settings().get("x_cookie_file_path", "")
        test_acc_path = "_test_browse_path_acc"
        test_acc_upload = "_test_browse_upload_acc"

        with tempfile.TemporaryDirectory() as mock_linux_home:
            hidden_mozilla_dir = os.path.join(mock_linux_home, ".mozilla")
            os.makedirs(hidden_mozilla_dir, exist_ok=True)
            sample_json_file = os.path.join(hidden_mozilla_dir, "exported_x_cookies.json")
            sample_cookie_array = [
                {"name": "auth_token", "value": "browse_auth_token_1234567890", "domain": ".x.com", "path": "/", "secure": True, "httpOnly": True, "sameSite": "no_restriction"},
                {"name": "ct0", "value": "browse_ct0_token_1234567890", "domain": ".x.com", "path": "/", "secure": True, "httpOnly": False, "sameSite": "lax"}
            ]
            with open(sample_json_file, "w", encoding="utf-8") as writer:
                json.dump(sample_cookie_array, writer)

            try:
                # 1. Browse parent directory shows hidden .mozilla folder
                browse_parent_resp = self.client.get(f"/api/cookies/browse-files?path={mock_linux_home}")
                self.assertEqual(browse_parent_resp.status_code, 200)
                browse_parent_body = browse_parent_resp.json()
                self.assertTrue(browse_parent_body["success"])
                dir_names = [d["name"] for d in browse_parent_body["directories"]]
                self.assertIn(".mozilla", dir_names)

                # 2. Browse inside .mozilla shows exported_x_cookies.json
                browse_sub_resp = self.client.get(f"/api/cookies/browse-files?path={hidden_mozilla_dir}")
                self.assertEqual(browse_sub_resp.status_code, 200)
                file_names = [f["name"] for f in browse_sub_resp.json()["cookie_files"]]
                self.assertIn("exported_x_cookies.json", file_names)

                # 3. Import by manual server path
                path_import_resp = self.client.post(
                    "/api/cookies/import-path",
                    json={"account_name": test_acc_path, "file_path": sample_json_file}
                )
                self.assertEqual(path_import_resp.status_code, 200)
                self.assertTrue(path_import_resp.json()["result"]["has_auth_token"])
                self.assertTrue(path_import_resp.json()["result"]["has_ct0"])

                # 4. Import by browser file upload (base64)
                encoded_b64 = base64.b64encode(json.dumps(sample_cookie_array).encode("utf-8")).decode("ascii")
                upload_import_resp = self.client.post(
                    "/api/cookies/import-file",
                    json={"account_name": test_acc_upload, "file_name": "exported_x_cookies.json", "content_base64": encoded_b64}
                )
                self.assertEqual(upload_import_resp.status_code, 200)
                self.assertTrue(upload_import_resp.json()["result"]["has_auth_token"])
                self.assertTrue(upload_import_resp.json()["result"]["has_ct0"])
            finally:
                cookie_manager.delete_cookie_account(test_acc_path)
                cookie_manager.delete_cookie_account(test_acc_upload)
                update_setting_value("x_cookie_file_path", previous_active_cookie_path)
                sync_settings_to_env_file({"x_cookie_file_path": previous_active_cookie_path})


if __name__ == "__main__":
    unittest.main()
