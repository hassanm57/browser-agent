import os
import sys
import json
import re
import datetime
import io
import zipfile
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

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
    clean_name = str(raw_account_name).strip()
    if clean_name.lower().endswith(".json"):
        clean_name = clean_name[:-5].strip()
    clean_name = clean_name.lower()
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

        account_user_id = ""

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
                    if cookie_name == "twid":
                        twid_raw = str(cookie_item.get("value", "")).strip()
                        twid_clean = twid_raw.replace("u%3D", "").replace("u=", "").strip()
                        if twid_clean:
                            account_user_id = twid_clean

            # Inspect if detected_account was previously recorded in file
            saved_detected_account = ""
            if isinstance(parsed_json, dict):
                saved_detected_account = str(parsed_json.get("detected_account", "")).strip()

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
            "last_modified": last_modified_iso,
            "user_id": account_user_id,
            "detected_account": saved_detected_account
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


def create_cookies_zip_archive_bytes(account_name: str) -> Optional[Tuple[bytes, List[str]]]:
    # Packages the existing cookie JSON and backup JSON (.bak) for the account into an in-memory zip archive
    safe_account_name = sanitize_account_name_for_filename(account_name)
    cookies_folder_path = get_cookies_directory_path()

    primary_json_filename = safe_account_name + ".json"
    backup_json_filename = safe_account_name + ".json.bak"

    primary_json_file_path = os.path.join(cookies_folder_path, primary_json_filename)
    backup_json_file_path = os.path.join(cookies_folder_path, backup_json_filename)

    files_to_pack_list = []
    if os.path.exists(primary_json_file_path):
        files_to_pack_list.append((primary_json_file_path, primary_json_filename))

    if os.path.exists(backup_json_file_path):
        files_to_pack_list.append((backup_json_file_path, backup_json_filename))

    # If neither file exists on disk, we cannot create a zip archive
    if len(files_to_pack_list) == 0:
        return None

    in_memory_zip_buffer = io.BytesIO()
    with zipfile.ZipFile(in_memory_zip_buffer, mode="w", compression=zipfile.ZIP_DEFLATED) as zip_file_writer:
        for source_file_path, archive_entry_name in files_to_pack_list:
            zip_file_writer.write(source_file_path, arcname=archive_entry_name)

    in_memory_zip_buffer.seek(0)
    zip_bytes_data = in_memory_zip_buffer.getvalue()

    included_file_names = []
    for _, archive_entry_name in files_to_pack_list:
        included_file_names.append(archive_entry_name)

    return (zip_bytes_data, included_file_names)


def _sync_export_worker(
    raw_account_name: str = "account_default",
    source_type: str = "auto"
) -> Dict[str, Any]:
    # Runs the cookie export in a dedicated worker thread with Windows Proactor loop
    import asyncio
    import trends
    from browser_use import Browser

    if sys.platform == "win32":
        worker_event_loop = asyncio.WindowsProactorEventLoopPolicy().new_event_loop()
    else:
        worker_event_loop = asyncio.new_event_loop()

    asyncio.set_event_loop(worker_event_loop)

    safe_account_name = sanitize_account_name_for_filename(raw_account_name)
    cookies_folder = get_cookies_directory_path()
    target_output_file = os.path.join(cookies_folder, f"{safe_account_name}.json")

    async def _async_inner():
        # First attempt: Try system Chrome if requested or in auto mode
        browser_instance = None
        exported_storage = {}
        used_source = "agent_profile"

        if source_type in ("auto", "system_chrome"):
            try:
                browser_instance = Browser.from_system_chrome(headless=True)
                await browser_instance.start()
                exported_storage = await browser_instance.export_storage_state(output_path=target_output_file)
                used_source = "system_chrome"
            except Exception as system_chrome_err:
                error_text = str(system_chrome_err)
                if browser_instance:
                    try:
                        await browser_instance.close()
                    except Exception:
                        pass
                    browser_instance = None

                # Check if system Chrome failed because Chrome is currently open
                if "locked" in error_text.lower() or "close any chrome windows" in error_text.lower():
                    raise RuntimeError(
                        "Google Chrome is currently open on your desktop and has locked your profile files. "
                        "To export your desktop Chrome session, please close all Google Chrome windows completely and try Export again, "
                        "or use 'Log In via Browser' in Settings to log into your account in an isolated browser window."
                    )
                raise RuntimeError(
                    f"Unable to export from system Google Chrome: {error_text}. "
                    "Please close all Chrome windows and retry, or use 'Log In via Browser' to capture your session."
                )

        return exported_storage, used_source

    try:
        exported_storage, used_source = worker_event_loop.run_until_complete(_async_inner())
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
            "used_source": used_source,
            "total_cookies": total_cookies_count,
            "x_cookies_count": x_cookies_count,
            "has_auth_token": has_auth_token,
            "has_ct0": has_ct0
        }
    except Exception as export_error:
        return {
            "success": False,
            "error": str(export_error),
            "account_name": safe_account_name
        }
    finally:
        worker_event_loop.close()


async def export_cookies_from_browser_profile(
    raw_account_name: str = "account_default",
    source_type: str = "auto"
) -> Dict[str, Any]:
    # Executes cookie export in a dedicated worker thread with Proactor loop
    import asyncio
    return await asyncio.to_thread(_sync_export_worker, raw_account_name, source_type)


def get_suggested_next_account_name() -> str:
    # Returns the next suggested account name like account_1, account_2, etc.
    existing_accounts = list_all_cookie_accounts()
    if len(existing_accounts) == 0:
        return "account_1"

    existing_names = set()
    for account_record in existing_accounts:
        existing_names.add(account_record.get("account_name", ""))

    for account_index in range(1, 100):
        candidate_name = f"account_{account_index}"
        if candidate_name not in existing_names:
            return candidate_name

    return "account_new"


def _sync_interactive_login_worker(
    raw_account_name: str,
    timeout_seconds: int = 180,
    cancellation_checker = None
) -> Dict[str, Any]:
    # Opens a visible Chrome window to https://x.com/login on the user's interactive desktop.
    # The user logs in directly, and this worker polls until login is confirmed,
    # then exports all session cookies to cookies/{account_name}.json.
    import asyncio
    import trends
    from browser_use import Browser

    if sys.platform == "win32":
        trends.apply_windows_browser_launcher_patch()
        worker_event_loop = asyncio.WindowsProactorEventLoopPolicy().new_event_loop()
    else:
        worker_event_loop = asyncio.new_event_loop()

    asyncio.set_event_loop(worker_event_loop)

    safe_account_name = sanitize_account_name_for_filename(raw_account_name)
    cookies_folder = get_cookies_directory_path()
    target_output_file = os.path.join(cookies_folder, f"{safe_account_name}.json")

    async def _async_inner():
        login_profile_path = trends.get_persistent_profile_path(f"login_session_{safe_account_name}")
        chrome_exe = trends.find_system_chrome_executable_path()

        browser_arguments = {
            "headless": False,
            "user_data_dir": login_profile_path,
            "ignore_default_args": [
                "--disable-window-activation",
                "--disable-focus-on-load"
            ],
            "args": [
                "--start-maximized",
                "--new-window"
            ]
        }
        if chrome_exe and os.path.exists(chrome_exe):
            browser_arguments["executable_path"] = chrome_exe

        browser_instance = Browser(**browser_arguments)
        is_authenticated = False
        detected_account_info = ""

        try:
            await browser_instance.start()
            if sys.platform == "win32":
                agent_pid = trends.get_browser_process_id(browser_instance)
                trends.bring_chrome_window_to_foreground(target_process_id=agent_pid)

            await browser_instance.navigate_to("https://x.com/login")

            # Poll for successful login
            for second_tick in range(timeout_seconds):
                if cancellation_checker is not None and cancellation_checker():
                    break
                await asyncio.sleep(2)
                is_authenticated = await trends.check_is_x_logged_in(browser_instance)
                if is_authenticated:
                    # Give the DOM 2 extra seconds to populate profile elements
                    await asyncio.sleep(2)
                    try:
                        current_page = await browser_instance.get_current_page()
                        account_dom = await current_page.evaluate("""
                            () => {
                                const profile_link = document.querySelector('[data-testid="AppTabBar_Profile_Link"]');
                                const href = profile_link ? profile_link.getAttribute('href') : '';
                                const switcher = document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]');
                                const text = switcher ? switcher.innerText : '';
                                return { href: href, text: text };
                            }
                        """)
                        if isinstance(account_dom, str):
                            try:
                                account_dom = json.loads(account_dom)
                            except Exception:
                                pass
                        if isinstance(account_dom, dict):
                            raw_href = str(account_dom.get("href", "")).strip().lstrip("/")
                            raw_text = str(account_dom.get("text", "")).strip().replace("\n", " ")
                            if raw_href:
                                detected_account_info = f"@{raw_href}"
                                if raw_text and raw_href.lower() not in raw_text.lower():
                                    detected_account_info = f"{raw_text} (@{raw_href})"
                            elif raw_text:
                                detected_account_info = raw_text
                    except Exception:
                        pass

                    await browser_instance.export_storage_state(output_path=target_output_file)

                    # Also persist detected_account directly inside the JSON file
                    if detected_account_info and os.path.exists(target_output_file):
                        try:
                            with open(target_output_file, "r", encoding="utf-8") as f_save:
                                json_doc = json.load(f_save)
                            json_doc["detected_account"] = detected_account_info
                            with open(target_output_file, "w", encoding="utf-8") as f_save:
                                json.dump(json_doc, f_save, indent=2, ensure_ascii=False)
                        except Exception:
                            pass
                    break
        finally:
            try:
                await browser_instance.close()
            except Exception:
                pass

        return {
            "is_authenticated": is_authenticated,
            "detected_account": detected_account_info
        }

    try:
        login_result = worker_event_loop.run_until_complete(_async_inner())
        if not login_result.get("is_authenticated"):
            return {
                "success": False,
                "error": f"Interactive login timed out after {timeout_seconds} seconds without detecting a completed login."
            }

        all_cookies = []
        if os.path.exists(target_output_file):
            try:
                with open(target_output_file, "r", encoding="utf-8") as f:
                    storage_data = json.load(f)
                all_cookies = storage_data.get("cookies", [])
            except Exception:
                pass

        x_cookies_count = len([
            c for c in all_cookies
            if "x.com" in str(c.get("domain", "")).lower() or "twitter.com" in str(c.get("domain", "")).lower()
        ])

        return {
            "success": True,
            "account_name": safe_account_name,
            "file_name": f"{safe_account_name}.json",
            "file_path": target_output_file,
            "relative_path": os.path.join("cookies", f"{safe_account_name}.json"),
            "detected_account": login_result.get("detected_account", ""),
            "total_cookies": len(all_cookies),
            "x_cookies_count": x_cookies_count,
            "has_auth_token": any(c.get("name") == "auth_token" for c in all_cookies),
            "has_ct0": any(c.get("name") == "ct0" for c in all_cookies)
        }
    except Exception as login_err:
        return {
            "success": False,
            "error": str(login_err)
        }
    finally:
        worker_event_loop.close()


async def capture_interactive_login_session(
    raw_account_name: str,
    timeout_seconds: int = 180,
    cancellation_event = None
) -> Dict[str, Any]:
    # Launches interactive login browser in a dedicated thread
    import asyncio

    def check_if_cancelled() -> bool:
        if cancellation_event is not None and cancellation_event.is_set():
            return True
        return False

    return await asyncio.to_thread(_sync_interactive_login_worker, raw_account_name, timeout_seconds, check_if_cancelled)


def _sync_verify_worker(target_cookie_path: str) -> Dict[str, Any]:
    import asyncio
    import trends
    from browser_use import Browser

    # Ensure dedicated proactor loop on Windows for clean subprocess execution
    if sys.platform == "win32":
        trends.apply_windows_browser_launcher_patch()
        worker_event_loop = asyncio.WindowsProactorEventLoopPolicy().new_event_loop()
    else:
        worker_event_loop = asyncio.new_event_loop()

    asyncio.set_event_loop(worker_event_loop)

    async def _async_inner():
        clean_browser_arguments = {
            "headless": True,
            "storage_state": target_cookie_path,
            "user_data_dir": None,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars"
            ],
            "user_agent": (
                "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                "AppleWebKit/537.36 (KHTML, like Gecko) "
                "Chrome/131.0.0.0 Safari/537.36"
            )
        }
        browser_instance = Browser(**clean_browser_arguments)
        is_authenticated = False
        detected_account_info = ""
        detected_handle = ""
        detected_display_name = ""

        try:
            await browser_instance.start()

            # Inject storage state cookies directly into browser context
            if target_cookie_path and os.path.exists(target_cookie_path):
                await trends.inject_storage_state_into_browser_instance(browser_instance, target_cookie_path)

            page = await browser_instance.get_current_page()
            await page.goto("https://x.com/home")

            # Check if landed on onboarding and attempt dismissal
            try:
                initial_verify_url = await page.evaluate("() => window.location.href")
                if "onboarding" in str(initial_verify_url).lower():
                    await trends.dismiss_x_onboarding_dialogs(browser_instance)
            except Exception:
                pass

            # Dynamically poll up to 14 seconds for the authenticated page DOM to render
            for second_tick in range(14):
                await asyncio.sleep(1)
                is_authenticated = await trends.check_is_x_logged_in(browser_instance)
                if not is_authenticated:
                    try:
                        tick_url = await page.evaluate("() => window.location.href")
                        if "onboarding" in str(tick_url).lower():
                            await trends.dismiss_x_onboarding_dialogs(browser_instance)
                    except Exception:
                        pass
                if is_authenticated:
                    # Give the DOM a brief moment to populate profile elements and retry up to 3 times
                    for profile_attempt in range(3):
                        try:
                            account_dom = await page.evaluate("""
                                () => {
                                    const profile_link = document.querySelector('[data-testid="AppTabBar_Profile_Link"]');
                                    const href = profile_link ? profile_link.getAttribute('href') : '';
                                    const switcher = document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]');
                                    const text = switcher ? switcher.innerText : '';
                                    return { href: href, text: text };
                                }
                            """)
                            if isinstance(account_dom, str):
                                try:
                                    account_dom = json.loads(account_dom)
                                except Exception:
                                    pass
                            if isinstance(account_dom, dict):
                                raw_href = str(account_dom.get("href", "")).strip().lstrip("/")
                                raw_text = str(account_dom.get("text", "")).strip().replace("\n", " ")
                                if raw_href:
                                    detected_handle = f"@{raw_href}"
                                if raw_text:
                                    detected_display_name = raw_text
                                if detected_handle:
                                    detected_account_info = detected_handle
                                    if detected_display_name and raw_href.lower() not in detected_display_name.lower():
                                        detected_account_info = f"{detected_display_name} ({detected_handle})"
                                    break
                                elif detected_display_name:
                                    detected_account_info = detected_display_name
                                    break
                        except Exception:
                            pass
                        await asyncio.sleep(1)
                    break

            # If authenticated but handle wasn't in DOM, extract twid from cookie file as fallback
            if is_authenticated and not detected_account_info and os.path.exists(target_cookie_path):
                try:
                    with open(target_cookie_path, "r", encoding="utf-8") as f:
                        cookie_file_data = json.load(f)
                    detected_account_info = cookie_file_data.get("detected_account", "")
                    if not detected_account_info:
                        cookie_items_list = cookie_file_data.get("cookies", []) if isinstance(cookie_file_data, dict) else cookie_file_data
                        for c_item in cookie_items_list:
                            if isinstance(c_item, dict) and c_item.get("name") == "twid":
                                twid_raw = str(c_item.get("value", ""))
                                twid_clean = twid_raw.replace("u%3D", "").replace("u=", "").strip()
                                if twid_clean:
                                    detected_account_info = f"User ID: {twid_clean}"
                                    break
                except Exception:
                    pass

            # Store detected account in cookie file so subsequent account listings know the exact handle
            if is_authenticated and detected_account_info and os.path.exists(target_cookie_path):
                try:
                    with open(target_cookie_path, "r", encoding="utf-8") as f_read:
                        saved_cookie_doc = json.load(f_read)
                    if saved_cookie_doc.get("detected_account") != detected_account_info:
                        saved_cookie_doc["detected_account"] = detected_account_info
                        with open(target_cookie_path, "w", encoding="utf-8") as f_write:
                            json.dump(saved_cookie_doc, f_write, indent=2, ensure_ascii=False)
                except Exception:
                    pass
        finally:
            try:
                await browser_instance.close()
            except Exception:
                pass

        return {
            "is_authenticated": is_authenticated,
            "detected_account": detected_account_info,
            "detected_handle": detected_handle,
            "detected_display_name": detected_display_name
        }

    try:
        verification_result = worker_event_loop.run_until_complete(_async_inner())
        return {
            "success": True,
            "is_authenticated": verification_result.get("is_authenticated", False),
            "detected_account": verification_result.get("detected_account", ""),
            "detected_handle": verification_result.get("detected_handle", ""),
            "detected_display_name": verification_result.get("detected_display_name", ""),
            "file_path": target_cookie_path
        }
    except Exception as verification_error:
        return {
            "success": False,
            "is_authenticated": False,
            "detected_account": "",
            "detected_handle": "",
            "detected_display_name": "",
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
            "detected_account": "",
            "error": f"Cookie file not found at: {cookie_file_path}"
        }

    # Execute in a dedicated thread with its own ProactorEventLoop so Uvicorn's event loop is not blocked
    return await asyncio.to_thread(_sync_verify_worker, cookie_file_path)

