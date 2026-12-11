import asyncio
import os
import sys
import re
import json
import random
import datetime
from datetime import datetime as dt_class, timezone
from typing import List, Dict, Any, Callable, Optional

# Ensure project root is in sys.path
CURRENT_FILE_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.dirname(CURRENT_FILE_DIRECTORY))
if PROJECT_ROOT_DIRECTORY not in sys.path:
    sys.path.insert(0, PROJECT_ROOT_DIRECTORY)

from browser_use import Browser
from browser_use.browser.events import ScrollEvent

import trends
from app.backend.database import (
    get_all_twitter_handles,
    insert_scraped_tweet,
    update_handle_last_tweet_count,
    create_twitter_scrape_run,
    update_twitter_scrape_run_progress,
    complete_twitter_scrape_run,
    get_all_settings
)


def convert_metric_string_to_number(raw_metric_text: str) -> int: # ensures that metrics like '1.2K', '2.5M', or '1,234' are converted to integers
    # Converts abbreviations like '1.2K' or '2.5M' or '1,234' into pure integers
    if not raw_metric_text:
        return 0
    clean_text = str(raw_metric_text).strip().replace(",", "").lower()
    try:
        if clean_text.endswith("k"):
            numeric_part = float(clean_text[:-1])
            return int(numeric_part * 1000)
        elif clean_text.endswith("m"):
            numeric_part = float(clean_text[:-1])
            return int(numeric_part * 1000000)
        else:
            return int(float(clean_text))
    except Exception:
        return 0


def check_if_timestamp_is_within_past_24_hours(timestamp_text: str) -> bool:
    # Checks if the post was made within the last 24 hours
    if not timestamp_text:
        return False

    clean_text = timestamp_text.strip().lower()

    # Historical years (2006 up to previous year) are definitively NOT in the past 24 hours
    current_year_number = datetime.datetime.now().year
    for past_year_int in range(2006, current_year_number):
        if str(past_year_int) in clean_text:
            return False

    # Relative seconds or minutes: e.g. '45s', '12m', '15 mins ago'
    seconds_or_minutes_match = re.match(r'^(\d+)[sm]$', clean_text)
    if seconds_or_minutes_match:
        return True

    # Relative hours: e.g. '18h', '24h'
    hours_match = re.match(r'^(\d+)h$', clean_text)
    if hours_match:
        hour_integer = int(hours_match.group(1))
        return hour_integer <= 24

    # Literal keywords
    if clean_text in ["now", "just now", "yesterday"]:
        return True

    # Multi-word relative strings
    hours_ago_match = re.match(r'^(\d+)\s+hours?\s+ago$', clean_text)
    if hours_ago_match:
        hour_integer = int(hours_ago_match.group(1))
        return hour_integer <= 24

    minutes_ago_match = re.match(r'^(\d+)\s+(mins?|minutes?)\s+ago$', clean_text)
    if minutes_ago_match:
        return True

    # Absolute dates (e.g. 'Sep 8', 'Sep 7') - only true if matching today or yesterday
    today_date = datetime.datetime.now().date()
    yesterday_date = today_date - datetime.timedelta(days=1)

    for target_date in [today_date, yesterday_date]:
        month_abbreviation = target_date.strftime("%b").lower()
        day_number_string = str(target_date.day)
        day_padded_string = target_date.strftime("%d")

        date_patterns_list = [
            f"{month_abbreviation} {day_number_string}",
            f"{month_abbreviation} {day_padded_string}",
            f"{day_number_string} {month_abbreviation}",
            f"{day_padded_string} {month_abbreviation}"
        ]

        for date_pattern in date_patterns_list:
            if date_pattern in clean_text:
                year_match = re.search(r'\b\d{4}\b', clean_text)
                if year_match:
                    return str(target_date.year) in clean_text
                return True

    return False


def extract_detailed_tweets_from_page_chunks(page_state_text: str, target_handle: str) -> List[Dict[str, Any]]:
    # We support multiple serialized article tag formats (with or without role=article attribute)
    article_chunks = re.split(r'\[\d+\]<article(?:\s+[^>]*)?>', page_state_text)
    extracted_tweets_list = []

    for chunk_index in range(1, len(article_chunks)):
        current_chunk_text = article_chunks[chunk_index]

        # Step 1: Isolate the tweet content by cleanly cutting off before the metrics container (role=group)
        if "role=group" in current_chunk_text:
            group_position_index = current_chunk_text.find("role=group")
            line_break_before_group = current_chunk_text.rfind("\n", 0, group_position_index)
            if line_break_before_group != -1:
                content_part_text = current_chunk_text[:line_break_before_group]
            else:
                content_part_text = current_chunk_text[:group_position_index]
        else:
            content_part_text = current_chunk_text

        # Step 2: Extract engagement metrics (replies, reposts, likes, views, bookmarks)
        replies_count = 0
        reposts_count = 0
        likes_count = 0
        bookmarks_count = 0
        views_count = 0

        group_match = re.search(r'aria-label=([^\n>]+role=group)', current_chunk_text, re.IGNORECASE)
        if group_match:
            group_content_string = group_match.group(1).lower()

            replies_match = re.search(r'(\d+[\d,\.]*k?m?)\s+repl', group_content_string)
            if replies_match:
                replies_count = convert_metric_string_to_number(replies_match.group(1))

            reposts_match = re.search(r'(\d+[\d,\.]*k?m?)\s+repost', group_content_string)
            if reposts_match:
                reposts_count = convert_metric_string_to_number(reposts_match.group(1))

            likes_match = re.search(r'(\d+[\d,\.]*k?m?)\s+like', group_content_string)
            if likes_match:
                likes_count = convert_metric_string_to_number(likes_match.group(1))

            bookmarks_match = re.search(r'(\d+[\d,\.]*k?m?)\s+bookmark', group_content_string)
            if bookmarks_match:
                bookmarks_count = convert_metric_string_to_number(bookmarks_match.group(1))

            views_match = re.search(r'(\d+[\d,\.]*k?m?)\s+view', group_content_string)
            if views_match:
                views_count = convert_metric_string_to_number(views_match.group(1))

        # Fallback individual button labels
        if replies_count == 0:
            btn_replies = re.search(r'aria-label=(\d+[\d,\.]*k?m?)\s+repl', current_chunk_text, re.IGNORECASE)
            if btn_replies:
                replies_count = convert_metric_string_to_number(btn_replies.group(1))

        if reposts_count == 0:
            btn_reposts = re.search(r'aria-label=(\d+[\d,\.]*k?m?)\s+repost', current_chunk_text, re.IGNORECASE)
            if btn_reposts:
                reposts_count = convert_metric_string_to_number(btn_reposts.group(1))

        if likes_count == 0:
            btn_likes = re.search(r'aria-label=(\d+[\d,\.]*k?m?)\s+like', current_chunk_text, re.IGNORECASE)
            if btn_likes:
                likes_count = convert_metric_string_to_number(btn_likes.group(1))

        if views_count == 0:
            btn_views = re.search(r'aria-label=(\d+[\d,\.]*k?m?)\s+view', current_chunk_text, re.IGNORECASE)
            if btn_views:
                views_count = convert_metric_string_to_number(btn_views.group(1))

        # Step 3: Extract timestamp accurately
        timestamp_text_found = ""

        # Method A: Link aria-label with relative token or date
        time_link_match = re.search(
            r'<a\s+[^>]*aria-label="?([a-zA-Z]{3}\s+\d{1,2}(?:,\s+\d{4})?|\d+[smh])"?\s+role=link',
            content_part_text,
            re.IGNORECASE
        )
        if time_link_match:
            timestamp_text_found = time_link_match.group(1).strip()

        # Split cleaned lines from content_part_text
        raw_lines = content_part_text.split("\n")
        cleaned_lines = []
        for line_index in range(len(raw_lines)):
            cleaned_line = trends.clean_dom_tags_and_markdown(raw_lines[line_index].strip())
            if len(cleaned_line) > 0:
                cleaned_lines.append(cleaned_line)

        # Check whether this chunk is a pinned post
        is_pinned_chunk = False
        lower_chunk_prefix = current_chunk_text[:350].lower()
        if "pinned" in lower_chunk_prefix:
            is_pinned_chunk = True
        for early_line in cleaned_lines[:4]:
            if early_line.lower() in ["pinned", "pinned post", "pinned tweet"]:
                is_pinned_chunk = True
                break

        # Scan for author handle and display name
        user_handle_string = ""
        author_display_name = ""
        handle_line_index = -1

        for line_index in range(len(cleaned_lines)):
            line_candidate = cleaned_lines[line_index]
            if line_candidate.startswith("@") and " " not in line_candidate:
                user_handle_string = line_candidate
                handle_line_index = line_index
                if line_index > 0:
                    potential_author = cleaned_lines[line_index - 1]
                    if (not potential_author.startswith("@") and 
                        len(potential_author) < 50 and 
                        potential_author.lower() not in ["pinned", "pinned post"]):
                        author_display_name = potential_author
                break

        if not user_handle_string:
            user_handle_string = f"@{target_handle}"

        # Method B: Scan lines near author handle for explicit timestamp format
        if not timestamp_text_found:
            for line_index in range(min(12, len(cleaned_lines))):
                line_str = cleaned_lines[line_index]
                lower_line = line_str.lower()
                if len(line_str) > 25:
                    continue

                if re.match(r'^\d+[smh]$', lower_line):
                    timestamp_text_found = line_str
                    break
                elif re.match(r'^(yesterday|now)$', lower_line):
                    timestamp_text_found = line_str
                    break
                elif re.match(r'^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:,\s+\d{4})?$', line_str, re.IGNORECASE):
                    timestamp_text_found = line_str
                    break
                elif "·" in line_str:
                    sub_tokens = line_str.split("·")
                    for sub_token in sub_tokens:
                        cleaned_sub_token = sub_token.strip()
                        if re.match(r'^\d+[smh]$', cleaned_sub_token.lower()):
                            timestamp_text_found = cleaned_sub_token
                            break
                        elif re.match(r'^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:,\s+\d{4})?$', cleaned_sub_token, re.IGNORECASE):
                            timestamp_text_found = cleaned_sub_token
                            break
                    if timestamp_text_found:
                        break

        # Step 4: Extract tweet body lines
        body_text_lines = []
        start_index = handle_line_index + 1 if handle_line_index != -1 else 0

        header_noise_words = [
            "pinned", "pinned post", "more", "grok actions", "show more",
            "show this thread", "·", "translate post", "translated from"
        ]

        for body_index in range(start_index, len(cleaned_lines)):
            current_body_line = cleaned_lines[body_index]
            lower_body_line = current_body_line.lower()

            if current_body_line == timestamp_text_found:
                continue
            if current_body_line in header_noise_words:
                continue
            if lower_body_line in header_noise_words:
                continue

            # Stop if another handle or follow recommendation appears
            if current_body_line.startswith("@") and " " not in current_body_line:
                break
            if lower_body_line.startswith("follow @"):
                break

            # Skip standalone metric numbers e.g. "15 28 41K" or "10 20 7.5K" or "26"
            if re.match(r'^(\d+[\d,\.]*[KMBkmb]?\s*)+$', current_body_line):
                continue

            # Skip trailing preview domain cards e.g. "youtube.com" or "stimson.org"
            if re.match(r'^[a-zA-Z0-9-]+\.(?:com|org|net|edu|gov|pk|in|uk|io)\b', lower_body_line) and len(current_body_line) < 35:
                continue

            body_text_lines.append(current_body_line)

        combined_body_text = " ".join(body_text_lines).strip()
        combined_body_text = combined_body_text.replace("<!-- SVG content collapsed -->", "").strip()

        # Step 5: Clean leaked date prefixes or trailing domain cards
        date_prefix_match = re.match(r'^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:,\s+\d{4})?\s*', combined_body_text, re.IGNORECASE)
        if date_prefix_match:
            if not timestamp_text_found or timestamp_text_found == "Recent":
                timestamp_text_found = date_prefix_match.group(0).strip()
            combined_body_text = combined_body_text[date_prefix_match.end():].strip()

        # Strip trailing metric counter sequences at the end of the text
        combined_body_text = re.sub(r'\s+(\d+[\d,\.]*[KMBkmb]?\s*){1,5}$', '', combined_body_text).strip()

        # Strip trailing date + domain card attached to the end of the text
        combined_body_text = re.sub(
            r'\s+(?:24h\s+)?(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\s+\d{1,2}(?:,\s+\d{4})?(\s+[a-zA-Z0-9-]+\.(?:com|org|net|edu|gov|pk|in|uk|io))?$',
            '',
            combined_body_text,
            flags=re.IGNORECASE
        ).strip()
        combined_body_text = re.sub(
            r'\s+[a-zA-Z0-9-]+\.(?:com|org|net|edu|gov|pk|in|uk|io)$',
            '',
            combined_body_text,
            flags=re.IGNORECASE
        ).strip()

        if len(combined_body_text) < 15:
            continue

        # Final 24h classification check
        is_within_24h = check_if_timestamp_is_within_past_24_hours(timestamp_text_found)

        tweet_record = {
            "handle": target_handle.lstrip("@"),
            "author_display_name": author_display_name if author_display_name else target_handle,
            "tweet_text": combined_body_text,
            "tweet_timestamp_text": timestamp_text_found if timestamp_text_found else "Recent",
            "is_within_24h": is_within_24h,
            "is_pinned": is_pinned_chunk,
            "replies_count": replies_count,
            "reposts_count": reposts_count,
            "likes_count": likes_count,
            "views_count": views_count,
            "bookmarks_count": bookmarks_count,
            "tweet_url": f"https://x.com/{target_handle.lstrip('@')}"
        }

        # Deduplicate within this scraping run
        is_already_added = False
        for existing_tweet in extracted_tweets_list:
            if existing_tweet["tweet_text"] == tweet_record["tweet_text"]:
                is_already_added = True
                break

        if not is_already_added:
            extracted_tweets_list.append(tweet_record)

    return extracted_tweets_list


async def expand_all_show_more_buttons(browser_instance: Browser):
    # Clicks all visible 'Show more' buttons on the page so long-form tweets are fully revealed for extraction
    try:
        current_page = await browser_instance.get_current_page()
        await current_page.evaluate("""
            () => {
                const candidateButtons = Array.from(document.querySelectorAll('button, div[role="button"]'));
                for (const btn of candidateButtons) {
                    const buttonText = (btn.innerText || '').trim();
                    if (buttonText === 'Show more' || buttonText === 'Show this thread') {
                        try {
                            btn.click();
                        } catch(e) {}
                    }
                }
            }
        """)
        await asyncio.sleep(0.4)
    except Exception:
        pass


async def extract_tweets_directly_from_dom(
    browser_instance: Browser,
    clean_handle: str
) -> List[Dict[str, Any]]:
    # Extracts clean, full, untruncated tweets directly from X's DOM elements
    try:
        current_page = await browser_instance.get_current_page()
        raw_json_string = await current_page.evaluate("""
            () => {
                const articles = Array.from(document.querySelectorAll('article[data-testid="tweet"], article'));
                const results = [];
                
                for (const art of articles) {
                    let authorDisplayName = '';
                    let authorHandle = '';
                    const userHeader = art.querySelector('[data-testid="User-Name"]');
                    if (userHeader) {
                        const lines = (userHeader.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean);
                        if (lines.length > 0) authorDisplayName = lines[0];
                        for (const lineStr of lines) {
                            if (lineStr.startsWith('@')) {
                                authorHandle = lineStr.replace('@', '');
                                break;
                            }
                        }
                    }

                    let tweetText = '';
                    const textElement = art.querySelector('[data-testid="tweetText"]');
                    if (textElement) {
                        tweetText = (textElement.innerText || '').trim();
                    } else {
                        // Fallback for modern feeds or desktop feeds without data-testid="tweetText"
                        const allLines = (art.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean);
                        if (!authorDisplayName && allLines.length > 0) {
                            authorDisplayName = allLines[0];
                        }
                        let passedHandle = false;
                        let bodyLines = [];
                        for (const line of allLines) {
                            if (line.startsWith('@')) {
                                passedHandle = true;
                                if (!authorHandle) {
                                    authorHandle = line.replace('@', '');
                                }
                                continue;
                            }
                            if (passedHandle) {
                                if (line === '·' || line === '•' || line === '-' || line === '|') continue;
                                if (/^\\d+[smh]$/.test(line) || /^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\\s+\\d+/i.test(line)) continue;
                                if (line === 'Show more' || line.startsWith('http') || /^\\d+[\\d,\\.]*[KMBkmb]?$/.test(line)) continue;
                                bodyLines.push(line);
                            }
                        }
                        tweetText = bodyLines.join(' ').trim();
                    }
                    if (!tweetText || tweetText.length < 5) continue;
                    
                    let timestampText = '';
                    let datetimeIso = '';
                    const timeElement = art.querySelector('time');
                    if (timeElement) {
                        timestampText = (timeElement.innerText || '').trim();
                        datetimeIso = (timeElement.getAttribute('datetime') || '');
                    } else {
                        // Fallback: extract relative time from article text lines (e.g. '11h', '25m', 'Sep 8')
                        const allLines = (art.innerText || '').split('\\n').map(s => s.trim()).filter(Boolean);
                        for (const line of allLines.slice(0, 10)) {
                            if (/^\\d+[smh]$/.test(line) || /^(Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\\s+\\d+/i.test(line)) {
                                timestampText = line;
                                break;
                            }
                        }
                    }
                    
                    let tweetUrl = '';
                    const link = art.querySelector('a[href*="/status/"]');
                    if (link) {
                        const href = link.getAttribute('href') || '';
                        tweetUrl = href.startsWith('http') ? href : ('https://x.com' + href);
                    }
                    
                    const group = art.querySelector('div[role="group"]');
                    const ariaLabel = group ? (group.getAttribute('aria-label') || '') : '';
                    
                    function parseMetric(pattern, str) {
                        const m = str.match(pattern);
                        if (!m) return 0;
                        let val = m[1].replace(/,/g, '').trim().toLowerCase();
                        if (val.endsWith('k')) return Math.round(parseFloat(val) * 1000);
                        if (val.endsWith('m')) return Math.round(parseFloat(val) * 1000000);
                        if (val.endsWith('b')) return Math.round(parseFloat(val) * 1000000000);
                        return parseInt(val, 10) || 0;
                    }
                    
                    const repliesCount = parseMetric(/(\\d+[\\d,\\.]*[kmb]?)\\s+repl/i, ariaLabel);
                    const repostsCount = parseMetric(/(\\d+[\\d,\\.]*[kmb]?)\\s+repost/i, ariaLabel);
                    const likesCount = parseMetric(/(\\d+[\\d,\\.]*[kmb]?)\\s+like/i, ariaLabel);
                    const bookmarksCount = parseMetric(/(\\d+[\\d,\\.]*[kmb]?)\\s+bookmark/i, ariaLabel);
                    const viewsCount = parseMetric(/(\\d+[\\d,\\.]*[kmb]?)\\s+view/i, ariaLabel);
                    
                    let isPinned = false;
                    const socialContext = art.querySelector('[data-testid="socialContext"]');
                    if (socialContext) {
                        const socialText = (socialContext.innerText || '').toLowerCase();
                        if (socialText.includes('pinned')) {
                            isPinned = true;
                        }
                    }
                    if (!isPinned) {
                        const allSpans = Array.from(art.querySelectorAll('span'));
                        for (const sp of allSpans) {
                            const spanText = (sp.innerText || '').trim().toLowerCase();
                            if (spanText === 'pinned' || spanText === 'pinned post' || spanText === 'pinned tweet') {
                                isPinned = true;
                                break;
                            }
                        }
                    }

                    results.push({
                        handle: authorHandle || "",
                        author_display_name: authorDisplayName || "",
                        tweet_text: tweetText,
                        tweet_timestamp_text: timestampText,
                        tweet_time_iso: datetimeIso,
                        tweet_url: tweetUrl,
                        is_pinned: isPinned,
                        views_count: viewsCount,
                        likes_count: likesCount,
                        reposts_count: repostsCount,
                        replies_count: repliesCount,
                        bookmarks_count: bookmarksCount
                    });
                }
                return JSON.stringify(results);
            }
        """)

        parsed_items = json.loads(raw_json_string) if raw_json_string else []
        clean_results = []
        current_utc_now = dt_class.now(timezone.utc)

        for item in parsed_items:
            tweet_text = item.get("tweet_text", "").strip()
            if not tweet_text:
                continue

            time_text = item.get("tweet_timestamp_text", "")
            time_iso = item.get("tweet_time_iso", "")

            # Check 24h classification accurately
            is_within_24h = False
            if time_iso:
                try:
                    iso_clean = time_iso.replace("Z", "+00:00")
                    tweet_datetime = dt_class.fromisoformat(iso_clean)
                    age_seconds = (current_utc_now - tweet_datetime).total_seconds()
                    if 0 <= age_seconds <= (25 * 3600):
                        is_within_24h = True
                    else:
                        is_within_24h = False
                except Exception:
                    is_within_24h = check_if_timestamp_is_within_past_24_hours(time_text)
            else:
                is_within_24h = check_if_timestamp_is_within_past_24_hours(time_text)

            handle_name = item.get("handle") or clean_handle
            author_name = item.get("author_display_name") or handle_name
            tweet_url = item.get("tweet_url") or f"https://x.com/{clean_handle}"

            clean_results.append({
                "handle": handle_name,
                "author_display_name": author_name,
                "tweet_text": tweet_text,
                "tweet_timestamp_text": time_text if time_text else "Recent",
                "tweet_time_iso": time_iso if time_iso else dt_class.now().isoformat(),
                "is_within_24h": is_within_24h,
                "is_pinned": bool(item.get("is_pinned", False)),
                "views_count": item.get("views_count", 0),
                "likes_count": item.get("likes_count", 0),
                "reposts_count": item.get("reposts_count", 0),
                "replies_count": item.get("replies_count", 0),
                "bookmarks_count": item.get("bookmarks_count", 0),
                "tweet_url": tweet_url
            })

        return clean_results
    except Exception:
        return []


async def scrape_single_handle_with_browser(
    browser_instance: Browser,
    handle_string: str,
    worker_index: int,
    log_callback: Callable[[str, str], Any]
) -> List[Dict[str, Any]]:
    # Navigates to a handle's X profile and extracts the latest tweets
    clean_handle = handle_string.strip().lstrip("@")
    profile_url = f"https://x.com/{clean_handle}"

    await log_callback("BROWSER", f"[Worker {worker_index}] Opening {profile_url}...")

    try:
        await browser_instance.navigate_to(profile_url)
        # Allow time for initial network requests and DOM mounting
        await asyncio.sleep(4)

        # Poll for DOM hydration (wait until content length is substantial)
        page_state_text = ""
        for hydration_attempt in range(5):
            page_state_text = await browser_instance.get_state_as_text()
            if len(page_state_text) > 400 and not page_state_text.strip().startswith("<svg"):
                break
            await asyncio.sleep(2)

        if len(page_state_text) < 300:
            await log_callback("WARN", f"[Worker {worker_index}] Empty page received for @{clean_handle}")
            return []

        # Check if handle doesn't exist or is suspended
        lower_page = page_state_text.lower()
        if "this account doesn't exist" in lower_page or "account suspended" in lower_page:
            await log_callback("WARN", f"[Worker {worker_index}] Account @{clean_handle} does not exist or is suspended.")
            return []

        # Expand any truncated tweets on the page by clicking 'Show more'
        await expand_all_show_more_buttons(browser_instance)

        # Step 1: Extract tweets from the initial viewport without scrolling
        initial_raw_tweets_list: List[Dict[str, Any]] = []
        dom_batch = await extract_tweets_directly_from_dom(browser_instance, clean_handle)
        if len(dom_batch) > 0:
            for tweet_item in dom_batch:
                initial_raw_tweets_list.append(tweet_item)
        else:
            # Fallback to page state text parsing if DOM returned 0 items
            page_state_text = await browser_instance.get_state_as_text()
            first_batch = extract_detailed_tweets_from_page_chunks(page_state_text, clean_handle)
            for tweet_item in first_batch:
                initial_raw_tweets_list.append(tweet_item)

        # Step 2: Filter for valid non-pinned tweets within the past 24 hours
        fresh_24h_tweets_list: List[Dict[str, Any]] = []
        has_seen_older_tweet = False

        for tweet_candidate in initial_raw_tweets_list:
            # We skip pinned tweets because pinned posts can be from months or years ago
            is_pinned = tweet_candidate.get("is_pinned", False)
            if is_pinned:
                continue

            # Check if this tweet was posted within the past 24 hours
            is_within_24h = tweet_candidate.get("is_within_24h", False)
            if is_within_24h:
                # Deduplicate within this handle's collection
                is_already_present = False
                for collected_tweet in fresh_24h_tweets_list:
                    same_url = tweet_candidate.get("tweet_url") and collected_tweet.get("tweet_url") == tweet_candidate.get("tweet_url")
                    same_text = collected_tweet.get("tweet_text") == tweet_candidate.get("tweet_text")
                    if same_url or same_text:
                        is_already_present = True
                        break

                if not is_already_present:
                    fresh_24h_tweets_list.append(tweet_candidate)
                    # We only need the top 2-3 tweets from the past 24 hours
                    if len(fresh_24h_tweets_list) >= 3:
                        break
            else:
                # Since Twitter profile timelines are sorted chronologically (newest at top),
                # once we encounter a non-pinned tweet older than 24 hours, all subsequent tweets
                # further down the timeline will also be older than 24 hours.
                has_seen_older_tweet = True
                break

        # Step 3: Only if we have at least 1 recent tweet but fewer than 3, and have not yet seen an older tweet,
        # perform at most ONE small scroll to capture any 2nd or 3rd tweet in the 24-hour window
        if len(fresh_24h_tweets_list) > 0 and len(fresh_24h_tweets_list) < 3 and not has_seen_older_tweet:
            try:
                # Small single scroll to reveal immediate next tweet
                scroll_action = browser_instance.event_bus.dispatch(
                    ScrollEvent(direction="down", amount=800)
                )
                await scroll_action
                await asyncio.sleep(1.5)

                await expand_all_show_more_buttons(browser_instance)

                second_dom_batch = await extract_tweets_directly_from_dom(browser_instance, clean_handle)
                if len(second_dom_batch) == 0:
                    updated_page_text = await browser_instance.get_state_as_text()
                    second_dom_batch = extract_detailed_tweets_from_page_chunks(updated_page_text, clean_handle)

                for candidate_tweet in second_dom_batch:
                    if candidate_tweet.get("is_pinned", False):
                        continue

                    if candidate_tweet.get("is_within_24h", False):
                        is_already_present = False
                        for collected_tweet in fresh_24h_tweets_list:
                            same_url = candidate_tweet.get("tweet_url") and collected_tweet.get("tweet_url") == candidate_tweet.get("tweet_url")
                            same_text = collected_tweet.get("tweet_text") == candidate_tweet.get("tweet_text")
                            if same_url or same_text:
                                is_already_present = True
                                break

                        if not is_already_present:
                            fresh_24h_tweets_list.append(candidate_tweet)
                            if len(fresh_24h_tweets_list) >= 3:
                                break
                    else:
                        break

            except Exception as scroll_error:
                await log_callback("WARN", f"[Worker {worker_index}] Minor scroll error on @{clean_handle}: {str(scroll_error)}")

        # Step 4: Keep at most the top 2-3 tweets from the past 24 hours
        trimmed_tweets_list = fresh_24h_tweets_list[:3]

        if len(trimmed_tweets_list) > 0:
            await log_callback("SUCCESS", f"[Worker {worker_index}] Scraped {len(trimmed_tweets_list)} fresh (24h) tweet(s) from @{clean_handle}")
        else:
            await log_callback("INFO", f"[Worker {worker_index}] No tweets in past 24h for @{clean_handle}")

        return trimmed_tweets_list

    except Exception as navigation_error:
        await log_callback("ERROR", f"[Worker {worker_index}] Failed to scrape @{clean_handle}: {str(navigation_error)}")
        return []


async def parallel_scraper_worker(
    worker_index: int,
    handle_queue: asyncio.Queue,
    scrape_run_id: int,
    cancellation_event: asyncio.Event,
    shared_progress_dictionary: Dict[str, Any],
    log_callback: Callable[[str, str], Any],
    progress_callback: Callable[[Dict[str, Any]], Any],
    tweet_saved_callback: Callable[[Dict[str, Any]], Any],
    is_headless_mode: bool = True
):
    # Each parallel worker manages its own browser instance with an isolated worker profile
    shared_progress_dictionary["active_workers"][str(worker_index)] = "Launching Chrome..."
    await progress_callback(shared_progress_dictionary)
    await log_callback("INFO", f"[Worker {worker_index}] Initializing Chrome session...")

    browser_instance = None
    try:
        app_settings = get_all_settings()
        from app.backend import cookie_manager
        configured_cookie_path = cookie_manager.resolve_existing_cookie_file_path(
            app_settings.get("x_cookie_file_path", "")
        )

        # Prepare dedicated worker profile so parallel workers never lock against each other
        worker_profile_name = f"worker_profile_{worker_index}"

        # If not using storage_state cookies, sync authenticated session from agent_profile
        if not configured_cookie_path or not os.path.exists(configured_cookie_path):
            trends.sync_agent_profile_to_worker_profile("agent_profile", worker_profile_name)

        # Launch resilient browser session for this worker
        browser_instance = await trends.create_resilient_browser_instance(
            is_headless_mode=is_headless_mode,
            should_use_real_system_profile=False,
            profile_directory_name=worker_profile_name,
            storage_state_file_path=configured_cookie_path,
            log_callback_function=log_callback
        )
        await browser_instance.start()
        if configured_cookie_path and os.path.exists(configured_cookie_path):
            await trends.inject_storage_state_into_browser_instance(
                browser_instance,
                configured_cookie_path,
                log_callback_function=log_callback
            )
        shared_progress_dictionary["active_workers"][str(worker_index)] = "Browser ready"
        await progress_callback(shared_progress_dictionary)
        await log_callback("SUCCESS", f"[Worker {worker_index}] Chrome ready.")

        while not handle_queue.empty():
            if cancellation_event.is_set():
                await log_callback("WARN", f"[Worker {worker_index}] Cancellation received. Exiting worker.")
                break

            try:
                target_handle_name = handle_queue.get_nowait()
            except asyncio.QueueEmpty:
                break

            shared_progress_dictionary["active_workers"][str(worker_index)] = f"@{target_handle_name}"
            await progress_callback(shared_progress_dictionary)

            # Scrape tweets for this handle
            scraped_tweets = await scrape_single_handle_with_browser(
                browser_instance=browser_instance,
                handle_string=target_handle_name,
                worker_index=worker_index,
                log_callback=log_callback
            )

            # Save each scraped tweet into the database
            for tweet_data in scraped_tweets:
                tweet_data["run_id"] = scrape_run_id
                insert_scraped_tweet(tweet_data)
                await tweet_saved_callback(tweet_data)

            update_handle_last_tweet_count(target_handle_name, len(scraped_tweets))

            # Update shared counter
            shared_progress_dictionary["completed_handles"] += 1
            shared_progress_dictionary["total_tweets_collected"] += len(scraped_tweets)
            update_twitter_scrape_run_progress(
                scrape_run_id,
                shared_progress_dictionary["completed_handles"],
                shared_progress_dictionary["total_tweets_collected"]
            )

            shared_progress_dictionary["active_workers"][str(worker_index)] = "Idle"
            await progress_callback(shared_progress_dictionary)
            handle_queue.task_done()

            # Anti-ban protection: add a randomized 10 to 20 seconds delay between handles
            # so X.com does not trigger automated bot detection or account rate limits
            if not handle_queue.empty() and not cancellation_event.is_set():
                cooling_delay_seconds = round(random.uniform(10.0, 20.0), 1)
                shared_progress_dictionary["active_workers"][str(worker_index)] = f"Cooling down ({cooling_delay_seconds}s)"
                await progress_callback(shared_progress_dictionary)
                await log_callback(
                    "INFO",
                    f"[Worker {worker_index}] Spacing out next request by {cooling_delay_seconds}s to avoid bot triggers..."
                )

                # Sleep in 1-second steps to remain responsive to user cancellation
                elapsed_delay_seconds = 0.0
                while elapsed_delay_seconds < cooling_delay_seconds:
                    if cancellation_event.is_set():
                        break
                    await asyncio.sleep(1.0)
                    elapsed_delay_seconds = elapsed_delay_seconds + 1.0

                shared_progress_dictionary["active_workers"][str(worker_index)] = "Idle"
                await progress_callback(shared_progress_dictionary)

    except Exception as worker_exception:
        await log_callback("ERROR", f"[Worker {worker_index}] Fatal error: {str(worker_exception)}")

    finally:
        shared_progress_dictionary["active_workers"][str(worker_index)] = "Offline"
        if browser_instance is not None:
            try:
                await browser_instance.close()
                await log_callback("INFO", f"[Worker {worker_index}] Closed browser session cleanly.")
            except Exception:
                pass


async def run_parallel_twitter_handles_pipeline(
    handles_to_scrape_list: List[str],
    concurrency_level: int = 3,
    cancellation_event: Optional[asyncio.Event] = None,
    log_callback: Optional[Callable[[str, str], Any]] = None,
    progress_callback: Optional[Callable[[Dict[str, Any]], Any]] = None,
    status_callback: Optional[Callable[[str], Any]] = None,
    tweet_saved_callback: Optional[Callable[[Dict[str, Any]], Any]] = None
) -> Dict[str, Any]:
    # Main orchestrator for parallel Twitter scraping
    if cancellation_event is None:
        cancellation_event = asyncio.Event()

    # Fallback dummy callbacks if None provided
    async def dummy_log(level, msg):
        print(f"[{level}] {msg}")

    async def dummy_progress(data):
        pass

    async def dummy_status(status):
        pass

    async def dummy_tweet(tweet):
        pass

    actual_log = log_callback if log_callback is not None else dummy_log
    actual_progress = progress_callback if progress_callback is not None else dummy_progress
    actual_status = status_callback if status_callback is not None else dummy_status
    actual_tweet_saved = tweet_saved_callback if tweet_saved_callback is not None else dummy_tweet

    total_handles_count = len(handles_to_scrape_list)
    await actual_status("running")

    # Read settings from database
    application_settings_dictionary = get_all_settings()
    is_headless_mode_enabled = application_settings_dictionary.get("headless_mode", "true") == "true"
    use_real_chrome_enabled = application_settings_dictionary.get("use_real_chrome", "true") == "true"
    mode_text = "Headless Background" if is_headless_mode_enabled else "Headful Visible"

    await actual_log("STEP", f"Starting parallel Twitter scraping for {total_handles_count} handles using {concurrency_level} parallel {mode_text} browser instances...")

    # Record scrape run in database
    scrape_run_id = create_twitter_scrape_run(total_handles_count, concurrency_level)

    # Populate queue with handles
    handle_queue = asyncio.Queue()
    for handle_name in handles_to_scrape_list:
        await handle_queue.put(handle_name)

    shared_progress = {
        "run_id": scrape_run_id,
        "status": "running",
        "total_handles": total_handles_count,
        "completed_handles": 0,
        "total_tweets_collected": 0,
        "concurrency_level": concurrency_level,
        "active_workers": {}
    }

    for worker_idx in range(1, concurrency_level + 1):
        shared_progress["active_workers"][str(worker_idx)] = "Starting..."

    # Check independently whether X.com is logged in before dispatching parallel scraping workers
    await actual_log("STEP", "Checking X.com authentication status before starting handle scraping...")

    app_settings = get_all_settings()
    from app.backend import cookie_manager
    configured_cookie_path = cookie_manager.resolve_existing_cookie_file_path(
        app_settings.get("x_cookie_file_path", "")
    )
    is_ask_for_login_enabled = (app_settings.get("ask_for_login_enabled", "false").lower() == "true")

    auth_check_browser = await trends.create_resilient_browser_instance(
        is_headless_mode=is_headless_mode_enabled,
        should_use_real_system_profile=use_real_chrome_enabled,
        profile_directory_name="agent_profile",
        storage_state_file_path=configured_cookie_path,
        log_callback_function=actual_log
    )

    is_x_authenticated = False
    try:
        await auth_check_browser.start()

        # Guarantee session cookies are injected into browser context before authentication check
        if configured_cookie_path and os.path.exists(configured_cookie_path):
            await trends.inject_storage_state_into_browser_instance(
                auth_check_browser,
                configured_cookie_path,
                log_callback_function=actual_log
            )

        is_x_authenticated = await trends.ensure_x_logged_in_or_prompt_user(
            browser_instance=auth_check_browser,
            log_callback_function=actual_log,
            cancellation_event=cancellation_event,
            ask_for_login_enabled=is_ask_for_login_enabled,
            storage_state_file_path=configured_cookie_path
        )
    finally:
        try:
            await auth_check_browser.close()
        except Exception:
            pass

    if cancellation_event.is_set():
        shared_progress["status"] = "cancelled"
        complete_twitter_scrape_run(scrape_run_id, status_name="cancelled", error_message="Cancelled by user")
        await actual_status("cancelled")
        await actual_log("WARN", "Parallel scraping cancelled by user during X.com login.")
        return shared_progress

    if not is_x_authenticated:
        await actual_log("WARN", "Proceeding with scraping, but X.com is not logged in. Feeds may be restricted.")

    # Launch N parallel worker tasks, staggering each browser launch by a few seconds to avoid simultaneous spike
    worker_tasks_list = []
    for worker_index in range(1, concurrency_level + 1):
        if cancellation_event.is_set():
            break

        # Stagger browser instance launches by a few seconds so instances do not hit X.com at the exact same second
        if worker_index > 1:
            launch_stagger_delay = round(random.uniform(3.0, 6.0), 1)
            await actual_log("INFO", f"Staggering worker {worker_index} browser launch by {launch_stagger_delay}s...")
            elapsed_stagger = 0.0
            while elapsed_stagger < launch_stagger_delay:
                if cancellation_event.is_set():
                    break
                await asyncio.sleep(1.0)
                elapsed_stagger = elapsed_stagger + 1.0

        if cancellation_event.is_set():
            break

        task = asyncio.create_task(
            parallel_scraper_worker(
                worker_index=worker_index,
                handle_queue=handle_queue,
                scrape_run_id=scrape_run_id,
                cancellation_event=cancellation_event,
                shared_progress_dictionary=shared_progress,
                log_callback=actual_log,
                progress_callback=actual_progress,
                tweet_saved_callback=actual_tweet_saved,
                is_headless_mode=is_headless_mode_enabled
            )
        )
        worker_tasks_list.append(task)

    # Await all workers to finish their assigned queue items
    await asyncio.gather(*worker_tasks_list, return_exceptions=True)

    if cancellation_event.is_set():
        shared_progress["status"] = "cancelled"
        complete_twitter_scrape_run(scrape_run_id, status_name="cancelled", error_message="Cancelled by user")
        await actual_status("cancelled")
        await actual_log("WARN", "Parallel scraping pipeline cancelled by user.")
    else:
        shared_progress["status"] = "completed"
        complete_twitter_scrape_run(scrape_run_id, status_name="completed")
        await actual_status("completed")
        await actual_log("SUCCESS", f"All {total_handles_count} handles processed! Total tweets saved: {shared_progress['total_tweets_collected']}")

    await actual_progress(shared_progress)

    return {
        "run_id": scrape_run_id,
        "status": shared_progress["status"],
        "total_handles": total_handles_count,
        "completed_handles": shared_progress["completed_handles"],
        "total_tweets_collected": shared_progress["total_tweets_collected"]
    }
