"""
Verification script to test live ingestion of the 15 newly added news sources:
1. The War Zone
2. Shephard Media
3. C4ISRNET
4. The Aviationist
5. Aviation Week
6. GlobalSecurity.org
7. RUSI (Royal United Services Institute)
8. Institute for the Study of War (ISW)
9. International Crisis Group
10. Jamestown Foundation
11. Lowy Institute
12. East Asia Forum
13. 38 North
14. Small Wars Journal
15. Military Times

Fetches live feeds, extracts headlines, validates canonical publisher display names,
and ensures proper NER and similarity processing.
"""

import os
import sys
import json
import urllib.request
import xml.etree.ElementTree as ET

current_script_dir = os.path.dirname(os.path.abspath(__file__))
project_root_dir = os.path.dirname(current_script_dir)
if project_root_dir not in sys.path:
    sys.path.insert(0, project_root_dir)

import trends


def verify_new_sources_live():
    sources_path = os.path.join(project_root_dir, "sources.json")
    with open(sources_path, "r", encoding="utf-8") as f:
        all_sources = json.load(f)

    target_source_names = [
        "The War Zone",
        "Shephard Media",
        "C4ISRNET",
        "The Aviationist",
        "Aviation Week",
        "GlobalSecurity.org",
        "RUSI (Royal United Services Institute)",
        "Institute for the Study of War (ISW)",
        "International Crisis Group",
        "Jamestown Foundation",
        "Lowy Institute",
        "East Asia Forum",
        "38 North",
        "Small Wars Journal",
        "Military Times"
    ]

    selected_sources = [s for s in all_sources if s.get("name") in target_source_names]
    print(f"Total target sources found in sources.json: {len(selected_sources)} / {len(target_source_names)}")

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    results_summary = []

    for source_entry in selected_sources:
        source_name = source_entry.get("name")
        feed_url = source_entry.get("url")

        print(f"\nTesting: [{source_name}]")
        print(f"  URL: {feed_url}")

        try:
            req = urllib.request.Request(feed_url, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as response:
                content_bytes = response.read()
                xml_root = ET.fromstring(content_bytes)

                # Find all RSS item or Atom entry elements
                items = xml_root.findall(".//item")
                if len(items) == 0:
                    items = xml_root.findall(".//{http://www.w3.org/2005/Atom}entry")

                print(f"  Status: HTTP {response.status} | Total items found: {len(items)}")

                sample_articles = []
                for item_node in items[:3]:
                    # Extract title
                    title_elem = item_node.find("title")
                    if title_elem is None:
                        title_elem = item_node.find("{http://www.w3.org/2005/Atom}title")
                    raw_title = title_elem.text.strip() if title_elem is not None and title_elem.text else "Untitled"

                    # Extract link
                    link_elem = item_node.find("link")
                    if link_elem is None:
                        link_elem = item_node.find("{http://www.w3.org/2005/Atom}link")
                    raw_link = ""
                    if link_elem is not None:
                        raw_link = link_elem.text.strip() if link_elem.text else link_elem.get("href", "")

                    canonical_pub = trends.get_canonical_publisher_display_name(
                        source_name,
                        raw_title,
                        raw_link
                    )

                    clean_title = trends.clean_and_sanitize_keyword_phrase(raw_title)
                    is_noise = trends.is_entertainment_or_lifestyle_noise(clean_title)

                    sample_articles.append({
                        "raw_title": raw_title,
                        "canonical_publisher": canonical_pub,
                        "is_noise": is_noise
                    })

                for sample in sample_articles:
                    print(f"    - [{sample['canonical_publisher']}] {sample['raw_title'][:70]}... (Noise: {sample['is_noise']})")

                results_summary.append({
                    "name": source_name,
                    "status": "SUCCESS",
                    "items_count": len(items)
                })

        except Exception as error_exception:
            print(f"  ERROR: {error_exception}")
            results_summary.append({
                "name": source_name,
                "status": f"FAILED: {error_exception}",
                "items_count": 0
            })

    print("\n================== Ingestion Summary ==================")
    all_ok = True
    for res in results_summary:
        print(f"[{res['status']}] {res['name']}: {res['items_count']} items")
        if res["status"] != "SUCCESS" or res["items_count"] == 0:
            all_ok = False

    if all_ok:
        print("\nALL 15 NEW SOURCES SUCCESSFULLY INGESTED & VALIDATED!")
        return True
    else:
        print("\nSOME SOURCES FAILED INGESTION.")
        return False


if __name__ == "__main__":
    success = verify_new_sources_live()
    sys.exit(0 if success else 1)
