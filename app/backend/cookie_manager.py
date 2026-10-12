import os
import sys
import json
import re
import datetime
from pathlib import Path
from typing import Dict, List, Any, Optional

# Locate the root project directory where the cookies folder lives
BACKEND_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.dirname(BACKEND_DIRECTORY))
COOKIES_DIRECTORY_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "cookies")


def get_cookies_directory_path() -> str:
    # Ensures the cookies directory exists on disk and returns its absolute path
    if not os.path.exists(COOKIES_DIRECTORY_PATH):
        os.makedirs(COOKIES_DIRECTORY_PATH, exist_ok=True)
    return COOKIES_DIRECTORY_PATH


def sanitize_account_name_for_filename(raw_account_name: str) -> str:
    # Cleans the user-provided account name into a safe, valid file name
    clean_name = str(raw_account_name).strip().lower()
    clean_name = re.sub(r"[^a-z0-9_-]", "_", clean_name)
    clean_name = re.sub(r"_+", "_", clean_name).strip("_")
    if len(clean_name) == 0:
        clean_name = "account_default"
    return clean_name


def list_all_cookie_accounts(active_cookie_file_path: str = "") -> List[Dict[str, Any]]:
    # Scans the cookies/ directory for all JSON cookie files and summarizes their status
    cookies_folder = get_cookies_directory_path()
    all_account_records = []

    if not os.path.exists(cookies_folder):
        return all_account_records

    normalized_active_path = ""
    if active_cookie_file_path:
        normalized_active_path = os.path.normpath(os.path.abspath(active_cookie_file_path))

    for entry_name in sorted(os.listdir(cookies_folder)):
        # Skip non-JSON files and the template example file
        if not entry_name.endswith(".json") or entry_name == "example_storage_state.json":
            continue

        full_file_path = os.path.join(cookies_folder, entry_name)
        normalized_file_path = os.path.normpath(os.path.abspath(full_file_path))
        is_this_file_active = (normalized_file_path == normalized_active_path)

        account_name = entry_name[:-5]
        file_size_bytes = 0
        last_modified_iso = ""

        try:
            stat_result = os.stat(full_file_path)
            file_size_bytes = stat_result.st_size
            last_modified_dt = datetime.datetime.fromtimestamp(stat_result.st_mtime)
            last_modified_iso = last_modified_dt.isoformat()
        except Exception:
            pass

        # Inspect cookies inside the JSON file
        total_cookies_count = 0
        x_cookies_count = 0
        has_auth_token_cookie = False
        has_ct0_cookie = False

        try:
            with open(full_file_path, "r", encoding="utf-8") as file_pointer:
                parsed_json = json.load(file_pointer)

            cookies_list = []
            if isinstance(parsed_json, dict) and "cookies" in parsed_json:
                cookies_list = parsed_json.get("cookies", [])
            elif isinstance(parsed_json, list):
                cookies_list = parsed_json

            total_cookies_count = len(cookies_list)

            for cookie_item in cookies_list:
                if not isinstance(cookie_item, dict):
                    continue
                cookie_name = str(cookie_item.get("name", "")).strip()
                cookie_domain = str(cookie_item.get("domain", "")).strip().lower()

                is_x_domain = ("x.com" in cookie_domain or "twitter.com" in cookie_domain)
                if is_x_domain:
                    x_cookies_count = x_cookies_count + 1
                    if cookie_name == "auth_token":
                        has_auth_token_cookie = True
                    if cookie_name == "ct0":
                        has_ct0_cookie = True

        except Exception as read_error:
            print(f"Notice: unable to parse cookie file {entry_name}: {read_error}")

        all_account_records.append({
            "account_name": account_name,
            "file_name": entry_name,
            "file_path": full_file_path,
            "relative_path": os.path.join("cookies", entry_name),
            "is_active": is_this_file_active,
            "total_cookies": total_cookies_count,
            "x_cookies_count": x_cookies_count,
            "has_auth_token": has_auth_token_cookie,
            "has_ct0": has_ct0_cookie,
            "file_size_bytes": file_size_bytes,
            "last_modified": last_modified_iso
        })

    return all_account_records


def import_cookie_json_payload(raw_account_name: str, payload_data: Any) -> Dict[str, Any]:
    # Accepts either raw JSON string or parsed dictionary/list and saves it as a standardized storage_state
    safe_account_name = sanitize_account_name_for_filename(raw_account_name)
    cookies_folder = get_cookies_directory_path()
    target_file_path = os.path.join(cookies_folder, f"{safe_account_name}.json")

    parsed_content = None
    if isinstance(payload_data, str):
        parsed_content = json.loads(payload_data.strip())
    else:
        parsed_content = payload_data

    # Standardize to Playwright storage_state format: {"cookies": [...], "origins": []}
    standardized_storage_state = {
        "cookies": [],
        "origins": []
    }

    if isinstance(parsed_content, dict):
        if "cookies" in parsed_content and isinstance(parsed_content["cookies"], list):
            standardized_storage_state["cookies"] = parsed_content["cookies"]
        if "origins" in parsed_content and isinstance(parsed_content["origins"], list):
            standardized_storage_state["origins"] = parsed_content["origins"]
    elif isinstance(parsed_content, list):
        # User pasted a flat array of cookies exported from a browser extension
        standardized_storage_state["cookies"] = parsed_content

    # Save to file
    with open(target_file_path, "w", encoding="utf-8") as file_pointer:
        json.dump(standardized_storage_state, file_pointer, indent=2, ensure_ascii=False)

    # Count X cookies and check auth token
    total_cookies_count = len(standardized_storage_state["cookies"])
    x_cookies_count = 0
    has_auth_token = False
    has_ct0 = False

    for cookie_item in standardized_storage_state["cookies"]:
        if isinstance(cookie_item, dict):
            c_name = str(cookie_item.get("name", ""))
            c_domain = str(cookie_item.get("domain", "")).lower()
            if "x.com" in c_domain or "twitter.com" in c_domain:
                x_cookies_count = x_cookies_count + 1
                if c_name == "auth_token":
                    has_auth_token = True
                if c_name == "ct0":
                    has_ct0 = True

    return {
        "success": True,
        "account_name": safe_account_name,
        "file_name": f"{safe_account_name}.json",
        "file_path": target_file_path,
        "relative_path": os.path.join("cookies", f"{safe_account_name}.json"),
        "total_cookies": total_cookies_count,
        "x_cookies_count": x_cookies_count,
        "has_auth_token": has_auth_token,
        "has_ct0": has_ct0
    }


def delete_cookie_account(account_name: str) -> bool:
    # Safely deletes the specified cookie file from the cookies directory
    safe_account_name = sanitize_account_name_for_filename(account_name)
    cookies_folder = get_cookies_directory_path()
    target_file_path = os.path.join(cookies_folder, f"{safe_account_name}.json")

    if os.path.exists(target_file_path):
        try:
            os.remove(target_file_path)
            return True
        except Exception:
            return False
    return False


async def export_cookies_from_browser_profile(
    raw_account_name: str = "account_default",
    source_profile_name: str = "agent_profile"
) -> Dict[str, Any]:
    # Launches a background browser attached to the persistent profile,
    # extracts all decrypted session cookies via CDP, and writes them to cookies/{account_name}.json.
    import trends
    from browser_use import Browser

    safe_account_name = sanitize_account_name_for_filename(raw_account_name)
    cookies_folder = get_cookies_directory_path()
    target_output_file = os.path.join(cookies_folder, f"{safe_account_name}.json")

    profile_path = trends.get_persistent_profile_path(source_profile_name)
    chrome_executable = trends.find_system_chrome_executable_path()

    browser_arguments = {
        "user_data_dir": profile_path,
        "headless": True
    }
    if chrome_executable and os.path.exists(chrome_executable):
        browser_arguments["executable_path"] = chrome_executable

    browser_instance = Browser(**browser_arguments)

    try:
        await browser_instance.start()
        exported_storage = await browser_instance.export_storage_state(output_path=target_output_file)
    finally:
        try:
            await browser_instance.close()
        except Exception:
            pass

    all_cookies = exported_storage.get("cookies", [])
    total_cookies_count = len(all_cookies)
    x_cookies_count = 0
    has_auth_token = False
    has_ct0 = False

    for cookie_item in all_cookies:
        if isinstance(cookie_item, dict):
            c_name = str(cookie_item.get("name", ""))
            c_domain = str(cookie_item.get("domain", "")).lower()
            if "x.com" in c_domain or "twitter.com" in c_domain:
                x_cookies_count = x_cookies_count + 1
                if c_name == "auth_token":
                    has_auth_token = True
                if c_name == "ct0":
                    has_ct0 = True

    return {
        "success": True,
        "account_name": safe_account_name,
        "file_name": f"{safe_account_name}.json",
        "file_path": target_output_file,
        "relative_path": os.path.join("cookies", f"{safe_account_name}.json"),
        "total_cookies": total_cookies_count,
        "x_cookies_count": x_cookies_count,
        "has_auth_token": has_auth_token,
        "has_ct0": has_ct0
    }


def _sync_verify_worker(target_cookie_path: str) -> Dict[str, Any]:
    import asyncio
    import trends
    from browser_use import Browser

    # Ensure dedicated proactor loop on Windows for clean subprocess execution
    if sys.platform == "win32":
        worker_event_loop = asyncio.WindowsProactorEventLoopPolicy().new_event_loop()
    else:
        worker_event_loop = asyncio.new_event_loop()

    asyncio.set_event_loop(worker_event_loop)

    async def _async_inner():
        clean_browser_arguments = {
            "headless": True,
            "storage_state": target_cookie_path
        }
        browser_instance = Browser(**clean_browser_arguments)
        is_authenticated = False
        try:
            await browser_instance.start()
            page = await browser_instance.get_current_page()
            await page.goto("https://x.com/home")
            await asyncio.sleep(4)
            is_authenticated = await trends.check_is_x_logged_in(browser_instance)
        finally:
            try:
                await browser_instance.close()
            except Exception:
                pass
        return is_authenticated

    try:
        auth_status = worker_event_loop.run_until_complete(_async_inner())
        return {
            "success": True,
            "is_authenticated": auth_status,
            "file_path": target_cookie_path
        }
    except Exception as verification_error:
        return {
            "success": False,
            "is_authenticated": False,
            "error": str(verification_error),
            "file_path": target_cookie_path
        }
    finally:
        worker_event_loop.close()


async def verify_cookie_session_authenticity(cookie_file_path: str) -> Dict[str, Any]:
    # Launches a clean, isolated headless browser with the given storage_state file
    # and checks if X.com recognizes the user as logged in.
    import asyncio

    if not os.path.exists(cookie_file_path):
        return {
            "success": False,
            "is_authenticated": False,
            "error": f"Cookie file not found at: {cookie_file_path}"
        }

    # Execute in a dedicated thread with its own ProactorEventLoop so Uvicorn's event loop is not blocked
    return await asyncio.to_thread(_sync_verify_worker, cookie_file_path)
