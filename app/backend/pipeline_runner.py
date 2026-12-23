import asyncio
import os
import re
import sys
import json
import datetime
import urllib.parse
from typing import List, Dict, Any, Callable, Optional

if sys.platform == "win32":
    try:
        if hasattr(sys.stdout, "reconfigure"):
            sys.stdout.reconfigure(encoding="utf-8", errors="replace")
        if hasattr(sys.stderr, "reconfigure"):
            sys.stderr.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass

# Ensure project root is in sys.path so we can import root modules directly
CURRENT_FILE_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.dirname(CURRENT_FILE_DIRECTORY))
if PROJECT_ROOT_DIRECTORY not in sys.path:
    sys.path.insert(0, PROJECT_ROOT_DIRECTORY)

import concurrent.futures
from browser_use import Browser
from browser_use.browser.events import ScrollEvent
from browser_use.llm import ChatOpenAI, UserMessage

import trends
from app.backend.database import (
    get_all_settings,
    update_setting_value,
    sync_settings_to_env_file,
    create_new_pipeline_run,
    update_pipeline_run_status,
    complete_pipeline_run_with_data,
    record_and_check_articles_history,
    get_latest_completed_run_topics
)
from app.backend import cookie_manager

try:
    import category_manager
except ImportError:
    category_manager = None

# File paths where output artifacts are persisted on disk
SOURCES_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "sources.json")
COUNTRIES_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "countries.json")
RAW_SOURCES_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "raw_sources.json")
KEYWORDS_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "keywords.json")


async def extract_tweets_from_browser_dom_fallback(browser_instance_or_page, max_days_window: int = 35) -> List[str]:
    # Procedural fallback that extracts tweets directly from the live DOM via CDP evaluate.
    # Solves cases where get_state_as_text() serializer collapses tags or omits article boundaries.
    try:
        if hasattr(browser_instance_or_page, "evaluate"):
            current_page = browser_instance_or_page
        else:
            current_page = await browser_instance_or_page.get_current_page()
        if not current_page:
            return []

        raw_json_string = await current_page.evaluate("""
            () => {
                const article_elements = Array.from(document.querySelectorAll('article[data-testid="tweet"], article[role="article"]'));
                const results_list = [];

                for (const article_element of article_elements) {
                    const tweet_text_element = article_element.querySelector('[data-testid="tweetText"]');
                    const tweet_text = tweet_text_element ? tweet_text_element.innerText.trim() : "";

                    if (!tweet_text || tweet_text.length < 15) {
                        continue;
                    }

                    let author_display_name = "";
                    let author_handle = "";
                    const user_header_element = article_element.querySelector('[data-testid="User-Name"]');
                    if (user_header_element) {
                        const header_lines = (user_header_element.innerText || "").split('\\n').map(s => s.trim()).filter(Boolean);
                        if (header_lines.length > 0) {
                            author_display_name = header_lines[0];
                        }
                        for (const line of header_lines) {
                            if (line.startsWith('@')) {
                                author_handle = line;
                                break;
                            }
                        }
                    }

                    const time_element = article_element.querySelector('time');
                    const timestamp_text = time_element ? (time_element.innerText || "").trim() : "";
                    const datetime_iso = time_element ? (time_element.getAttribute('datetime') || "") : "";

                    results_list.push({
                        "author": author_display_name,
                        "handle": author_handle,
                        "text": tweet_text,
                        "timestamp": timestamp_text,
                        "datetime_iso": datetime_iso
                    });
                }
                return JSON.stringify(results_list);
            }
        """)

        if not raw_json_string:
            return []

        parsed_dom_items = json.loads(raw_json_string)
        formatted_tweets_list: List[str] = []
        current_utc_time = datetime.datetime.now(datetime.timezone.utc)

        for tweet_dict in parsed_dom_items:
            author_str = tweet_dict.get("author", "").strip()
            handle_str = tweet_dict.get("handle", "").strip()
            text_str = tweet_dict.get("text", "").strip()
            timestamp_str = tweet_dict.get("timestamp", "").strip()
            datetime_iso_str = tweet_dict.get("datetime_iso", "").strip()

            if handle_str.lower() in ["@real_hm_", "@twitter", "@x"]:
                continue

            is_valid_date = True
            if datetime_iso_str:
                try:
                    iso_clean = datetime_iso_str.replace("Z", "+00:00")
                    tweet_dt = datetime.datetime.fromisoformat(iso_clean)
                    age_seconds = (current_utc_time - tweet_dt).total_seconds()
                    age_days = age_seconds / (24 * 3600)
                    if age_days > max_days_window:
                        is_valid_date = False
                except Exception:
                    is_valid_date = True

            if not is_valid_date:
                continue

            header_parts = []
            if author_str:
                header_parts.append(author_str)
            if handle_str:
                header_parts.append(handle_str)
            if timestamp_str:
                header_parts.append(timestamp_str)

            header_label = " | ".join(header_parts)
            formatted_line = f"[{header_label}] {text_str}" if header_label else text_str

            if formatted_line not in formatted_tweets_list:
                formatted_tweets_list.append(formatted_line)

        return formatted_tweets_list
    except Exception:
        return []


def fetch_single_source_intel(
    source_entry: Dict[str, Any],
    desktop_browser_headers: Dict[str, str],
    active_category_slug: str = "defence"
) -> Dict[str, Any]:
    # Scrapes headlines and metadata for a single news or RSS source inside a worker thread
    source_name = source_entry.get("name", "Unknown Source")
    source_url = source_entry.get("url", "")
    source_type = source_entry.get("type", "web")
    clean_category_slug = str(active_category_slug or "defence").strip().lower()

    active_proxy_configuration = trends.get_configured_proxy_settings()

    headlines_for_source = []
    headline_metadata_map = {}
    log_messages = []

    try:
        if "reuters.com" in source_url.lower() or "reuters" in source_name.lower():
            reuters_records_list = trends.extract_reuters_headlines_and_articles(source_url)
            for r_record_index in range(len(reuters_records_list)):
                single_record = reuters_records_list[r_record_index]
                r_headline = single_record.get("headline", "")
                r_url = single_record.get("url", source_url)
                if r_headline and r_headline not in headlines_for_source and len(headlines_for_source) < 20:
                    headlines_for_source.append(r_headline)
                    headline_metadata_map[r_headline] = {
                        "source_name": "Reuters World News",
                        "headline": r_headline,
                        "url": r_url
                    }
        elif source_type == "rss":
            response = trends.requests.get(
                source_url,
                timeout=12,
                headers=desktop_browser_headers,
                proxies=active_proxy_configuration["requests_proxies"]
            )
            if response.status_code == 200:
                xml_root = trends.ElementTree.fromstring(response.content)
                channel_element = xml_root.find("channel")
                if channel_element is not None:
                    feed_items_slice = channel_element.findall("item")[:25]
                else:
                    # Support Atom feeds (<entry> elements with optional XML namespace)
                    feed_items_slice = xml_root.findall("{http://www.w3.org/2005/Atom}entry")[:25]
                    if len(feed_items_slice) == 0:
                        feed_items_slice = xml_root.findall("entry")[:25]

                for feed_item in feed_items_slice:
                    title_element = feed_item.find("title")
                    if title_element is None:
                        title_element = feed_item.find("{http://www.w3.org/2005/Atom}title")
                    link_element = feed_item.find("link")
                    if link_element is None:
                        link_element = feed_item.find("{http://www.w3.org/2005/Atom}link")
                    guid_element = feed_item.find("guid")
                    desc_element = feed_item.find("description")
                    if desc_element is None:
                        desc_element = feed_item.find("{http://www.w3.org/2005/Atom}summary")

                    if title_element is not None and title_element.text:
                        clean_title = trends.clean_and_sanitize_raw_headline(title_element.text)
                        if len(clean_title) >= 20 and not trends.is_bot_challenge_text(clean_title):
                            if trends.is_navigation_or_tagline_noise(clean_title):
                                continue
                            if clean_category_slug == "defence" and trends.is_entertainment_or_lifestyle_noise(clean_title):
                                continue
                            if not trends.is_specialized_category_domain(source_url, clean_category_slug) and not trends.is_headline_relevant_to_category(clean_title, clean_category_slug):
                                continue
                            if clean_title not in headlines_for_source and len(headlines_for_source) < 25:
                                headlines_for_source.append(clean_title)
                                article_link = source_url
                                if link_element is not None:
                                    if link_element.text and len(link_element.text.strip()) > 0:
                                        article_link = link_element.text.strip()
                                    elif link_element.get("href") and len(str(link_element.get("href")).strip()) > 0:
                                        article_link = urllib.parse.urljoin(source_url, str(link_element.get("href")).strip())
                                # Fallback to <guid> when it holds a direct HTTP permalink
                                if trends.is_homepage_or_section_url(article_link, source_url) and guid_element is not None and guid_element.text:
                                    guid_candidate = guid_element.text.strip()
                                    if guid_candidate.startswith("http://") or guid_candidate.startswith("https://"):
                                        article_link = guid_candidate
                                summary_snippet_text = ""
                                if desc_element is not None and desc_element.text:
                                    summary_snippet_text = trends.clean_dom_tags_and_markdown(desc_element.text)
                                headline_metadata_map[clean_title] = {
                                    "source_name": source_name,
                                    "headline": clean_title,
                                    "url": article_link,
                                    "summary": summary_snippet_text
                                }
        else:
            response = trends.requests.get(
                source_url,
                timeout=12,
                headers=desktop_browser_headers,
                proxies=active_proxy_configuration["requests_proxies"]
            )
            if response.status_code == 200:
                html_soup = trends.BeautifulSoup(response.text, "html.parser")
                for unwanted_tag in html_soup.find_all(["footer", "nav", "aside", "header", "script", "style"]):
                    unwanted_tag.decompose()
                for unwanted_container in html_soup.find_all(attrs={"class": re.compile(r'footer|archive|pagination|sidebar|related|recommended|most-popular|most-read', re.IGNORECASE)}):
                    unwanted_container.decompose()
                for unwanted_container in html_soup.find_all(attrs={"id": re.compile(r'footer|archive|pagination|sidebar|related|recommended|most-popular|most-read', re.IGNORECASE)}):
                    unwanted_container.decompose()

                if "geo.tv" in source_url.lower():
                    geo_breaking_elements = html_soup.find_all(class_=re.compile(r'breaking|top-story', re.IGNORECASE))
                    for breaking_container in geo_breaking_elements:
                        for breaking_candidate in breaking_container.find_all(["a", "h1", "h2"]):
                            raw_breaking = breaking_candidate.get_text(separator=" ", strip=True)
                            clean_breaking = trends.clean_headline_for_search_term(raw_breaking)
                            if len(clean_breaking) > 25 and len(clean_breaking) < 160 and not trends.is_bot_challenge_text(clean_breaking):
                                # Require category relevance so general Geo TV breaking items (e.g. vapes/cricket) never leak into defence
                                if clean_category_slug == "defence" and trends.is_entertainment_or_lifestyle_noise(clean_breaking):
                                    continue
                                if not trends.is_headline_relevant_to_category(clean_breaking, clean_category_slug):
                                    continue
                                b_article_link = trends.extract_best_article_url_for_html_tag(
                                    breaking_candidate,
                                    source_url,
                                    clean_breaking
                                )
                                if clean_breaking not in headlines_for_source and len(headlines_for_source) < 20:
                                    headlines_for_source.append(clean_breaking)
                                    headline_metadata_map[clean_breaking] = {
                                        "source_name": source_name,
                                        "headline": clean_breaking,
                                        "url": b_article_link
                                    }
                                elif clean_breaking in headline_metadata_map:
                                    existing_b_url = headline_metadata_map[clean_breaking].get("url", "")
                                    if trends.is_homepage_or_section_url(existing_b_url, source_url) and not trends.is_homepage_or_section_url(b_article_link, source_url):
                                        headline_metadata_map[clean_breaking]["url"] = b_article_link

                for header_tag in html_soup.find_all(["h1", "h2", "h3", "h4", "a"]):
                    # Skip download links for PDF documents, spreadsheets, and circular files
                    tag_href = header_tag.get("href", "")
                    if not tag_href:
                        wrapping_anchor = header_tag.find_parent("a", href=True)
                        if wrapping_anchor is not None:
                            tag_href = wrapping_anchor.get("href", "")
                    if tag_href and re.search(r'\.(pdf|docx?|xlsx?|pptx?)($|\?)', str(tag_href), flags=re.IGNORECASE):
                        continue

                    raw_text = header_tag.get_text(separator=" ", strip=True)
                    clean_title = trends.clean_and_sanitize_raw_headline(raw_text)

                    if re.match(r'^(yesterday|today|tomorrow)\s+at\s+', clean_title, flags=re.IGNORECASE):
                        continue

                    if len(clean_title) >= 25 and len(clean_title) < 180 and not trends.is_bot_challenge_text(clean_title):
                        if trends.is_navigation_or_tagline_noise(clean_title):
                            continue
                        if clean_category_slug == "defence" and trends.is_entertainment_or_lifestyle_noise(clean_title):
                            continue
                        if not trends.is_specialized_category_domain(source_url, clean_category_slug) and not trends.is_headline_relevant_to_category(clean_title, clean_category_slug):
                            continue

                        article_link = trends.extract_best_article_url_for_html_tag(
                            header_tag,
                            source_url,
                            clean_title
                        )

                        if clean_title in headlines_for_source:
                            # Upgrade previously stored homepage/section URL if this matching DOM node has a direct article URL
                            if clean_title in headline_metadata_map:
                                existing_stored_url = headline_metadata_map[clean_title].get("url", "")
                                if trends.is_homepage_or_section_url(existing_stored_url, source_url) and not trends.is_homepage_or_section_url(article_link, source_url):
                                    headline_metadata_map[clean_title]["url"] = article_link
                        elif len(headlines_for_source) < 25:
                            headlines_for_source.append(clean_title)
                            headline_metadata_map[clean_title] = {
                                "source_name": source_name,
                                "headline": clean_title,
                                "url": article_link
                            }
    except Exception as primary_fetch_error:
        log_messages.append(f"Notice fetching {source_name}: {str(primary_fetch_error)}")

    # Fallback 1: Reuters fallback if zero extracted
    if len(headlines_for_source) == 0 and ("reuters.com" in source_url.lower() or "reuters" in source_name.lower()):
        try:
            reuters_records_list = trends.extract_reuters_headlines_and_articles(source_url)
            for r_record_index in range(len(reuters_records_list)):
                single_record = reuters_records_list[r_record_index]
                r_headline = single_record.get("headline", "")
                r_url = single_record.get("url", source_url)
                if r_headline and r_headline not in headlines_for_source and len(headlines_for_source) < 20:
                    headlines_for_source.append(r_headline)
                    headline_metadata_map[r_headline] = {
                        "source_name": "Reuters World News",
                        "headline": r_headline,
                        "url": r_url
                    }
        except Exception:
            pass

    # Fallback 2: Dawn fallback if zero extracted
    if len(headlines_for_source) == 0 and "dawn.com" in source_url:
        try:
            dawn_rss_response = trends.requests.get(
                "https://www.dawn.com/feed",
                timeout=12,
                headers=desktop_browser_headers,
                proxies=active_proxy_configuration["requests_proxies"]
            )
            if dawn_rss_response.status_code == 200:
                dawn_xml_root = trends.ElementTree.fromstring(dawn_rss_response.content)
                for dawn_item in dawn_xml_root.findall(".//item"):
                    dawn_title = dawn_item.find("title")
                    dawn_link = dawn_item.find("link")
                    dawn_desc = dawn_item.find("description")
                    if dawn_title is not None and dawn_title.text:
                        dawn_clean_title = trends.clean_dom_tags_and_markdown(dawn_title.text)
                        if len(dawn_clean_title) > 15 and not trends.is_bot_challenge_text(dawn_clean_title):
                            if trends.is_navigation_or_tagline_noise(dawn_clean_title):
                                continue
                            if clean_category_slug == "defence" and trends.is_entertainment_or_lifestyle_noise(dawn_clean_title):
                                continue
                            if not trends.is_headline_relevant_to_category(dawn_clean_title, clean_category_slug):
                                continue
                            if dawn_clean_title not in headlines_for_source:
                                headlines_for_source.append(dawn_clean_title)
                                d_url = dawn_link.text.strip() if (dawn_link is not None and dawn_link.text) else source_url
                                dawn_summary_text = ""
                                if dawn_desc is not None and dawn_desc.text:
                                    dawn_summary_text = trends.clean_dom_tags_and_markdown(dawn_desc.text)
                                headline_metadata_map[dawn_clean_title] = {
                                    "source_name": "Dawn News",
                                    "headline": dawn_clean_title,
                                    "url": d_url,
                                    "summary": dawn_summary_text
                                }
        except Exception:
            pass

    # Fallback 3: Universal RSS search fallback for ANY source domain that returned fewer than 5 headlines
    if len(headlines_for_source) < 5:
        parsed_source_url = trends.urllib.parse.urlparse(source_url)
        fallback_target_domain = parsed_source_url.netloc.lower().replace("www.", "").strip()

        if len(fallback_target_domain) > 3 and "." in fallback_target_domain:
            try:
                if fallback_target_domain.endswith(".in") or "india" in fallback_target_domain:
                    google_news_rss_url = f"https://news.google.com/rss/search?q=site:{fallback_target_domain}&hl=en-IN&gl=IN&ceid=IN:en"
                else:
                    google_news_rss_url = f"https://news.google.com/rss/search?q=site:{fallback_target_domain}&hl=en&gl=US&ceid=US:en"
                rss_fallback_response = trends.requests.get(
                    google_news_rss_url,
                    timeout=12,
                    headers=desktop_browser_headers,
                    proxies=active_proxy_configuration["requests_proxies"]
                )
                if rss_fallback_response.status_code == 200:
                    rss_xml_root = trends.ElementTree.fromstring(rss_fallback_response.content)
                    for rss_item in rss_xml_root.findall(".//item"):
                        title_elem = rss_item.find("title")
                        link_elem = rss_item.find("link")
                        desc_elem = rss_item.find("description")
                        if title_elem is not None and title_elem.text:
                            clean_rss_title = trends.clean_and_sanitize_raw_headline(title_elem.text)
                            if len(clean_rss_title) >= 20 and not trends.is_bot_challenge_text(clean_rss_title):
                                # Apply noise and relevance checks on fallback RSS items so sports/lifestyle do not leak in
                                if trends.is_navigation_or_tagline_noise(clean_rss_title):
                                    continue
                                if clean_category_slug == "defence" and trends.is_entertainment_or_lifestyle_noise(clean_rss_title):
                                    continue
                                if not trends.is_specialized_category_domain(source_url, clean_category_slug) and not trends.is_headline_relevant_to_category(clean_rss_title, clean_category_slug):
                                    continue
                                if clean_rss_title not in headlines_for_source and len(headlines_for_source) < 25:
                                    headlines_for_source.append(clean_rss_title)
                                    rss_article_link = link_elem.text.strip() if (link_elem is not None and link_elem.text) else source_url
                                    summary_text = ""
                                    if desc_elem is not None and desc_elem.text:
                                        summary_text = trends.clean_dom_tags_and_markdown(desc_elem.text)
                                    headline_metadata_map[clean_rss_title] = {
                                        "source_name": source_name,
                                        "headline": clean_rss_title,
                                        "url": rss_article_link,
                                        "summary": summary_text
                                    }
            except Exception:
                pass

    return {
        "source_name": source_name,
        "source_url": source_url,
        "headlines": headlines_for_source[:25],
        "metadata_map": headline_metadata_map,
        "log_messages": log_messages
    }


async def launch_and_initialize_browser_session(
    settings_dictionary: Dict[str, str],
    cancellation_event: asyncio.Event,
    log_and_record: Callable[[str, str], Any],
    run_identifier: int
) -> Optional[Any]:
    # Procedurally initializes and configures a resilient Chrome browser session.
    # Handles cookie discovery, interactive user login prompt if needed,
    # window foregrounding, and high-speed CDP resource interception.
    is_headless = settings_dictionary.get("headless_mode", "true") == "true"
    use_real_chrome = settings_dictionary.get("use_real_chrome", "true") == "true"
    browser_mode_string = "Headless Background" if is_headless else "Headful Visible Window"
    await log_and_record("BROWSER", f"Launching Chrome ({browser_mode_string}, RealProfile: {use_real_chrome})...")

    application_settings = get_all_settings()
    configured_cookie_file_path = application_settings.get("x_cookie_file_path", "")
    is_ask_for_login_enabled = (application_settings.get("ask_for_login_enabled", "false").lower() == "true")

    # Resolve configured path cross-platform (handles Windows backslashes on Linux)
    # and auto-discover any copied cookie JSON file inside ./cookies/
    resolved_cookie_file_path = cookie_manager.resolve_existing_cookie_file_path(configured_cookie_file_path)
    is_cookie_file_present = bool(resolved_cookie_file_path and os.path.exists(resolved_cookie_file_path))

    if is_cookie_file_present:
        configured_cookie_file_path = resolved_cookie_file_path
        portable_relative_path = cookie_manager.build_portable_relative_cookie_path(
            os.path.basename(resolved_cookie_file_path)
        )
        if portable_relative_path != application_settings.get("x_cookie_file_path", ""):
            update_setting_value("x_cookie_file_path", portable_relative_path)
            sync_settings_to_env_file({"x_cookie_file_path": portable_relative_path})
            await log_and_record("INFO", f"Auto-selected X.com cookie file: {portable_relative_path}")

    if not is_cookie_file_present:
        is_gui_available = cookie_manager.is_interactive_gui_display_available()
        if is_gui_available and is_ask_for_login_enabled:
            await log_and_record(
                "WARN",
                "No X.com session cookies found on this system. Automatically opening 'Add Account' visible window to prompt for login..."
            )
            suggested_account_name = cookie_manager.get_suggested_next_account_name()
            login_result = await cookie_manager.capture_interactive_login_session(
                raw_account_name=suggested_account_name,
                timeout_seconds=300,
                cancellation_event=cancellation_event
            )

            if cancellation_event.is_set():
                await log_and_record("WARN", "Pipeline execution cancelled by user during X.com authentication.")
                update_pipeline_run_status(run_identifier, "cancelled", "Cancelled by user during login")
                return None

            if login_result.get("success"):
                new_cookie_relative_path = login_result.get("relative_path", "")
                update_setting_value("x_cookie_file_path", new_cookie_relative_path)
                sync_settings_to_env_file({"x_cookie_file_path": new_cookie_relative_path})
                configured_cookie_file_path = login_result.get("file_path", "") or new_cookie_relative_path
                detected_label = login_result.get("detected_account", "") or suggested_account_name
                await log_and_record("SUCCESS", f"X.com login completed! Saved authenticated session for {detected_label}.")
            else:
                await log_and_record("WARN", f"Interactive login note: {login_result.get('error', 'Timed out')}")
        else:
            await log_and_record(
                "WARN",
                "No X.com cookie JSON file found in ./cookies/. Proceeding without interactive GUI login "
                "(upload cookies via Settings -> Import JSON or copy a cookie .json file into ./cookies/)."
            )

    browser_instance = await trends.create_resilient_browser_instance(
        is_headless_mode=is_headless,
        should_use_real_system_profile=use_real_chrome,
        profile_directory_name="agent_profile",
        storage_state_file_path=configured_cookie_file_path,
        log_callback_function=log_and_record
    )

    await browser_instance.start()

    if configured_cookie_file_path and os.path.exists(configured_cookie_file_path):
        await trends.inject_storage_state_into_browser_instance(
            browser_instance,
            configured_cookie_file_path,
            log_callback_function=log_and_record
        )

    if not is_headless:
        agent_browser_process_id = trends.get_browser_process_id(browser_instance)
        trends.bring_chrome_window_to_foreground(target_process_id=agent_browser_process_id)

    is_x_authenticated = await trends.ensure_x_logged_in_or_prompt_user(
        browser_instance=browser_instance,
        log_callback_function=log_and_record,
        cancellation_event=cancellation_event,
        ask_for_login_enabled=is_ask_for_login_enabled,
        storage_state_file_path=configured_cookie_file_path
    )

    if not is_x_authenticated and cancellation_event.is_set():
        await log_and_record("WARN", "Pipeline execution cancelled by user during X.com authentication.")
        update_pipeline_run_status(run_identifier, "cancelled", "Cancelled by user during login")
        return None

    await trends.enable_browser_resource_interception(
        browser_instance=browser_instance,
        log_callback_function=log_and_record
    )

    return browser_instance


async def run_single_country_pipeline(
    target_country_name: str,
    country_index: int,
    total_countries_count: int,
    settings_dictionary: Dict[str, str],
    log_callback_function: Callable[[str, str], Any],
    progress_callback_function: Callable[[str, int, int, str, Optional[str]], Any],
    cancellation_event: asyncio.Event,
    collected_log_lines_list: List[str],
    is_fresh_run: bool = False,
    category_profile_name: Optional[str] = None
) -> Optional[Dict[str, Any]]:
    # Determine active category profile (e.g. 'defence', 'research')
    if category_profile_name:
        active_category_slug = category_profile_name
    elif settings_dictionary.get("active_category_profile"):
        active_category_slug = settings_dictionary.get("active_category_profile")
    elif category_manager is not None:
        active_category_slug = category_manager.get_active_category_slug()
    else:
        active_category_slug = "defence"

    # Determine execution mode: fresh isolated run vs incremental run
    run_type_label = "fresh" if is_fresh_run else "incremental"
    # Create run entry in SQLite database with category profile
    run_identifier = create_new_pipeline_run(
        target_country_name,
        run_type_name=run_type_label,
        category_profile_name=active_category_slug
    )

    async def log_and_record(level_name: str, log_message_text: str):
        timestamp_string = datetime.datetime.now().strftime("%H:%M:%S")
        formatted_line = f"[{timestamp_string}] [{level_name}] {log_message_text}"
        collected_log_lines_list.append(formatted_line)
        await log_callback_function(level_name, log_message_text)

    # 1. Look up country configuration
    available_countries_list = trends.load_countries_configuration_file()
    selected_country_data = trends.find_target_country_by_name(target_country_name, available_countries_list)

    if selected_country_data is not None:
        country_slug_name = selected_country_data.get("slug", selected_country_data.get("trends24_slug", ""))
    else:
        if target_country_name.strip().lower() in ["worldwide", "global", "all"]:
            country_slug_name = ""
        else:
            country_slug_name = target_country_name.strip().lower().replace(" ", "-")

    if is_fresh_run:
        await log_and_record("STEP", f"[RUN #{run_identifier}] Starting FRESH intelligence pipeline run for category: '{active_category_slug}'. Previous runs remain preserved in database.")
    else:
        await log_and_record("STEP", f"[RUN #{run_identifier}] Starting INCREMENTAL intelligence pipeline run for category: '{active_category_slug}' on top of existing fetched results.")
    await progress_callback_function("init", 1, 5, f"Initializing pipeline for {active_category_slug}...", "")

    is_headless_mode = (settings_dictionary.get("headless_mode", "true").lower() == "true")
    if not is_headless_mode:
        await log_and_record("INFO", "Headful Mode Active: Google Chrome will visibly open on your screen when browser scraping begins.")
    else:
        await log_and_record("INFO", "Headless Mode Active: Chrome will run quietly in the background.")

    # Check for user cancellation
    if cancellation_event.is_set():
        await log_and_record("WARN", "Pipeline execution cancelled by user.")
        update_pipeline_run_status(run_identifier, "cancelled", "Cancelled by user before scraping")
        return None

    # PHASE 1: Ingest ground truth news headlines from configured sources first
    await log_and_record("STEP", f"[1/4] Ingesting authoritative headlines from configured news and RSS sources for '{active_category_slug}'...")
    await progress_callback_function("news_sources", 1, 5, f"Ingesting ground truth news for {target_country_name} ({active_category_slug})...", target_country_name)
    
    configured_sources_list = trends.load_sources_configuration_file(category_slug=active_category_slug)
    news_sources_intel_dictionary: Dict[str, List[str]] = {}
    headline_sources_metadata_map: Dict[str, Dict[str, str]] = {}
    geo_live_banner_data: Optional[Dict[str, Any]] = None

    # Step 1A: Extract top articles from Google News search tabs via direct RSS (category-tailored)
    await log_and_record("STEP", f"Extracting top headlines and summaries from Google News search tabs for '{active_category_slug}'...")
    is_headless_setting = settings_dictionary.get("headless_mode", "true") == "true"
    use_real_chrome_setting = settings_dictionary.get("use_real_chrome", "true") == "true"
    try:
        google_intel_dictionary, google_metadata_map = await trends.extract_google_news_sources(
            should_use_real_chrome=use_real_chrome_setting,
            is_headless=is_headless_setting,
            log_callback_function=log_and_record,
            category_slug=active_category_slug
        )
        for category_name_key, headlines_for_category in google_intel_dictionary.items():
            news_sources_intel_dictionary[category_name_key] = headlines_for_category
        for headline_key, metadata_value in google_metadata_map.items():
            headline_sources_metadata_map[headline_key] = metadata_value
        await log_and_record("SUCCESS", f"Extracted {len(google_metadata_map)} articles across Google News tabs for '{active_category_slug}'.")
    except Exception as google_news_extraction_error:
        await log_and_record("WARN", f"Google News extraction warning: {str(google_news_extraction_error)}")

    # Step 1B: Extract Geo TV live breaking banner (Defence category only)
    if active_category_slug == "defence":
        await log_and_record("STEP", "Extracting Geo TV live breaking banner and live updates via browser-agent...")
        try:
            geo_live_banner_data = await trends.extract_geo_live_breaking_banner_and_liveblog(
                browser_instance=None,
                should_use_real_chrome=use_real_chrome_setting,
                is_headless=is_headless_setting,
                log_callback_function=log_and_record
            )
            if geo_live_banner_data and geo_live_banner_data.get("headline"):
                live_headline = geo_live_banner_data["headline"]
                # Only ingest Geo TV live breaking headline into defence if it is genuinely defence/geopolitics news
                is_live_headline_valid_defence = (
                    not trends.is_entertainment_or_lifestyle_noise(live_headline)
                    and trends.is_headline_relevant_to_category(live_headline, "defence")
                )
                if is_live_headline_valid_defence:
                    if "Geo TV Front Page" not in news_sources_intel_dictionary:
                        news_sources_intel_dictionary["Geo TV Front Page"] = []
                    if live_headline not in news_sources_intel_dictionary["Geo TV Front Page"]:
                        news_sources_intel_dictionary["Geo TV Front Page"].insert(0, live_headline)
                    headline_sources_metadata_map[live_headline] = geo_live_banner_data
                    await log_and_record("SUCCESS", f"Captured Geo TV Live Breaking Story: '{live_headline[:70]}...' -> {geo_live_banner_data.get('url')}")
                else:
                    geo_live_banner_data = None
                    await log_and_record("INFO", f"Filtered out non-defence Geo TV live banner headline: '{live_headline[:70]}...'")

                # Ingest all relevant defence liveblog sub-articles with direct anchor URLs
                liveblog_sub_articles = geo_live_banner_data.get("sub_articles", []) if geo_live_banner_data else []
                ingested_sub_count = 0
                for sub_item in liveblog_sub_articles:
                    sub_headline_title = sub_item.get("headline", "")
                    if sub_headline_title:
                        if trends.is_entertainment_or_lifestyle_noise(sub_headline_title):
                            continue
                        if not trends.is_headline_relevant_to_category(sub_headline_title, "defence"):
                            continue
                        if sub_headline_title not in news_sources_intel_dictionary["Geo TV Front Page"]:
                            news_sources_intel_dictionary["Geo TV Front Page"].append(sub_headline_title)
                        headline_sources_metadata_map[sub_headline_title] = sub_item
                        ingested_sub_count = ingested_sub_count + 1
                if ingested_sub_count > 0:
                    await log_and_record("SUCCESS", f"Ingested {ingested_sub_count} defence live updates from Geo TV liveblog ({geo_live_banner_data.get('url')})")
        except Exception as geo_live_error:
            await log_and_record("WARN", f"Geo TV live banner extraction warning: {str(geo_live_error)}")
    else:
        await log_and_record("INFO", f"Skipping Geo TV regional breaking banner for category '{active_category_slug}'.")


    desktop_browser_headers = {
        "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,*/*;q=0.8",
        "Accept-Language": "en-US,en;q=0.9"
    }

    # Filter enabled news/RSS sources (excluding X accounts which are processed via browser in Phase 2)
    active_sources_list = []
    for source_entry in configured_sources_list:
        is_source_enabled = source_entry.get("enabled", True)
        source_type = source_entry.get("type", "web")
        source_url = source_entry.get("url", "")
        if not is_source_enabled:
            continue
        if source_type in ["x_account", "twitter", "x"] or "x.com/" in source_url or "twitter.com/" in source_url:
            continue
        active_sources_list.append(source_entry)

    await log_and_record("INFO", f"Ingesting {len(active_sources_list)} news and RSS sources in parallel (12 workers)...")

    loop = asyncio.get_event_loop()
    with concurrent.futures.ThreadPoolExecutor(max_workers=12) as thread_pool_executor:
        fetch_tasks = []
        for source_item in active_sources_list:
            fetch_task = loop.run_in_executor(
                thread_pool_executor,
                fetch_single_source_intel,
                source_item,
                desktop_browser_headers,
                active_category_slug
            )
            fetch_tasks.append(fetch_task)

        parallel_results_list = await asyncio.gather(*fetch_tasks, return_exceptions=True)

    for result_item in parallel_results_list:
        if isinstance(result_item, dict):
            s_name = result_item.get("source_name", "Unknown")
            s_headlines = result_item.get("headlines", [])
            s_meta = result_item.get("metadata_map", {})
            s_logs = result_item.get("log_messages", [])

            for single_log in s_logs:
                await log_and_record("WARN", single_log)

            if s_name == "Geo TV Front Page" and geo_live_banner_data and geo_live_banner_data.get("headline"):
                live_h = geo_live_banner_data["headline"]
                if live_h not in s_headlines:
                    s_headlines.insert(0, live_h)

            news_sources_intel_dictionary[s_name] = s_headlines
            for hl_key, meta_val in s_meta.items():
                headline_sources_metadata_map[hl_key] = meta_val

            if len(s_headlines) > 0:
                await log_and_record("SUCCESS", f"Extracted {len(s_headlines)} headlines from {s_name}.")
            else:
                news_sources_intel_dictionary[s_name] = []
        else:
            await log_and_record("WARN", f"Parallel source fetch exception: {str(result_item)}")

    if cancellation_event.is_set():
        await log_and_record("WARN", "Pipeline execution cancelled by user.")
        update_pipeline_run_status(run_identifier, "cancelled", "Cancelled by user during news ingestion")
        return None

    all_trends24_topics_list = [] # empty placeholders for future use if trends24.com scraping is implemented
    relevant_trends24_topics_list = []

    max_tweets_target = int(settings_dictionary.get("maximum_tweets_per_trend", "20"))
    max_scroll_rounds = int(settings_dictionary.get("maximum_scroll_rounds", "12"))
    is_headless = settings_dictionary.get("headless_mode", "true") == "true"
    use_real_chrome = settings_dictionary.get("use_real_chrome", "true") == "true"

    x_native_intel_dictionary = {
        "country": target_country_name,
        "trends_observed": [],
        "sample_tweets_by_trend": {}
    }
    curated_x_sources_tweets: Dict[str, List[str]] = {}

    browser_instance = None
    try:
        if active_category_slug == "defence":
            # PHASE 2: Launch Chrome browser to scrape configured X defense accounts and explore live trends
            await log_and_record("STEP", f"[2/4] Launching Chrome browser to scrape configured X defense accounts & explore trends...")
            await progress_callback_function("x_accounts", 2, 5, f"Scraping correspondent accounts and X trends for {target_country_name}...", target_country_name)

            browser_instance = await launch_and_initialize_browser_session(
                settings_dictionary=settings_dictionary,
                cancellation_event=cancellation_event,
                log_and_record=log_and_record,
                run_identifier=run_identifier
            )
            if browser_instance is None and cancellation_event.is_set():
                return None

            if browser_instance is not None:
                # Step 3A: Scrape latest 10-15 tweets from configured X correspondent & OSINT accounts
                configured_x_sources_list = []
                for source_item in configured_sources_list:
                    if source_item.get("enabled", True):
                        s_type = source_item.get("type", "web")
                        s_url = source_item.get("url", "")
                        if s_type in ["x_account", "twitter", "x"] or "x.com/" in s_url or "twitter.com/" in s_url:
                            configured_x_sources_list.append(source_item)

                if len(configured_x_sources_list) > 0:
                    await log_and_record("STEP", f"Scraping latest 10-15 tweets from {len(configured_x_sources_list)} defense correspondent & OSINT accounts...")
                    for x_source_index in range(len(configured_x_sources_list)):
                        if cancellation_event.is_set():
                            break

                        x_source_entry = configured_x_sources_list[x_source_index]
                        account_name = x_source_entry.get("name", "X Source")
                        account_url = x_source_entry.get("url", "")

                        # Handle handle redirection e.g. BBCJonathanBeale -> bealejonathan
                        if "bbcjonathanbeale" in account_url.lower():
                            account_url = "https://x.com/bealejonathan"

                        await log_and_record("BROWSER", f"[X Source {x_source_index + 1}/{len(configured_x_sources_list)}] Scraping latest tweets for: {account_name} ({account_url})")

                        try:
                            await browser_instance.navigate_to(account_url)
                            active_page = await browser_instance.get_current_page()

                            # Reactively wait up to 6 seconds for tweet articles to render in DOM
                            await trends.wait_for_tweet_elements_reactively(active_page, timeout_milliseconds=6000)

                            collected_account_tweets: List[str] = []
                            for scroll_round in range(5):
                                if cancellation_event.is_set():
                                    break

                                # Extract fresh tweets directly from DOM with 35-day window
                                fresh_account_tweets = await extract_tweets_from_browser_dom_fallback(active_page, max_days_window=35)
                                for tweet_str in fresh_account_tweets:
                                    if tweet_str not in collected_account_tweets:
                                        collected_account_tweets.append(tweet_str)

                                if len(collected_account_tweets) >= 15:
                                    break

                                try:
                                    if active_page:
                                        await active_page.evaluate("() => { window.scrollBy(0, 1500); return window.scrollY; }")
                                        await asyncio.sleep(0.4)
                                except Exception:
                                    break

                            await log_and_record("SUCCESS", f"Captured {len(collected_account_tweets)} latest tweets from {account_name}.")
                            curated_x_sources_tweets[account_name] = collected_account_tweets[:15]
                            x_native_intel_dictionary["sample_tweets_by_trend"][account_name] = collected_account_tweets[:15]
                        except Exception as acc_scrape_err:
                            await log_and_record("WARN", f"Notice: Error scraping {account_name}: {str(acc_scrape_err)}")

                # Step 3B: Navigate to X Explore trending to observe active trends
                await log_and_record("BROWSER", "Navigating to https://x.com/explore/tabs/trending to observe active trends...")
                await browser_instance.navigate_to("https://x.com/explore/tabs/trending")
                active_page = await browser_instance.get_current_page()
                if active_page:
                    await active_page.evaluate("""
                        () => new Promise((resolve) => {
                            const starting_timestamp = Date.now();
                            const check_explore_elements = () => {
                                const matching_elements = document.querySelectorAll('[data-testid="trend"], [data-testid="cellInnerDiv"]');
                                if (matching_elements.length > 0) {
                                    resolve(true);
                                    return;
                                }
                                if (Date.now() - starting_timestamp > 5000) {
                                    resolve(false);
                                    return;
                                }
                                setTimeout(check_explore_elements, 100);
                            };
                            check_explore_elements();
                        })
                    """)

                trending_page_state_text = await browser_instance.get_state_as_text()

                if len(trending_page_state_text) < 400 or trending_page_state_text.strip().startswith("<svg"):
                    search_seed = "defense" if target_country_name.strip().lower() in ["worldwide", "global"] else target_country_name
                    await browser_instance.navigate_to(f"https://x.com/search?q={urllib.parse.quote(search_seed)}")
                    active_page = await browser_instance.get_current_page()
                    await trends.wait_for_tweet_elements_reactively(active_page, timeout_milliseconds=4000)
                    await browser_instance.navigate_to("https://x.com/explore/tabs/trending")
                    active_page = await browser_instance.get_current_page()
                    trending_page_state_text = await browser_instance.get_state_as_text()

                for scroll_index in range(2):
                    try:
                        if active_page:
                            await active_page.evaluate("() => { window.scrollBy(0, 1200); return window.scrollY; }")
                            await asyncio.sleep(0.4)
                        state_chunk_text = await browser_instance.get_state_as_text()
                        trending_page_state_text = trending_page_state_text + "\n" + state_chunk_text
                    except Exception:
                        pass

                extracted_trend_names_list: List[str] = trends.extract_x_explore_trends(trending_page_state_text)

                ui_noise_blacklist = [
                    "terms of service", "privacy policy", "cookie policy",
                    "accessibility", "ads info", "more", "settings", "explore",
                    "log in", "sign up", "trending in", "trending with", "show more"
                ]

                # Step 3C: Navigate to X explore news tab
                await log_and_record("BROWSER", "Navigating to https://x.com/explore/tabs/news to extract live curated news topics...")
                try:
                    await browser_instance.navigate_to("https://x.com/explore/tabs/news")
                    active_page = await browser_instance.get_current_page()
                    if active_page:
                        await active_page.evaluate("""
                            () => new Promise((resolve) => {
                                const starting_timestamp = Date.now();
                                const check_news_elements = () => {
                                    const matching_elements = document.querySelectorAll('[data-testid="cellInnerDiv"]');
                                    if (matching_elements.length > 0) {
                                        resolve(true);
                                        return;
                                    }
                                    if (Date.now() - starting_timestamp > 5000) {
                                        resolve(false);
                                        return;
                                    }
                                    setTimeout(check_news_elements, 100);
                                };
                                check_news_elements();
                            })
                        """)

                    news_page_state_text = await browser_instance.get_state_as_text()

                    raw_news_lines_list = news_page_state_text.split("\n")
                    extracted_x_news_topics: List[str] = []

                    for line_idx in range(len(raw_news_lines_list)):
                        raw_news_line = raw_news_lines_list[line_idx].strip()
                        cleaned_news_line = trends.clean_dom_tags_and_markdown(raw_news_line)
                        lower_news_line = cleaned_news_line.lower()

                        if len(cleaned_news_line) < 15 or len(cleaned_news_line) > 160:
                            continue
                        has_noise = False
                        for noise_word in ui_noise_blacklist:
                            if noise_word in lower_news_line:
                                has_noise = True
                                break

                        if has_noise:
                            continue
                        if cleaned_news_line.endswith("posts") or cleaned_news_line.isdigit():
                            continue

                        if cleaned_news_line not in extracted_trend_names_list and cleaned_news_line not in extracted_x_news_topics:
                            if trends.is_strategic_or_defense_trend(cleaned_news_line):
                                extracted_x_news_topics.append(cleaned_news_line)
                                extracted_trend_names_list.append(cleaned_news_line)

                    if len(extracted_x_news_topics) > 0:
                        sample_news_str = ", ".join(extracted_x_news_topics[:5])
                        await log_and_record("SUCCESS", f"Extracted {len(extracted_x_news_topics)} relevant news topics from X news tab: {sample_news_str}")
                except Exception as news_tab_error:
                    await log_and_record("WARN", f"Notice: Error navigating X news tab: {str(news_tab_error)}")

                x_native_intel_dictionary["trends_observed"] = extracted_trend_names_list
                sample_preview_str = ", ".join(extracted_trend_names_list[:6])
                await log_and_record("SUCCESS", f"Identified {len(extracted_trend_names_list)} total trends/news on X.com. Sample: {sample_preview_str}")

                # Step 3D: Identify relevant defense/strategic trending topics on X.com and mine top tweets
                relevant_x_trends_to_mine: List[str] = []
                for candidate_trend in extracted_trend_names_list:
                    if trends.is_strategic_or_defense_trend(candidate_trend):
                        if candidate_trend not in relevant_x_trends_to_mine:
                            relevant_x_trends_to_mine.append(candidate_trend)
                            if len(relevant_x_trends_to_mine) >= 5:
                                break

                for trend_index in range(len(relevant_x_trends_to_mine)):
                    if cancellation_event.is_set():
                        break

                    current_trend_topic = relevant_x_trends_to_mine[trend_index]
                    encoded_topic = urllib.parse.quote(current_trend_topic)
                    trend_search_url = f"https://x.com/search?q={encoded_topic}"

                    await log_and_record("BROWSER", f"[X Trend {trend_index + 1}/{len(relevant_x_trends_to_mine)}] Mining Top tweets for: {current_trend_topic}")
                    try:
                        await browser_instance.navigate_to(trend_search_url)
                        active_page = await browser_instance.get_current_page()
                        await trends.wait_for_tweet_elements_reactively(active_page, timeout_milliseconds=6000)

                        collected_tweets_for_trend: List[str] = []
                        for scroll_round in range(max_scroll_rounds):
                            if cancellation_event.is_set():
                                break

                            fresh_batch_tweets = await extract_tweets_from_browser_dom_fallback(active_page, max_days_window=10)
                            for tweet_text in fresh_batch_tweets:
                                if tweet_text not in collected_tweets_for_trend:
                                    collected_tweets_for_trend.append(tweet_text)

                            if len(collected_tweets_for_trend) >= max_tweets_target:
                                break

                            try:
                                if active_page:
                                    await active_page.evaluate("() => { window.scrollBy(0, 1500); return window.scrollY; }")
                                    await asyncio.sleep(0.4)
                            except Exception:
                                break

                        await log_and_record("SUCCESS", f"Captured {len(collected_tweets_for_trend)} fresh Top tweets for X trend: {current_trend_topic}")
                        x_native_intel_dictionary["sample_tweets_by_trend"][current_trend_topic] = collected_tweets_for_trend[:25]
                    except Exception as trend_scrape_error:
                        await log_and_record("WARN", f"Notice: Error mining trend '{current_trend_topic}': {str(trend_scrape_error)}")

        else:
            await log_and_record("STEP", f"[2/4] Phase 2: Category '{active_category_slug}' focuses on authoritative research feeds. Skipping general X correspondent/explore scraping...")
            await progress_callback_function("x_accounts", 2, 5, f"Phase 2 complete for {target_country_name} ({active_category_slug})", target_country_name)

        # Track article history across runs to identify fresh vs repeating news
        await log_and_record("CACHE", "Checking article history and recording news headlines into database...")
        history_summary = record_and_check_articles_history(headline_sources_metadata_map, run_identifier)
        new_articles_count = history_summary.get("new_articles_count", 0)
        seen_articles_count = history_summary.get("seen_articles_count", 0)
        await log_and_record(
            "CACHE",
            f"Article history evaluated: {new_articles_count} fresh headlines, {seen_articles_count} repeating headlines."
        )

        if is_fresh_run:
            # Fresh Run Mode: Bypassing cached topics to perform a standalone run saved separately in database
            await log_and_record(
                "INFO",
                "Fresh Run Mode: Bypassing prior cached topics. Synthesizing fresh topics independently from scratch."
            )
            cached_previous_topics = []
            new_articles_count = len(headline_sources_metadata_map)
            for single_headline_key, single_metadata_dict in headline_sources_metadata_map.items():
                if isinstance(single_metadata_dict, dict):
                    single_metadata_dict["is_new"] = True
        else:
            # Load only Tier 1 curated topics from the previous completed run.
            # Old Tier 2 topics are excluded here because Phase 5 rebuilds Tier 2 cleanly from
            # the current run's scraped story clusters, preventing run-over-run keyword snowballing.
            raw_cached_topics = get_latest_completed_run_topics(category_profile_name=active_category_slug)
            cached_previous_topics = trends.extract_tier1_topics_only(raw_cached_topics, max_tier1_count=15)

        # PHASE 3: Synthesize news-derived topics & Boolean X queries with Strategic AI Model
        # Passing curated_x_sources_tweets and X explore topics so ground truth and correspondent scoops are fully accounted for!
        await log_and_record("STEP", f"[3/4] Synthesizing news + correspondent topics for '{active_category_slug}' & Boolean X queries with Strategic AI Model...")
        await progress_callback_function("llm_synthesis", 3, 5, f"Synthesizing context-rich keyword phrases for {target_country_name}...", target_country_name)

        endpoint_url = settings_dictionary.get("vllm_base_url", "http://10.13.11.214:8000/v1")
        model_name = settings_dictionary.get("llm_model_name", "qwen3-14b")
        timeout_seconds = int(settings_dictionary.get("llm_timeout_seconds", "300"))

        synthesized_topics_list = []
        try:
            loop = asyncio.get_event_loop()

            # CACHING BRANCH 1: No new articles arrived (0 new headlines) and we have cached topics from previous run
            if len(cached_previous_topics) > 0 and new_articles_count == 0:
                await log_and_record(
                    "CACHE",
                    f"Phase 3 Cache HIT: 0 new headlines detected. Reusing {len(cached_previous_topics)} validated topics from previous run. Saved 100% LLM compute!"
                )
                synthesized_topics_list = [dict(t) for t in cached_previous_topics]
                for topic_cached in synthesized_topics_list:
                    topic_cached["is_fresh"] = False
                    for src_entry in topic_cached.get("sources", []):
                        if isinstance(src_entry, dict):
                            src_entry["is_fresh"] = False

                # Ensure mutual source exclusivity and update current URLs
                trends.correlate_topics_with_sources(synthesized_topics_list, headline_sources_metadata_map, curated_x_sources_tweets, category_slug=active_category_slug)
                resorted_topics = trends.sort_topics_by_editorial_importance(synthesized_topics_list, category_slug=active_category_slug)
                synthesized_topics_list = resorted_topics

            # CACHING BRANCH 2: Incremental synthesis for newly arrived headlines
            elif len(cached_previous_topics) > 0 and new_articles_count > 0:
                await log_and_record(
                    "CACHE",
                    f"Phase 3 Incremental Caching: Detected {new_articles_count} new headlines. Processing ONLY fresh news through LLM to minimize compute..."
                )
                fresh_news_sources_intel_dictionary = {}
                for src_name_key, hl_list in news_sources_intel_dictionary.items():
                    fresh_headlines_for_source = []
                    for h_item in hl_list:
                        meta_item = headline_sources_metadata_map.get(h_item, {})
                        if meta_item.get("is_new", False):
                            fresh_headlines_for_source.append(h_item)
                    if len(fresh_headlines_for_source) > 0:
                        fresh_news_sources_intel_dictionary[src_name_key] = fresh_headlines_for_source

                fresh_synthesized_topics = await loop.run_in_executor(
                    None,
                    trends.synthesize_incremental_topics_for_fresh_news,
                    target_country_name,
                    fresh_news_sources_intel_dictionary,
                    x_native_intel_dictionary.get("trends_observed", []),
                    curated_x_sources_tweets,
                    endpoint_url,
                    model_name,
                    settings_dictionary.get("vllm_api_key", "EMPTY"),
                    min(timeout_seconds, 120),
                    headline_sources_metadata_map,
                    active_category_slug
                )
                await log_and_record(
                    "SUCCESS",
                    f"Incremental synthesis generated {len(fresh_synthesized_topics)} fresh topic rows for {new_articles_count} new headlines."
                )

                # Reset freshness flags on cached topics from previous runs so only new events are flagged
                for cached_topic_item in cached_previous_topics:
                    cached_topic_item["is_fresh"] = False
                    for cached_source_item in cached_topic_item.get("sources", []):
                        if isinstance(cached_source_item, dict):
                            cached_source_item["is_fresh"] = False

                # Merge fresh topics with cached topics
                merged_topics_list = trends.merge_fresh_topics_with_cached_topics(
                    fresh_synthesized_topics,
                    cached_previous_topics
                )

                # Attach sources mutually exclusively
                trends.correlate_topics_with_sources(merged_topics_list, headline_sources_metadata_map, curated_x_sources_tweets, category_slug=active_category_slug)
                resorted_topics = trends.sort_topics_by_editorial_importance(merged_topics_list, category_slug=active_category_slug)
                synthesized_topics_list = resorted_topics

            # CACHING BRANCH 3: Cold start (Run 1, or after database was cleared)
            else:
                await log_and_record("LLM", f"Cold start: Synthesizing topics via {endpoint_url} (Model: {model_name}, Timeout: {timeout_seconds}s)...")
                await log_and_record("INFO", "Headlines will be grouped by TF-IDF similarity before LLM synthesis for better topic deduplication...")
                synthesized_topics_list = await loop.run_in_executor(
                    None,
                    trends.synthesize_topics_from_news_and_trends,
                    target_country_name,
                    news_sources_intel_dictionary,
                    x_native_intel_dictionary.get("trends_observed", []),
                    curated_x_sources_tweets,
                    endpoint_url,
                    model_name,
                    settings_dictionary.get("vllm_api_key", "EMPTY"),
                    timeout_seconds,
                    headline_sources_metadata_map,
                    geo_live_banner_data,
                    active_category_slug
                )
                await log_and_record("SUCCESS", f"LLM synthesis generated {len(synthesized_topics_list)} hot trending story rows with context-rich keywords and Boolean queries.")
                trends.correlate_topics_with_sources(synthesized_topics_list, headline_sources_metadata_map, curated_x_sources_tweets, category_slug=active_category_slug)
                resorted_topics = trends.sort_topics_by_editorial_importance(synthesized_topics_list, category_slug=active_category_slug)
                synthesized_topics_list = resorted_topics

            # Strictly ensure Geo TV Front Page news is at Topic Number 2 for defence category
            if active_category_slug == "defence":
                synthesized_topics_list = trends.ensure_geo_tv_at_position_two(synthesized_topics_list, geo_live_banner_data)

            for topic_preview_index in range(min(3, len(synthesized_topics_list))):
                preview_item = synthesized_topics_list[topic_preview_index]
                await log_and_record("INFO", f"  Topic {topic_preview_index + 1}: {preview_item.get('label')} -> Boolean: {preview_item.get('boolean_query')}")
        except Exception as llm_error:
            await log_and_record("ERROR", f"LLM topic synthesis failed: {str(llm_error)}")

        # PHASE 4: Mine topics on X.com
        if active_category_slug == "defence":
            raw_mine_count = int(settings_dictionary.get("number_of_trends_to_mine", "6"))
            trends_to_mine_count = max(5, min(raw_mine_count, 8))
            tweets_per_topic_target = max_tweets_target
            scroll_rounds_target = max_scroll_rounds
        else:
            # For Research and other non-defence categories: search the 10 hottest scraped topics, scoop 5-6 top tweets each
            trends_to_mine_count = min(len(synthesized_topics_list), 10)
            tweets_per_topic_target = 6  # 5-6 top tweets as explicitly requested
            scroll_rounds_target = 3     # Fast scoop without unnecessary deep scrolling

        queries_to_mine_list: List[Dict[str, str]] = []
        for topic_item in synthesized_topics_list:
            raw_label = topic_item.get("label", "").strip()
            raw_query = topic_item.get("boolean_query", "").strip()

            # Clean search query for X.com
            search_query_text = raw_query
            if len(search_query_text) == 0:
                search_query_text = raw_label

            # If the boolean query is excessively long or complex, take key phrases to ensure X search yields results
            if len(search_query_text) > 80 or " AND " in search_query_text or " OR " in search_query_text:
                terms_list = topic_item.get("terms", [])
                if len(terms_list) >= 2:
                    search_query_text = " ".join(terms_list[:3])
                else:
                    search_query_text = raw_label[:70]

            already_queued = False
            for existing_entry in queries_to_mine_list:
                if existing_entry["query"] == search_query_text or existing_entry["label"] == raw_label:
                    already_queued = True
                    break

            if not already_queued and len(search_query_text) > 0:
                queries_to_mine_list.append({
                    "query": search_query_text,
                    "label": raw_label
                })
                if len(queries_to_mine_list) >= trends_to_mine_count:
                    break

        # Populate observed trends for non-defence categories so UI trends count reflects the active research topics
        if active_category_slug != "defence":
            x_native_intel_dictionary["trends_observed"] = [q_item["label"] for q_item in queries_to_mine_list]

        await log_and_record("STEP", f"[4/4] Mining {len(queries_to_mine_list)} topics on X.com (Scooping top {tweets_per_topic_target} tweets each)...")
        await progress_callback_function("x_mining", 4, 5, f"Mining live tweets on X.com for {target_country_name}...", target_country_name)

        if len(queries_to_mine_list) > 0:
            if browser_instance is None:
                browser_instance = await launch_and_initialize_browser_session(
                    settings_dictionary=settings_dictionary,
                    cancellation_event=cancellation_event,
                    log_and_record=log_and_record,
                    run_identifier=run_identifier
                )

            if browser_instance is not None:
                if not is_headless:
                    agent_browser_process_id = trends.get_browser_process_id(browser_instance)
                    trends.bring_chrome_window_to_foreground(target_process_id=agent_browser_process_id)

                for query_index in range(len(queries_to_mine_list)):
                    if cancellation_event.is_set():
                        break

                    mining_item = queries_to_mine_list[query_index]
                    current_mining_query = mining_item["query"]
                    current_topic_label = mining_item["label"]
                    encoded_query = urllib.parse.quote(current_mining_query)
                    search_url = f"https://x.com/search?q={encoded_query}"

                    await log_and_record("BROWSER", f"[Topic {query_index + 1}/{len(queries_to_mine_list)}] Scooping top tweets for: {current_topic_label[:60]} (Search: {current_mining_query})")
                    try:
                        await browser_instance.navigate_to(search_url)
                        active_page = await browser_instance.get_current_page()
                        await trends.wait_for_tweet_elements_reactively(active_page, timeout_milliseconds=5000)

                        collected_tweets_for_query: List[str] = []
                        for scroll_round in range(scroll_rounds_target):
                            if cancellation_event.is_set():
                                break

                            fresh_batch_tweets = await extract_tweets_from_browser_dom_fallback(active_page, max_days_window=10)
                            for tweet_text in fresh_batch_tweets:
                                if tweet_text not in collected_tweets_for_query:
                                    collected_tweets_for_query.append(tweet_text)

                            if len(collected_tweets_for_query) >= tweets_per_topic_target:
                                break

                            try:
                                if active_page:
                                    await active_page.evaluate("() => { window.scrollBy(0, 1500); return window.scrollY; }")
                                    await asyncio.sleep(0.4)
                            except Exception:
                                break

                        # If Top tab returned 0 tweets, fall back to Latest tab (&f=live) for fresh chronological tweets
                        if len(collected_tweets_for_query) == 0 and not cancellation_event.is_set():
                            try:
                                latest_search_url = f"{search_url}&f=live"
                                await browser_instance.navigate_to(latest_search_url)
                                active_page = await browser_instance.get_current_page()
                                await trends.wait_for_tweet_elements_reactively(active_page, timeout_milliseconds=4000)

                                latest_tweets = await extract_tweets_from_browser_dom_fallback(active_page, max_days_window=10)
                                for tweet_text in latest_tweets:
                                    if tweet_text not in collected_tweets_for_query:
                                        collected_tweets_for_query.append(tweet_text)
                            except Exception:
                                pass

                        captured_tweets_slice = collected_tweets_for_query[:tweets_per_topic_target]
                        await log_and_record("SUCCESS", f"Captured {len(captured_tweets_slice)} tweets for topic: {current_topic_label[:50]}")
                        x_native_intel_dictionary["sample_tweets_by_trend"][current_topic_label] = captured_tweets_slice
                        if current_mining_query != current_topic_label:
                            x_native_intel_dictionary["sample_tweets_by_trend"][current_mining_query] = captured_tweets_slice
                    except Exception as query_scrape_error:
                        await log_and_record("WARN", f"Notice: Error mining topic '{current_topic_label[:40]}': {str(query_scrape_error)}")

        # Attach mined tweets and relevant correspondent tweets to matching synthesized topics
        sample_tweets_map = x_native_intel_dictionary.get("sample_tweets_by_trend", {})
        for topic_item in synthesized_topics_list:
            b_query = topic_item.get("boolean_query", "")
            topic_label = topic_item.get("label", "")
            topic_label_lower = topic_label.lower()
            topic_terms = [t.lower() for t in topic_item.get("terms", [])]

            matched_topic_tweets = []
            if topic_label in sample_tweets_map:
                for tw in sample_tweets_map[topic_label]:
                    if tw not in matched_topic_tweets:
                        matched_topic_tweets.append(tw)
            if b_query in sample_tweets_map:
                for tw in sample_tweets_map[b_query]:
                    if tw not in matched_topic_tweets:
                        matched_topic_tweets.append(tw)
            if b_query in sample_tweets_map:
                for tw in sample_tweets_map[b_query]:
                    if tw not in matched_topic_tweets:
                        matched_topic_tweets.append(tw)

            # Check if any correspondent tweets correlate with this topic
            for acc_name, acc_tweets in curated_x_sources_tweets.items():
                for acc_tw in acc_tweets:
                    acc_tw_lower = acc_tw.lower()
                    is_correlated = False
                    for term in topic_terms:
                        if len(term) > 3 and term in acc_tw_lower:
                            is_correlated = True
                            break
                    if not is_correlated:
                        words = topic_label_lower.split()
                        match_count = 0
                        for w in words:
                            if len(w) > 4 and w in acc_tw_lower:
                                match_count += 1
                        if match_count >= 2:
                            is_correlated = True

                    if is_correlated and acc_tw not in matched_topic_tweets:
                        matched_topic_tweets.append(acc_tw)

            if len(matched_topic_tweets) > 0:
                topic_item["sample_tweets"] = matched_topic_tweets[:25]

    finally:
        if browser_instance is not None:
            # Persist any rotated authenticated X.com cookies (ct0, twid) before closing so sessions stay fresh
            try:
                active_cookie_setting = get_all_settings().get("x_cookie_file_path", "")
                resolved_cookie_save_path = cookie_manager.resolve_existing_cookie_file_path(active_cookie_setting)
                if resolved_cookie_save_path:
                    await cookie_manager.refresh_and_persist_authenticated_cookies(
                        browser_instance,
                        resolved_cookie_save_path
                    )
            except Exception:
                pass
            try:
                await browser_instance.close()
                await log_and_record("BROWSER", "Chrome browser session cleanly closed.")
            except Exception:
                pass

    if cancellation_event.is_set():
        await log_and_record("WARN", "Pipeline execution cancelled by user.")
        update_pipeline_run_status(run_identifier, "cancelled", "Cancelled by user after browser mining")
        return None

    # PHASE 5: Consolidate raw data and save raw_sources.json and keywords.json
    await log_and_record("STEP", "[5/5] Consolidating and saving intelligence artifacts...")
    current_iso_time = datetime.datetime.now().isoformat()

    # Batch-resolve all Google News redirect URLs in headline_sources_metadata_map so saved
    # metadata and UI hyperlinks point straight to the canonical publisher article pages.
    if len(headline_sources_metadata_map) > 0:
        google_news_urls_to_decode = []
        for single_meta_record in headline_sources_metadata_map.values():
            if isinstance(single_meta_record, dict):
                candidate_meta_url = str(single_meta_record.get("url", "")).strip()
                if "news.google.com" in candidate_meta_url:
                    google_news_urls_to_decode.append(candidate_meta_url)

        if len(google_news_urls_to_decode) > 0:
            await log_and_record("INFO", f"Resolving {len(google_news_urls_to_decode)} Google News article links to direct publisher URLs...")
            loop_for_urls = asyncio.get_event_loop()
            await loop_for_urls.run_in_executor(
                None,
                trends.batch_resolve_canonical_article_urls,
                google_news_urls_to_decode,
                16,
                4.0
            )
            for meta_headline_key, single_meta_record in headline_sources_metadata_map.items():
                if isinstance(single_meta_record, dict):
                    raw_meta_url = str(single_meta_record.get("url", "")).strip()
                    if "news.google.com" in raw_meta_url:
                        decoded_direct_url = trends.resolve_canonical_article_url(raw_meta_url, timeout_seconds=4.0)
                        if decoded_direct_url and "news.google.com" not in decoded_direct_url:
                            single_meta_record["url"] = decoded_direct_url

    # Build detailed story clusters enriched with direct URLs for deep analysis
    raw_story_clusters = []
    enriched_story_clusters_list = []
    if len(news_sources_intel_dictionary) > 0:
        raw_story_clusters = trends.group_headlines_into_story_clusters(
            news_sources_intel_dictionary,
            similarity_threshold=0.52,
            headline_sources_metadata_map=headline_sources_metadata_map
        )
        for cluster_entry in raw_story_clusters:
            cluster_articles_list = []
            for single_headline in cluster_entry.get("headlines", []):
                meta_item = headline_sources_metadata_map.get(single_headline, {})
                raw_article_url = str(meta_item.get("url", "")).strip()
                canonical_article_url = trends.resolve_canonical_article_url(raw_article_url)
                canonical_publisher_name = trends.get_canonical_publisher_display_name(
                    meta_item.get("source_name", "Unknown"),
                    single_headline,
                    canonical_article_url
                )

                # Look up extracted entities from cluster_entry["articles"]
                article_entities_dict = {
                    "cities": [],
                    "countries": [],
                    "persons": [],
                    "organizations": [],
                    "hardware_and_pacts": []
                }
                for existing_article_record in cluster_entry.get("articles", []):
                    if existing_article_record.get("headline") == single_headline:
                        article_entities_dict = existing_article_record.get("extracted_entities", article_entities_dict)
                        break

                cluster_articles_list.append({
                    "headline": single_headline,
                    "source_name": canonical_publisher_name,
                    "url": canonical_article_url,
                    "summary": meta_item.get("summary", ""),
                    "is_fresh": bool(meta_item.get("is_new", False)),
                    "first_seen_at": meta_item.get("first_seen_at", ""),
                    "extracted_entities": article_entities_dict
                })

            enriched_story_clusters_list.append({
                "cluster_id": cluster_entry.get("cluster_id"),
                "representative_headline": cluster_entry.get("representative_headline"),
                "headline_count": cluster_entry.get("headline_count"),
                "multi_source": cluster_entry.get("multi_source"),
                "source_names": cluster_entry.get("source_names", []),
                "headlines": cluster_entry.get("headlines", []),
                "articles": cluster_articles_list,
                "is_fresh": bool(cluster_entry.get("is_fresh", False)),
                "fresh_headlines_count": cluster_entry.get("fresh_headlines_count", 0),
                "extracted_entities": cluster_entry.get("extracted_entities", {
                    "cities": [],
                    "countries": [],
                    "persons": [],
                    "organizations": [],
                    "hardware_and_pacts": []
                })
            })

    consolidated_raw_sources = {
        "category_profile": active_category_slug,
        "country": target_country_name,
        "slug": country_slug_name,
        "collected_at": current_iso_time,
        "all_trends24_topics": all_trends24_topics_list,
        "relevant_trends24_topics": relevant_trends24_topics_list,
        "x_trends24_topics": relevant_trends24_topics_list,
        "news_sources_intel": news_sources_intel_dictionary,
        "headline_sources_metadata": headline_sources_metadata_map,
        "curated_x_sources_intel": curated_x_sources_tweets,
        "x_native_explore": x_native_intel_dictionary,
        "story_clusters": enriched_story_clusters_list
    }

    with open(RAW_SOURCES_FILE_PATH, "w", encoding="utf-8") as file_pointer:
        file_pointer.write(json.dumps(consolidated_raw_sources, indent=2, ensure_ascii=False))
    await log_and_record("SUCCESS", f"Saved consolidated raw intelligence to {RAW_SOURCES_FILE_PATH}")

    # Phase 5 Cluster Completeness Safeguard:
    # Ensure that EVERY valid story cluster discovered in raw sources is represented as a topic in keywords.json.
    # If any cluster was not selected for Tier 1 or arrived during an incremental run, synthesize an extended Tier 2 topic.
    if len(raw_story_clusters) > 0:
        extended_uncovered_topics = trends.generate_extended_topics_from_remaining_clusters(
            story_clusters_list=raw_story_clusters,
            existing_topics_list=synthesized_topics_list,
            headline_sources_metadata_map=headline_sources_metadata_map,
            news_sources_intel_dictionary=news_sources_intel_dictionary,
            category_slug=active_category_slug
        )
        if len(extended_uncovered_topics) > 0:
            await log_and_record("INFO", f"Backfilled {len(extended_uncovered_topics)} uncovered story clusters into Tier 2 topics to guarantee 100% intelligence coverage.")
            for uncovered_topic_item in extended_uncovered_topics:
                synthesized_topics_list.append(uncovered_topic_item)

        # Execute comprehensive topic deduplication before source attachment
        # Merges duplicate topics covering the same news event before correlating sources
        synthesized_topics_list = trends.deduplicate_synthesized_topics_using_cosine_similarity(
            synthesized_topics_list,
            similarity_threshold=0.20
        )

        # Re-correlate all topics with sources and direct article URLs
        trends.correlate_topics_with_sources(
            synthesized_topics_list,
            headline_sources_metadata_map,
            curated_x_sources_tweets,
            raw_story_clusters,
            category_slug=active_category_slug
        )

    # Final Strict Placement: Topic Number 2 must ALWAYS be Geo TV news (defence category only)
    if active_category_slug == "defence":
        synthesized_topics_list = trends.ensure_geo_tv_at_position_two(synthesized_topics_list, geo_live_banner_data)

    # Ensure all topic labels and boolean search queries are crisp, date-free, and high-precision
    for topic_item_index in range(len(synthesized_topics_list)):
        current_topic_item = synthesized_topics_list[topic_item_index]
        cleaned_label_text = trends.clean_headline_for_topic_label(current_topic_item.get("label", ""))
        current_topic_item["label"] = cleaned_label_text
        current_topic_terms = current_topic_item.get("terms", [])
        current_topic_item["boolean_query"] = trends.refine_boolean_query_with_buzzwords(
            current_topic_item.get("boolean_query", ""),
            cleaned_label_text,
            terms_list=current_topic_terms
        )

    final_total_keywords_count = trends.count_unique_keywords_in_topics(synthesized_topics_list)
    final_keywords_payload = {
        "category_profile": active_category_slug,
        "generated_at": current_iso_time,
        "country": target_country_name,
        "sources_consulted": [
            "x.com_native_explore_and_tweets"
        ] + [s.get("name", "") for s in configured_sources_list if s.get("enabled", True)],
        "total_topics": len(synthesized_topics_list),
        "total_keywords": final_total_keywords_count,
        "topics": synthesized_topics_list
    }

    raw_sources_json_string = json.dumps(consolidated_raw_sources, indent=2, ensure_ascii=False)
    keywords_json_string = json.dumps(final_keywords_payload, indent=2, ensure_ascii=False)
    full_log_output_string = "\n".join(collected_log_lines_list)

    with open(KEYWORDS_FILE_PATH, "w", encoding="utf-8") as file_pointer:
        file_pointer.write(keywords_json_string)
        
    await log_and_record("SUCCESS", f"Saved final keyword sets with Boolean queries to {KEYWORDS_FILE_PATH}")

    # Persist in SQLite
    complete_pipeline_run_with_data(
        run_identifier,
        raw_sources_json_string,
        keywords_json_string,
        full_log_output_string
    )

    await progress_callback_function("done", 5, 5, f"Pipeline complete for {target_country_name}!", target_country_name)
    await log_and_record("STEP", f"Pipeline successfully completed for {target_country_name}!")

    return {
        "run_id": run_identifier,
        "country_name": target_country_name,
        "raw_sources": consolidated_raw_sources,
        "keywords": final_keywords_payload
    }


async def run_multi_country_pipeline_orchestrator(
    selected_countries_list: List[str],
    log_callback_function: Callable[[str, str], Any],
    progress_callback_function: Callable[[str, int, int, str, Optional[str]], Any],
    status_callback_function: Callable[[str], Any],
    result_callback_function: Callable[[Dict[str, Any]], Any],
    cancellation_event: asyncio.Event,
    is_fresh_run: bool = False,
    category_profile_name: Optional[str] = None
):
    # Set status to running
    await status_callback_function("running")
    settings_dictionary = get_all_settings()

    collected_all_logs: List[str] = []
    latest_completed_result = None

    total_countries = len(selected_countries_list)
    if total_countries == 0:
        selected_countries_list = ["Worldwide"]
        total_countries = 1

    for country_index in range(total_countries):
        if cancellation_event.is_set():
            break

        country_name = selected_countries_list[country_index]
        country_result = await run_single_country_pipeline(
            target_country_name=country_name,
            country_index=country_index,
            total_countries_count=total_countries,
            settings_dictionary=settings_dictionary,
            log_callback_function=log_callback_function,
            progress_callback_function=progress_callback_function,
            cancellation_event=cancellation_event,
            collected_log_lines_list=collected_all_logs,
            is_fresh_run=is_fresh_run,
            category_profile_name=category_profile_name
        )

        if country_result is not None:
            latest_completed_result = country_result

    if cancellation_event.is_set():
        await status_callback_function("cancelled")
    else:
        await status_callback_function("completed")
        if latest_completed_result is not None:
            await result_callback_function(latest_completed_result)
