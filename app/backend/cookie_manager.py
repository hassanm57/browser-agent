import os
import sys
import json
import re
import time
import datetime
import glob
import io
import shutil
import sqlite3
import tempfile
import zipfile
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple

# Locate the root project directory where the cookies folder lives
BACKEND_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.dirname(BACKEND_DIRECTORY))
COOKIES_DIRECTORY_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "cookies")

# Use the exact same realistic Chrome User-Agent across login, verification, and scraping
# so X.com never invalidates or challenges sessions due to a sudden browser fingerprint change.
CONSISTENT_X_BROWSER_USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) "
    "Chrome/134.0.0.0 Safari/537.36"
)

# Core X.com session authentication cookies that must stay persistent across browser restarts (minimum 180 days)
ESSENTIAL_PERSISTENT_X_COOKIE_NAMES = [
    "auth_token",
    "ct0",
    "twid",
    "kdt"
]
LONG_LIVED_COOKIE_MINIMUM_SECONDS = 90 * 24 * 60 * 60
LONG_LIVED_COOKIE_TARGET_SECONDS = 180 * 24 * 60 * 60


def get_cookies_directory_path() -> str:
    # Ensures the cookies directory exists on disk and returns its absolute path
    if not os.path.exists(COOKIES_DIRECTORY_PATH):
        os.makedirs(COOKIES_DIRECTORY_PATH, exist_ok=True)
    return COOKIES_DIRECTORY_PATH


def build_portable_relative_cookie_path(file_name: str) -> str:
    # Always store POSIX forward slashes so databases and .env files copied from Windows work on Linux servers
    clean_file_name = os.path.basename(str(file_name).replace("\\", "/").strip())
    return "cookies/" + clean_file_name


def find_firefox_cookie_databases() -> List[str]:
    # Locates all Firefox cookies.sqlite files across Linux desktop, Linux Docker host mounts
    # (standard .mozilla, Ubuntu Snap, Flatpak), Windows, and macOS, ordered newest-modified first.
    search_patterns_list: List[str] = []

    home_dir = os.path.expanduser("~")
    if home_dir:
        search_patterns_list.append(os.path.join(home_dir, ".mozilla", "firefox", "*", "cookies.sqlite"))
        search_patterns_list.append(os.path.join(home_dir, "snap", "firefox", "common", ".mozilla", "firefox", "*", "cookies.sqlite"))
        search_patterns_list.append(os.path.join(home_dir, ".var", "app", "org.mozilla.firefox", ".mozilla", "firefox", "*", "cookies.sqlite"))
        search_patterns_list.append(os.path.join(home_dir, "Library", "Application Support", "Firefox", "Profiles", "*", "cookies.sqlite"))

    # Linux Docker read-only host mounts (/home -> /host_home, /root -> /host_root)
    for host_mount_root in ["/host_home", "/home"]:
        if os.path.isdir(host_mount_root):
            search_patterns_list.append(os.path.join(host_mount_root, "*", ".mozilla", "firefox", "*", "cookies.sqlite"))
            search_patterns_list.append(os.path.join(host_mount_root, "*", "snap", "firefox", "common", ".mozilla", "firefox", "*", "cookies.sqlite"))
            search_patterns_list.append(os.path.join(host_mount_root, "*", ".var", "app", "org.mozilla.firefox", ".mozilla", "firefox", "*", "cookies.sqlite"))

    if os.path.isdir("/host_root"):
        search_patterns_list.append(os.path.join("/host_root", ".mozilla", "firefox", "*", "cookies.sqlite"))
        search_patterns_list.append(os.path.join("/host_root", "snap", "firefox", "common", ".mozilla", "firefox", "*", "cookies.sqlite"))

    # Windows Firefox profiles
    appdata_dir = os.environ.get("APPDATA", "")
    if appdata_dir:
        search_patterns_list.append(os.path.join(appdata_dir, "Mozilla", "Firefox", "Profiles", "*", "cookies.sqlite"))

    discovered_paths_with_mtime: List[Tuple[float, str]] = []
    seen_real_paths = set()

    for glob_pattern in search_patterns_list:
        try:
            matched_files = glob.glob(glob_pattern)
        except Exception:
            matched_files = []
        for candidate_db_path in matched_files:
            if not os.path.isfile(candidate_db_path):
                continue
            real_db_path = os.path.realpath(candidate_db_path)
            if real_db_path in seen_real_paths:
                continue
            seen_real_paths.add(real_db_path)

            # Check both cookies.sqlite and cookies.sqlite-wal mtime so the actively open Firefox profile wins
            latest_mtime = 0.0
            for suffix_name in ["", "-wal", "-shm"]:
                companion_path = candidate_db_path + suffix_name
                if os.path.isfile(companion_path):
                    try:
                        file_mtime = os.path.getmtime(companion_path)
                        if file_mtime > latest_mtime:
                            latest_mtime = file_mtime
                    except Exception:
                        pass
            discovered_paths_with_mtime.append((latest_mtime, candidate_db_path))

    # Procedural descending sort by most recently modified Firefox profile
    for outer_idx in range(len(discovered_paths_with_mtime)):
        for inner_idx in range(outer_idx + 1, len(discovered_paths_with_mtime)):
            if discovered_paths_with_mtime[inner_idx][0] > discovered_paths_with_mtime[outer_idx][0]:
                swap_item = discovered_paths_with_mtime[outer_idx]
                discovered_paths_with_mtime[outer_idx] = discovered_paths_with_mtime[inner_idx]
                discovered_paths_with_mtime[inner_idx] = swap_item

    ordered_db_paths: List[str] = []
    for _, db_path in discovered_paths_with_mtime:
        ordered_db_paths.append(db_path)
    return ordered_db_paths


def read_x_cookies_from_firefox_sqlite(sqlite_db_path: str) -> List[Dict[str, Any]]:
    # Reads live X.com / Twitter.com cookies from a Firefox cookies.sqlite database safely even while
    # Firefox is running by copying the DB + WAL/SHM journal files into an isolated temporary folder.
    if not sqlite_db_path or not os.path.isfile(sqlite_db_path):
        return []

    extracted_cookies: List[Dict[str, Any]] = []
    temp_dir_path = tempfile.mkdtemp(prefix="firefox_cookies_read_")
    try:
        temp_db_file = os.path.join(temp_dir_path, "cookies.sqlite")
        shutil.copy2(sqlite_db_path, temp_db_file)

        # Copy WAL/SHM companion files so newly written login cookies not yet checkpointed are included
        for journal_suffix in ["-wal", "-shm"]:
            source_journal = sqlite_db_path + journal_suffix
            if os.path.isfile(source_journal):
                try:
                    shutil.copy2(source_journal, temp_db_file + journal_suffix)
                except Exception:
                    pass

        connection = sqlite3.connect(temp_db_file, timeout=5.0)
        try:
            cursor = connection.cursor()
            table_columns_rows = cursor.execute("PRAGMA table_info(moz_cookies)").fetchall()
            available_columns = set()
            for col_info in table_columns_rows:
                if len(col_info) > 1:
                    available_columns.add(str(col_info[1]))

            if "name" not in available_columns or "value" not in available_columns or "host" not in available_columns:
                return []

            has_same_site_col = "sameSite" in available_columns
            has_expiry_col = "expiry" in available_columns
            has_is_secure_col = "isSecure" in available_columns
            has_is_http_only_col = "isHttpOnly" in available_columns
            has_path_col = "path" in available_columns

            select_fields = [
                "name",
                "value",
                "host",
                "path" if has_path_col else "'/'",
                "expiry" if has_expiry_col else "0",
                "isSecure" if has_is_secure_col else "1",
                "isHttpOnly" if has_is_http_only_col else "0",
                "sameSite" if has_same_site_col else "0"
            ]
            query_sql = (
                "SELECT " + ", ".join(select_fields) + " FROM moz_cookies "
                "WHERE lower(host) LIKE '%x.com%' OR lower(host) LIKE '%twitter.com%'"
            )
            rows = cursor.execute(query_sql).fetchall()

            now_epoch = time.time()
            firefox_same_site_map = {
                0: "None",
                1: "Lax",
                2: "Strict"
            }

            for row_tuple in rows:
                c_name = str(row_tuple[0] or "").strip()
                c_value = str(row_tuple[1] or "")
                c_host = str(row_tuple[2] or "").strip()
                c_path = str(row_tuple[3] or "/").strip() or "/"
                c_expiry_raw = row_tuple[4]
                c_is_secure = bool(row_tuple[5])
                c_is_http_only = bool(row_tuple[6])
                c_same_site_int = row_tuple[7]

                if len(c_name) == 0 or len(c_host) == 0:
                    continue

                # Skip clearly expired cookies (except core auth tokens which we still inspect if valid)
                c_expiry_float: Optional[float] = None
                try:
                    if c_expiry_raw is not None:
                        exp_num = float(c_expiry_raw)
                        # Some Firefox builds store expiry in milliseconds; normalize to seconds
                        if exp_num > 100000000000:
                            exp_num = exp_num / 1000.0
                        if exp_num > 0:
                            if exp_num < now_epoch - 60:
                                continue
                            c_expiry_float = exp_num
                except Exception:
                    c_expiry_float = None

                mapped_same_site = firefox_same_site_map.get(int(c_same_site_int) if c_same_site_int is not None else 0, "None")

                cookie_record: Dict[str, Any] = {
                    "name": c_name,
                    "value": c_value,
                    "domain": c_host,
                    "path": c_path,
                    "secure": c_is_secure,
                    "httpOnly": c_is_http_only,
                    "sameSite": mapped_same_site
                }
                if c_expiry_float is not None:
                    cookie_record["expires"] = c_expiry_float
                extracted_cookies.append(cookie_record)
        finally:
            connection.close()
    except Exception:
        return []
    finally:
        try:
            shutil.rmtree(temp_dir_path, ignore_errors=True)
        except Exception:
            pass

    return extracted_cookies


def _inspect_x_cookie_tokens_in_list(cookies_list: List[Dict[str, Any]]) -> Tuple[str, str, str]:
    # Returns (auth_token_value, ct0_value, twid_user_id) for x.com/twitter.com cookies
    auth_token_val = ""
    ct0_val = ""
    twid_user_id = ""
    for item in cookies_list:
        if not isinstance(item, dict):
            continue
        dom = str(item.get("domain", "")).lower()
        name = str(item.get("name", ""))
        val = str(item.get("value", "")).strip()
        if ("x.com" in dom or "twitter.com" in dom) and len(val) > 0:
            if name == "auth_token" and (not auth_token_val or "x.com" in dom):
                auth_token_val = val
            elif name == "ct0" and (not ct0_val or "x.com" in dom):
                ct0_val = val
            elif name == "twid":
                cleaned_twid = val.replace("u%3D", "").replace("u=", "").strip()
                if cleaned_twid:
                    twid_user_id = cleaned_twid
    return (auth_token_val, ct0_val, twid_user_id)


def extract_x_cookies_from_open_firefox(raw_account_name: str = "account_default") -> Dict[str, Any]:
    # Automatically reads active X.com login cookies directly from the user's open Firefox browser
    # without needing to close Firefox or copy cookies manually.
    firefox_db_paths = find_firefox_cookie_databases()
    if len(firefox_db_paths) == 0:
        return {
            "success": False,
            "firefox_found": False,
            "error": (
                "No Firefox profile cookies.sqlite was found. If running inside Docker on Linux, "
                "ensure /home:/host_home:ro is mounted in docker-compose.yml."
            )
        }

    for db_path in firefox_db_paths:
        x_cookies = read_x_cookies_from_firefox_sqlite(db_path)
        auth_token_val, ct0_val, twid_user_id = _inspect_x_cookie_tokens_in_list(x_cookies)
        if len(auth_token_val) > 0 and len(ct0_val) > 0:
            detected_label = f"User ID: {twid_user_id}" if twid_user_id else ""
            save_result = save_normalized_cookies_atomically(
                raw_account_name=raw_account_name,
                cookies_list=x_cookies,
                detected_account=detected_label
            )
            save_result["firefox_found"] = True
            save_result["source"] = "firefox"
            return save_result

    return {
        "success": False,
        "firefox_found": True,
        "error": (
            "Firefox profile was detected, but no active X.com login session (auth_token + ct0) was found yet. "
            "Sign in to https://x.com in Firefox and try again."
        )
    }


def _sync_watch_firefox_login_worker(
    raw_account_name: str,
    timeout_seconds: int = 180,
    cancellation_checker = None
) -> Dict[str, Any]:
    # Watches the user's open Firefox profile(s) for a logged-in X.com session.
    # If X.com is already logged in in another Firefox tab, captures and saves its cookies immediately.
    # Otherwise polls every 2 seconds while the user signs in on the newly opened x.com Firefox tab.
    firefox_db_paths = find_firefox_cookie_databases()
    if len(firefox_db_paths) == 0:
        return {
            "success": False,
            "firefox_found": False,
            "error": "No Firefox cookies.sqlite database found on this machine."
        }

    # Immediate check: capture existing logged-in X.com session from Firefox right away
    immediate_result = extract_x_cookies_from_open_firefox(raw_account_name=raw_account_name)
    if immediate_result.get("success"):
        immediate_result["captured_existing"] = True
        return immediate_result

    # Poll every 2 seconds until user completes X.com sign-in in the opened Firefox tab
    max_polls = max(1, int(timeout_seconds // 2))
    for _ in range(max_polls):
        if cancellation_checker is not None and cancellation_checker():
            return {
                "success": False,
                "firefox_found": True,
                "error": "Cancelled while waiting for X.com sign-in in Firefox."
            }
        time.sleep(2)
        poll_result = extract_x_cookies_from_open_firefox(raw_account_name=raw_account_name)
        if poll_result.get("success"):
            poll_result["captured_existing"] = False
            return poll_result

    return {
        "success": False,
        "firefox_found": True,
        "error": (
            f"Timed out after {timeout_seconds}s waiting for X.com login cookies to appear in Firefox. "
            "Finish signing in on the x.com tab and click 'Sync from Firefox'."
        )
    }


async def watch_firefox_for_x_login_session(
    raw_account_name: str,
    timeout_seconds: int = 180,
    cancellation_event = None
) -> Dict[str, Any]:
    import asyncio

    def check_cancelled() -> bool:
        return bool(cancellation_event is not None and cancellation_event.is_set())

    return await asyncio.to_thread(
        _sync_watch_firefox_login_worker,
        raw_account_name,
        timeout_seconds,
        check_cancelled
    )


def _auto_configure_linux_x11_environment() -> None:
    # Auto-detects active Linux X11 display socket (/tmp/.X11-unix/X*) and host .Xauthority
    # when running inside Docker so visible browser windows can appear on the host desktop.
    if not sys.platform.startswith("linux"):
        return

    x11_sockets = sorted(glob.glob("/tmp/.X11-unix/X*"))
    if len(x11_sockets) > 0:
        current_display = os.environ.get("DISPLAY", "").strip()
        expected_socket = ""
        if current_display.startswith(":"):
            display_num = current_display[1:].split(".")[0]
            expected_socket = f"/tmp/.X11-unix/X{display_num}"
        if not expected_socket or not os.path.exists(expected_socket):
            first_socket_name = os.path.basename(x11_sockets[0])
            if first_socket_name.startswith("X"):
                os.environ["DISPLAY"] = ":" + first_socket_name[1:]

    if not os.environ.get("XAUTHORITY") or not os.path.isfile(os.environ.get("XAUTHORITY", "")):
        xauth_candidates = glob.glob("/host_home/*/.Xauthority") + glob.glob("/home/*/.Xauthority")
        for xauth_path in xauth_candidates:
            if os.path.isfile(xauth_path):
                os.environ["XAUTHORITY"] = xauth_path
                break


def is_interactive_gui_display_available() -> bool:
    # Checks whether the current machine can actually display a visible interactive browser window
    if sys.platform.startswith("linux"):
        _auto_configure_linux_x11_environment()
        has_x11_display = bool(os.environ.get("DISPLAY", "").strip())
        has_wayland_display = bool(os.environ.get("WAYLAND_DISPLAY", "").strip())
        if not has_x11_display and not has_wayland_display:
            return False
    if os.environ.get("DOCKER_CONTAINER", "").strip().lower() == "true":
        if not os.environ.get("DISPLAY", "").strip() and not os.environ.get("WAYLAND_DISPLAY", "").strip():
            return False
    return True


def normalize_single_cookie_for_cdp(raw_cookie_dict: Dict[str, Any]) -> Optional[Dict[str, Any]]:
    # Converts a raw cookie from any browser/extension export (Cookie-Editor, Firefox, Chrome, Playwright)
    # into a strictly valid Chrome DevTools Protocol (CDP) CookieParam dictionary.
    # Invalid fields such as partitionKey: null or sameSite: "no_restriction" cause CDP Storage.setCookies
    # to reject the entire cookie batch with code -32602.
    if not isinstance(raw_cookie_dict, dict):
        return None

    cookie_name = str(raw_cookie_dict.get("name", "")).strip()
    if len(cookie_name) == 0:
        return None

    raw_value = raw_cookie_dict.get("value", "")
    if raw_value is None:
        cookie_value = ""
    else:
        cookie_value = str(raw_value)

    cookie_domain = str(raw_cookie_dict.get("domain", "")).strip()
    cookie_url = str(raw_cookie_dict.get("url", "")).strip()
    if len(cookie_domain) == 0 and len(cookie_url) > 0:
        from urllib.parse import urlparse
        parsed_cookie_url = urlparse(cookie_url)
        if parsed_cookie_url.hostname:
            cookie_domain = parsed_cookie_url.hostname

    if len(cookie_domain) == 0:
        return None

    cookie_path = str(raw_cookie_dict.get("path", "/")).strip()
    if len(cookie_path) == 0:
        cookie_path = "/"

    # Normalize SameSite values from Cookie-Editor / Firefox / Chrome into CDP CookieSameSite enum
    raw_same_site_value = raw_cookie_dict.get("sameSite")
    normalized_same_site = ""
    if raw_same_site_value is not None:
        same_site_lower = str(raw_same_site_value).strip().lower()
        if same_site_lower in ["none", "no_restriction"]:
            normalized_same_site = "None"
        elif same_site_lower == "lax":
            normalized_same_site = "Lax"
        elif same_site_lower == "strict":
            normalized_same_site = "Strict"

    is_secure_cookie = bool(raw_cookie_dict.get("secure", False))
    is_http_only_cookie = bool(raw_cookie_dict.get("httpOnly", False))

    # Chromium silently drops cookies with SameSite=None unless Secure=True is also set
    if normalized_same_site == "None":
        is_secure_cookie = True

    # Ensure core X.com authentication cookies are always marked Secure
    lower_domain = cookie_domain.lower()
    if ("x.com" in lower_domain or "twitter.com" in lower_domain) and cookie_name in ["auth_token", "ct0", "twid", "kdt"]:
        is_secure_cookie = True

    cleaned_cookie_dict: Dict[str, Any] = {
        "name": cookie_name,
        "value": cookie_value,
        "domain": cookie_domain,
        "path": cookie_path,
        "secure": is_secure_cookie,
        "httpOnly": is_http_only_cookie
    }

    if len(normalized_same_site) > 0:
        cleaned_cookie_dict["sameSite"] = normalized_same_site

    # Support both standard Playwright/CDP 'expires' and Cookie-Editor/Firefox 'expirationDate'
    is_session_only = bool(raw_cookie_dict.get("session", False))
    raw_expiration = raw_cookie_dict.get("expires")
    if raw_expiration is None:
        raw_expiration = raw_cookie_dict.get("expirationDate")

    parsed_expiration_float: Optional[float] = None
    if not is_session_only and raw_expiration is not None:
        try:
            candidate_float = float(raw_expiration)
            # Only include positive timestamps; negative or zero values represent session cookies in CDP
            if candidate_float > 0:
                parsed_expiration_float = candidate_float
        except Exception:
            parsed_expiration_float = None

    # Never allow core X.com authentication cookies (auth_token, ct0, twid, kdt) to become
    # ephemeral session-only or short-lived cookies inside Chromium, which causes premature logout.
    is_essential_x_cookie = (
        ("x.com" in lower_domain or "twitter.com" in lower_domain)
        and cookie_name in ESSENTIAL_PERSISTENT_X_COOKIE_NAMES
    )
    if is_essential_x_cookie:
        current_epoch_seconds = time.time()
        minimum_desired_expiry = current_epoch_seconds + LONG_LIVED_COOKIE_MINIMUM_SECONDS
        if parsed_expiration_float is None or parsed_expiration_float < minimum_desired_expiry:
            parsed_expiration_float = round(current_epoch_seconds + LONG_LIVED_COOKIE_TARGET_SECONDS, 3)

    if parsed_expiration_float is not None:
        cleaned_cookie_dict["expires"] = parsed_expiration_float

    return cleaned_cookie_dict


def normalize_storage_state_payload(parsed_json_payload: Any) -> Dict[str, Any]:
    # Normalizes any cookie JSON payload (Playwright storage_state dict or flat Cookie-Editor array)
    # into a clean CDP-safe storage_state dict, and mirrors essential X/Twitter auth cookies
    # between .twitter.com and .x.com so legacy Twitter cookie exports work seamlessly on x.com.
    raw_cookies_list = []
    origins_list = []
    preserved_detected_account = ""

    if isinstance(parsed_json_payload, dict):
        if isinstance(parsed_json_payload.get("cookies"), list):
            raw_cookies_list = parsed_json_payload.get("cookies", [])
        if isinstance(parsed_json_payload.get("origins"), list):
            origins_list = parsed_json_payload.get("origins", [])
        preserved_detected_account = str(parsed_json_payload.get("detected_account", "")).strip()
    elif isinstance(parsed_json_payload, list):
        raw_cookies_list = parsed_json_payload

    deduplicated_cookies_map: Dict[Tuple[str, str, str], Dict[str, Any]] = {}
    ordered_cookie_keys: List[Tuple[str, str, str]] = []

    for raw_cookie_item in raw_cookies_list:
        cleaned_cookie = normalize_single_cookie_for_cdp(raw_cookie_item)
        if cleaned_cookie is None:
            continue

        cookie_key = (
            cleaned_cookie["name"],
            cleaned_cookie["domain"].lower(),
            cleaned_cookie["path"]
        )
        if cookie_key not in deduplicated_cookies_map:
            ordered_cookie_keys.append(cookie_key)
        deduplicated_cookies_map[cookie_key] = cleaned_cookie

    normalized_cookies_list: List[Dict[str, Any]] = []
    for cookie_key in ordered_cookie_keys:
        normalized_cookies_list.append(deduplicated_cookies_map[cookie_key])

    # Track which essential auth cookies exist on .x.com vs .twitter.com
    essential_auth_cookie_names = ["auth_token", "ct0", "twid", "kdt"]
    x_domain_cookie_names = set()
    twitter_domain_cookie_names = set()
    twitter_domain_cookies_by_name: Dict[str, Dict[str, Any]] = {}
    x_domain_cookies_by_name: Dict[str, Dict[str, Any]] = {}

    for cookie_item in normalized_cookies_list:
        cookie_name = cookie_item["name"]
        cookie_domain_lower = cookie_item["domain"].lower()
        if cookie_domain_lower == ".x.com" or cookie_domain_lower == "x.com":
            x_domain_cookie_names.add(cookie_name)
            if cookie_name in essential_auth_cookie_names:
                x_domain_cookies_by_name[cookie_name] = cookie_item
        elif cookie_domain_lower == ".twitter.com" or cookie_domain_lower == "twitter.com":
            twitter_domain_cookie_names.add(cookie_name)
            if cookie_name in essential_auth_cookie_names:
                twitter_domain_cookies_by_name[cookie_name] = cookie_item

    # Mirror missing essential auth cookies from .twitter.com -> .x.com so https://x.com/home receives them
    for auth_cookie_name in essential_auth_cookie_names:
        if auth_cookie_name not in x_domain_cookie_names and auth_cookie_name in twitter_domain_cookies_by_name:
            mirrored_x_cookie = dict(twitter_domain_cookies_by_name[auth_cookie_name])
            mirrored_x_cookie["domain"] = ".x.com"
            mirrored_x_cookie["secure"] = True
            normalized_cookies_list.append(mirrored_x_cookie)
            x_domain_cookie_names.add(auth_cookie_name)

    # Also mirror auth_token/ct0 from .x.com -> .twitter.com for legacy twitter.com redirect flows
    for auth_cookie_name in ["auth_token", "ct0"]:
        if auth_cookie_name not in twitter_domain_cookie_names and auth_cookie_name in x_domain_cookies_by_name:
            mirrored_twitter_cookie = dict(x_domain_cookies_by_name[auth_cookie_name])
            mirrored_twitter_cookie["domain"] = ".twitter.com"
            mirrored_twitter_cookie["secure"] = True
            normalized_cookies_list.append(mirrored_twitter_cookie)
            twitter_domain_cookie_names.add(auth_cookie_name)

    normalized_result: Dict[str, Any] = {
        "cookies": normalized_cookies_list,
        "origins": origins_list
    }
    if len(preserved_detected_account) > 0:
        normalized_result["detected_account"] = preserved_detected_account

    return normalized_result


def _resolve_single_candidate_cookie_path(raw_candidate_path: str) -> str:
    # Resolves a single configured cookie path across Windows/Linux separator differences
    if not raw_candidate_path or not str(raw_candidate_path).strip():
        return ""

    raw_text = str(raw_candidate_path).strip()
    posix_text = raw_text.replace("\\", "/")
    candidate_paths_to_check = [
        raw_text,
        posix_text,
        os.path.join(PROJECT_ROOT_DIRECTORY, posix_text)
    ]

    # Also check by filename inside the cookies/ directory (handles Windows absolute paths copied to Linux)
    candidate_basename = os.path.basename(posix_text)
    if candidate_basename and candidate_basename.lower().endswith(".json"):
        candidate_paths_to_check.append(os.path.join(get_cookies_directory_path(), candidate_basename))

    for path_option in candidate_paths_to_check:
        if path_option and os.path.isfile(path_option):
            return os.path.abspath(path_option)

    return ""


def resolve_existing_cookie_file_path(configured_cookie_path: str = "") -> str:
    # Finds the best available X.com cookie file on disk, handling Windows-to-Linux path migration
    # and auto-discovering copied cookie JSON files inside cookies/ when account_default.json is absent.
    direct_match = _resolve_single_candidate_cookie_path(configured_cookie_path)
    if direct_match:
        return direct_match

    env_cookie_path = os.getenv("X_COOKIE_FILE_PATH", "")
    env_match = _resolve_single_candidate_cookie_path(env_cookie_path)
    if env_match:
        return env_match

    default_cookie_path = os.path.join(get_cookies_directory_path(), "account_default.json")
    if os.path.isfile(default_cookie_path):
        return os.path.abspath(default_cookie_path)

    # Auto-discover any copied cookie JSON file in cookies/, preferring files that have auth_token + ct0
    discovered_accounts = list_all_cookie_accounts()
    best_auth_account_path = ""
    best_auth_mtime = -1.0
    fallback_x_account_path = ""
    fallback_x_mtime = -1.0

    for account_record in discovered_accounts:
        candidate_full_path = account_record.get("file_path", "")
        if not candidate_full_path or not os.path.isfile(candidate_full_path):
            continue

        file_mtime = 0.0
        try:
            file_mtime = os.path.getmtime(candidate_full_path)
        except Exception:
            file_mtime = 0.0

        if account_record.get("has_auth_token"):
            if file_mtime > best_auth_mtime:
                best_auth_mtime = file_mtime
                best_auth_account_path = os.path.abspath(candidate_full_path)
        elif account_record.get("x_cookies_count", 0) > 0:
            if file_mtime > fallback_x_mtime:
                fallback_x_mtime = file_mtime
                fallback_x_account_path = os.path.abspath(candidate_full_path)

    if best_auth_account_path:
        return best_auth_account_path
    if fallback_x_account_path:
        return fallback_x_account_path

    return ""


def load_normalized_storage_state_from_file(cookie_file_path: str) -> Optional[Dict[str, Any]]:
    # Reads a cookie file from disk and returns a normalized, CDP-ready storage_state dictionary
    resolved_path = _resolve_single_candidate_cookie_path(cookie_file_path)
    if not resolved_path:
        return None

    try:
        with open(resolved_path, "r", encoding="utf-8") as file_pointer:
            raw_json_payload = json.load(file_pointer)
        return normalize_storage_state_payload(raw_json_payload)
    except Exception as load_error:
        print(f"Notice: unable to load normalized storage state from {resolved_path}: {load_error}")
        return None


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
        resolved_active_candidate = _resolve_single_candidate_cookie_path(active_cookie_file_path)
        if resolved_active_candidate:
            normalized_active_path = os.path.normpath(os.path.abspath(resolved_active_candidate))
        else:
            normalized_active_path = os.path.normpath(os.path.abspath(active_cookie_file_path.replace("\\", "/")))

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
            "relative_path": build_portable_relative_cookie_path(entry_name),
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

    # Standardize and normalize all cookies so Cookie-Editor / Firefox / Chrome exports
    # never fail CDP Storage.setCookies validation on headless Chromium
    standardized_storage_state = normalize_storage_state_payload(parsed_content)

    # Save atomically so interrupted writes never corrupt the cookie JSON file
    temp_target_path = target_file_path + ".tmp"
    with open(temp_target_path, "w", encoding="utf-8") as file_pointer:
        json.dump(standardized_storage_state, file_pointer, indent=2, ensure_ascii=False)
    os.replace(temp_target_path, target_file_path)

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
        "relative_path": build_portable_relative_cookie_path(f"{safe_account_name}.json"),
        "total_cookies": total_cookies_count,
        "x_cookies_count": x_cookies_count,
        "has_auth_token": has_auth_token,
        "has_ct0": has_ct0
    }


def save_normalized_cookies_atomically(
    raw_account_name: str,
    cookies_list: List[Dict[str, Any]],
    detected_account: str = "",
    origins_list: Optional[List[Any]] = None
) -> Dict[str, Any]:
    # Normalizes raw CDP/browser cookies, enforces long-lived expiry on X auth cookies,
    # mirrors .x.com <-> .twitter.com auth cookies, and persists atomically to cookies/<name>.json.
    payload_to_normalize: Dict[str, Any] = {
        "cookies": cookies_list if isinstance(cookies_list, list) else [],
        "origins": origins_list if isinstance(origins_list, list) else []
    }
    if detected_account and str(detected_account).strip():
        payload_to_normalize["detected_account"] = str(detected_account).strip()

    result = import_cookie_json_payload(raw_account_name, payload_to_normalize)
    if detected_account and str(detected_account).strip():
        result["detected_account"] = str(detected_account).strip()
    return result


def import_x_tokens_directly(
    raw_account_name: str,
    auth_token_value: str,
    ct0_value: str
) -> Dict[str, Any]:
    # Builds a complete, long-lived, dual-domain storage_state from just auth_token and ct0
    # copied from Firefox/Chrome DevTools -> Storage -> Cookies on https://x.com.
    clean_auth_token = str(auth_token_value or "").strip().strip('"').strip("'")
    clean_ct0 = str(ct0_value or "").strip().strip('"').strip("'")

    if len(clean_auth_token) < 10:
        return {
            "success": False,
            "error": "auth_token is missing or too short. Please copy the full auth_token value from x.com cookies."
        }
    if len(clean_ct0) < 10:
        return {
            "success": False,
            "error": "ct0 is missing or too short. Please copy the full ct0 value from x.com cookies."
        }

    long_lived_expiry = round(time.time() + LONG_LIVED_COOKIE_TARGET_SECONDS, 3)
    constructed_cookies = [
        {
            "name": "auth_token",
            "value": clean_auth_token,
            "domain": ".x.com",
            "path": "/",
            "secure": True,
            "httpOnly": True,
            "sameSite": "None",
            "expires": long_lived_expiry
        },
        {
            "name": "ct0",
            "value": clean_ct0,
            "domain": ".x.com",
            "path": "/",
            "secure": True,
            "httpOnly": False,
            "sameSite": "Lax",
            "expires": long_lived_expiry
        }
    ]
    return save_normalized_cookies_atomically(raw_account_name, constructed_cookies)


async def refresh_and_persist_authenticated_cookies(
    browser_instance: Any,
    cookie_file_path: str,
    detected_account: str = ""
) -> bool:
    # Safely persists rotated session cookies (such as refreshed ct0 and twid) from a live Chromium
    # instance back to disk so sessions stay fresh and do not expire mid-run.
    # SAFETY GATE: Only writes if the browser is genuinely logged in AND live cookies still contain
    # both a valid auth_token and ct0 — never overwrites valid cookies with logged-out guest cookies.
    import trends

    resolved_target_path = _resolve_single_candidate_cookie_path(cookie_file_path)
    if not resolved_target_path:
        return False

    try:
        is_logged_in = await trends.check_is_x_logged_in(browser_instance)
        if not is_logged_in:
            return False

        live_cdp_cookies = await browser_instance._cdp_get_cookies()
        if not isinstance(live_cdp_cookies, list) or len(live_cdp_cookies) == 0:
            return False

        has_valid_auth_token = False
        has_valid_ct0 = False
        for live_cookie in live_cdp_cookies:
            if not isinstance(live_cookie, dict):
                continue
            cookie_domain = str(live_cookie.get("domain", "")).lower()
            cookie_name = str(live_cookie.get("name", ""))
            cookie_value = str(live_cookie.get("value", "")).strip()
            if ("x.com" in cookie_domain or "twitter.com" in cookie_domain) and len(cookie_value) > 0:
                if cookie_name == "auth_token":
                    has_valid_auth_token = True
                elif cookie_name == "ct0":
                    has_valid_ct0 = True

        if not has_valid_auth_token or not has_valid_ct0:
            return False

        # Preserve any existing detected_account label and origins already on disk
        existing_detected_account = str(detected_account or "").strip()
        existing_origins = []
        try:
            with open(resolved_target_path, "r", encoding="utf-8") as existing_reader:
                existing_doc = json.load(existing_reader)
            if isinstance(existing_doc, dict):
                if not existing_detected_account:
                    existing_detected_account = str(existing_doc.get("detected_account", "")).strip()
                if isinstance(existing_doc.get("origins"), list):
                    existing_origins = existing_doc.get("origins", [])
        except Exception:
            pass

        refreshed_payload = normalize_storage_state_payload({
            "cookies": live_cdp_cookies,
            "origins": existing_origins,
            "detected_account": existing_detected_account
        })

        temp_save_path = resolved_target_path + ".tmp"
        with open(temp_save_path, "w", encoding="utf-8") as temp_writer:
            json.dump(refreshed_payload, temp_writer, indent=2, ensure_ascii=False)
        os.replace(temp_save_path, resolved_target_path)
        return True
    except Exception:
        return False


def import_cookie_file_from_path(raw_account_name: str, file_path: str) -> Dict[str, Any]:
    # Imports X.com cookies from a manually selected file path on disk (supports both .json and Firefox cookies.sqlite)
    clean_path = str(file_path or "").strip()
    if not clean_path or not os.path.isfile(clean_path):
        return {
            "success": False,
            "error": f"Selected cookie file does not exist: {clean_path}"
        }

    lower_name = os.path.basename(clean_path).lower()
    if lower_name.endswith(".sqlite") or "cookies.sqlite" in lower_name:
        extracted_cookies = read_x_cookies_from_firefox_sqlite(clean_path)
        auth_token_val, ct0_val, twid_user_id = _inspect_x_cookie_tokens_in_list(extracted_cookies)
        if not auth_token_val or not ct0_val:
            return {
                "success": False,
                "error": (
                    f"Read {len(extracted_cookies)} X.com cookie(s) from {os.path.basename(clean_path)}, "
                    "but active auth_token + ct0 were not found. Make sure you are logged into x.com in that Firefox profile."
                )
            }
        detected_label = f"User ID: {twid_user_id}" if twid_user_id else ""
        save_res = save_normalized_cookies_atomically(
            raw_account_name=raw_account_name,
            cookies_list=extracted_cookies,
            detected_account=detected_label
        )
        save_res["source"] = "firefox_file"
        return save_res

    try:
        with open(clean_path, "r", encoding="utf-8") as json_reader:
            parsed_json = json.load(json_reader)
        save_res = import_cookie_json_payload(raw_account_name, parsed_json)
        save_res["source"] = "json_file"
        return save_res
    except Exception as read_err:
        return {
            "success": False,
            "error": f"Failed to parse JSON cookie file '{os.path.basename(clean_path)}': {str(read_err)}"
        }


def import_cookie_file_from_base64(
    raw_account_name: str,
    file_name: str,
    content_base64: str
) -> Dict[str, Any]:
    # Imports a cookie file uploaded from the user's browser file picker (.json or Firefox cookies.sqlite)
    import base64

    clean_file_name = os.path.basename(str(file_name or "cookies.json").strip())
    if not content_base64:
        return {"success": False, "error": "Uploaded file content is empty."}

    try:
        raw_bytes = base64.b64decode(content_base64)
    except Exception as decode_err:
        return {"success": False, "error": f"Invalid file encoding: {str(decode_err)}"}

    temp_upload_dir = tempfile.mkdtemp(prefix="cookie_upload_")
    try:
        temp_file_path = os.path.join(temp_upload_dir, clean_file_name)
        with open(temp_file_path, "wb") as bin_writer:
            bin_writer.write(raw_bytes)
        return import_cookie_file_from_path(raw_account_name, temp_file_path)
    finally:
        try:
            shutil.rmtree(temp_upload_dir, ignore_errors=True)
        except Exception:
            pass


def browse_linux_cookie_directory(directory_path: str = "") -> Dict[str, Any]:
    # Lists directories (including hidden folders like .mozilla) and cookie files (.json / .sqlite)
    # so the user can manually browse to their Linux cookie location from the UI.
    default_start_dir = "/host_home" if os.path.isdir("/host_home") else os.path.expanduser("~")
    if not default_start_dir or not os.path.isdir(default_start_dir):
        default_start_dir = get_cookies_directory_path()

    requested_dir = str(directory_path or "").strip()
    if len(requested_dir) == 0:
        current_dir = default_start_dir
    else:
        current_dir = os.path.abspath(requested_dir)

    if not os.path.isdir(current_dir):
        return {
            "success": False,
            "error": f"Directory not found: {current_dir}",
            "current_path": current_dir,
            "parent_path": os.path.dirname(current_dir),
            "directories": [],
            "cookie_files": [],
            "quick_paths": []
        }

    subdirectories_list: List[Dict[str, str]] = []
    cookie_files_list: List[Dict[str, Any]] = []

    try:
        all_entries = sorted(os.listdir(current_dir), key=lambda entry_str: entry_str.lower())
    except Exception as list_err:
        return {
            "success": False,
            "error": f"Cannot read directory '{current_dir}': {str(list_err)}",
            "current_path": current_dir,
            "parent_path": os.path.dirname(current_dir),
            "directories": [],
            "cookie_files": [],
            "quick_paths": []
        }

    for entry_name in all_entries:
        full_entry_path = os.path.join(current_dir, entry_name)
        try:
            if os.path.isdir(full_entry_path):
                subdirectories_list.append({
                    "name": entry_name,
                    "path": full_entry_path
                })
            elif os.path.isfile(full_entry_path):
                lower_entry = entry_name.lower()
                if lower_entry.endswith(".json") or lower_entry.endswith(".sqlite"):
                    file_size = 0
                    try:
                        file_size = os.path.getsize(full_entry_path)
                    except Exception:
                        file_size = 0
                    cookie_files_list.append({
                        "name": entry_name,
                        "path": full_entry_path,
                        "kind": "sqlite" if lower_entry.endswith(".sqlite") else "json",
                        "size_bytes": file_size
                    })
        except Exception:
            continue

    # Build quick-jump shortcuts (detected Firefox profiles + /host_home + cookies/)
    quick_paths_list: List[Dict[str, str]] = []
    if os.path.isdir("/host_home"):
        quick_paths_list.append({"label": "Linux /home (/host_home)", "path": "/host_home"})
    user_home_path = os.path.expanduser("~")
    if user_home_path and os.path.isdir(user_home_path) and user_home_path != "/host_home":
        quick_paths_list.append({"label": "Home Directory", "path": user_home_path})
    quick_paths_list.append({"label": "Project cookies/", "path": get_cookies_directory_path()})

    detected_ff_dbs = find_firefox_cookie_databases()
    for ff_idx in range(min(3, len(detected_ff_dbs))):
        ff_profile_dir = os.path.dirname(detected_ff_dbs[ff_idx])
        quick_paths_list.append({
            "label": "Firefox: " + os.path.basename(ff_profile_dir),
            "path": ff_profile_dir
        })

    parent_dir = os.path.dirname(current_dir)
    if parent_dir == current_dir:
        parent_dir = ""

    return {
        "success": True,
        "current_path": current_dir,
        "parent_path": parent_dir,
        "directories": subdirectories_list[:200],
        "cookie_files": cookie_files_list[:200],
        "quick_paths": quick_paths_list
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
            "relative_path": build_portable_relative_cookie_path(f"{safe_account_name}.json"),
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

    # Fail fast on headless Linux servers without a GUI display instead of hanging for minutes
    if not is_interactive_gui_display_available():
        return {
            "success": False,
            "error": (
                "Interactive browser login cannot open a visible window on a headless server (no DISPLAY available). "
                "Please export your X.com cookies from your desktop browser and upload them via Settings -> Import JSON, "
                "or copy your cookie JSON file into the ./cookies/ folder."
            )
        }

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
        from browser_use.browser.profile import ProxySettings
        login_profile_path = trends.get_persistent_profile_path(f"login_session_{safe_account_name}")
        chrome_exe = trends.find_system_chrome_executable_path()

        browser_arguments: Dict[str, Any] = {
            "headless": False,
            "user_data_dir": login_profile_path,
            "user_agent": CONSISTENT_X_BROWSER_USER_AGENT,
            "ignore_default_args": [
                "--disable-window-activation",
                "--disable-focus-on-load"
            ],
            "args": [
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-blink-features=AutomationControlled",
                "--disable-infobars",
                "--start-maximized",
                "--new-window"
            ]
        }
        if chrome_exe and os.path.exists(chrome_exe):
            browser_arguments["executable_path"] = chrome_exe

        active_proxy_cfg = trends.get_configured_proxy_settings()
        if active_proxy_cfg.get("is_enabled"):
            browser_arguments["proxy"] = ProxySettings(
                server=active_proxy_cfg["proxy_server"],
                bypass=active_proxy_cfg["proxy_bypass"]
            )

        browser_instance = Browser(**browser_arguments)
        is_authenticated = False
        detected_account_info = ""
        saved_cookie_result: Optional[Dict[str, Any]] = None

        try:
            await browser_instance.start()
            if sys.platform == "win32":
                agent_pid = trends.get_browser_process_id(browser_instance)
                trends.bring_chrome_window_to_foreground(target_process_id=agent_pid)

            await browser_instance.navigate_to("https://x.com/login")

            # Poll every 2 seconds until X.com authentication completes
            max_poll_cycles = max(1, int(timeout_seconds // 2))
            for poll_tick in range(max_poll_cycles):
                if cancellation_checker is not None and cancellation_checker():
                    break
                await asyncio.sleep(2)

                # Check BOTH live CDP cookies (auth_token + ct0) AND DOM login indicators
                live_cdp_cookies = []
                has_live_auth_token = False
                has_live_ct0 = False
                try:
                    live_cdp_cookies = await browser_instance._cdp_get_cookies()
                    for c_item in live_cdp_cookies:
                        if not isinstance(c_item, dict):
                            continue
                        c_domain = str(c_item.get("domain", "")).lower()
                        c_name = str(c_item.get("name", ""))
                        c_val = str(c_item.get("value", "")).strip()
                        if ("x.com" in c_domain or "twitter.com" in c_domain) and len(c_val) > 0:
                            if c_name == "auth_token":
                                has_live_auth_token = True
                            elif c_name == "ct0":
                                has_live_ct0 = True
                except Exception:
                    live_cdp_cookies = []

                is_dom_logged_in = await trends.check_is_x_logged_in(browser_instance)
                if is_dom_logged_in and has_live_auth_token:
                    is_authenticated = True
                elif has_live_auth_token and has_live_ct0:
                    # Also confirm user has moved past the login page
                    try:
                        current_page = await browser_instance.get_current_page()
                        page_url_lower = str(await current_page.evaluate("() => window.location.href")).lower() if current_page else ""
                        if "x.com" in page_url_lower and "/login" not in page_url_lower and "/i/flow/login" not in page_url_lower and "mode=login" not in page_url_lower:
                            is_authenticated = True
                    except Exception:
                        pass

                if is_authenticated:
                    # Give X.com 2 extra seconds to populate profile DOM and finish setting cookies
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

                    # Capture final live CDP cookies and save normalized long-lived (180-day) cookies atomically
                    final_cookies_list = []
                    try:
                        final_cookies_list = await browser_instance._cdp_get_cookies()
                    except Exception:
                        final_cookies_list = live_cdp_cookies

                    if len(final_cookies_list) > 0:
                        saved_cookie_result = save_normalized_cookies_atomically(
                            raw_account_name=safe_account_name,
                            cookies_list=final_cookies_list,
                            detected_account=detected_account_info
                        )
                    else:
                        await browser_instance.export_storage_state(output_path=target_output_file)
                        if os.path.exists(target_output_file):
                            with open(target_output_file, "r", encoding="utf-8") as f_read:
                                raw_exported_doc = json.load(f_read)
                            exported_cookies = raw_exported_doc.get("cookies", []) if isinstance(raw_exported_doc, dict) else []
                            saved_cookie_result = save_normalized_cookies_atomically(
                                raw_account_name=safe_account_name,
                                cookies_list=exported_cookies,
                                detected_account=detected_account_info
                            )
                    break
        finally:
            try:
                await browser_instance.close()
            except Exception:
                pass

        return {
            "is_authenticated": is_authenticated,
            "detected_account": detected_account_info,
            "saved_result": saved_cookie_result
        }

    try:
        login_result = worker_event_loop.run_until_complete(_async_inner())
        if not login_result.get("is_authenticated"):
            return {
                "success": False,
                "error": f"Interactive login timed out after {timeout_seconds} seconds without detecting a completed login."
            }

        saved_res = login_result.get("saved_result")
        if isinstance(saved_res, dict) and saved_res.get("success"):
            saved_res["detected_account"] = login_result.get("detected_account", "") or saved_res.get("detected_account", "")
            return saved_res

        all_cookies = []
        if os.path.exists(target_output_file):
            try:
                with open(target_output_file, "r", encoding="utf-8") as f:
                    storage_data = json.load(f)
                all_cookies = storage_data.get("cookies", [])
            except Exception:
                pass

        x_cookies_count = 0
        has_auth_token = False
        has_ct0 = False
        for c_item in all_cookies:
            if isinstance(c_item, dict):
                c_dom = str(c_item.get("domain", "")).lower()
                if "x.com" in c_dom or "twitter.com" in c_dom:
                    x_cookies_count = x_cookies_count + 1
                    if c_item.get("name") == "auth_token":
                        has_auth_token = True
                    elif c_item.get("name") == "ct0":
                        has_ct0 = True

        return {
            "success": True,
            "account_name": safe_account_name,
            "file_name": f"{safe_account_name}.json",
            "file_path": target_output_file,
            "relative_path": build_portable_relative_cookie_path(f"{safe_account_name}.json"),
            "detected_account": login_result.get("detected_account", ""),
            "total_cookies": len(all_cookies),
            "x_cookies_count": x_cookies_count,
            "has_auth_token": has_auth_token,
            "has_ct0": has_ct0
        }
    except Exception as login_err:
        err_text = str(login_err)
        if "missing x server" in err_text.lower() or "authorization required" in err_text.lower() or "cannot open display" in err_text.lower():
            err_text = (
                f"{err_text} — On Linux with Docker, run 'xhost +local:docker' in your Linux terminal "
                "once so the container can open the visible X.com browser window on your desktop."
            )
        return {
            "success": False,
            "error": err_text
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

    normalized_storage_dict = load_normalized_storage_state_from_file(target_cookie_path)
    if not normalized_storage_dict or len(normalized_storage_dict.get("cookies", [])) == 0:
        worker_event_loop.close()
        return {
            "success": False,
            "is_authenticated": False,
            "detected_account": "",
            "detected_handle": "",
            "detected_display_name": "",
            "error": "Cookie file contains no valid cookies after CDP normalization.",
            "file_path": target_cookie_path
        }

    async def _async_inner():
        clean_browser_arguments = {
            "headless": True,
            "storage_state": None,
            "user_data_dir": None,
            "args": [
                "--disable-blink-features=AutomationControlled",
                "--no-sandbox",
                "--disable-infobars"
            ],
            "user_agent": CONSISTENT_X_BROWSER_USER_AGENT
        }
        browser_instance = Browser(**clean_browser_arguments)
        is_authenticated = False
        detected_account_info = ""
        detected_handle = ""
        detected_display_name = ""

        try:
            await browser_instance.start()

            # Inject normalized storage state cookies directly via CDP and verify they are loaded
            if target_cookie_path and os.path.exists(target_cookie_path):
                await trends.inject_storage_state_into_browser_instance(browser_instance, target_cookie_path)

            page = await browser_instance.get_current_page()
            await page.goto("https://x.com/home")

            # If X redirected to login on initial navigation before cookies settled, re-inject once and retry
            await asyncio.sleep(2)
            try:
                first_check_url = str(await page.evaluate("() => window.location.href")).lower()
                if "/login" in first_check_url or "/i/flow/login" in first_check_url or first_check_url.rstrip("/") == "https://x.com":
                    await trends.inject_storage_state_into_browser_instance(browser_instance, target_cookie_path)
                    await page.goto("https://x.com/home")
            except Exception:
                pass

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

            # Persist refreshed/rotated authenticated cookies (ct0, twid, detected_account) back to disk
            # so verified sessions remain long-lived and never expire prematurely.
            if is_authenticated and os.path.exists(target_cookie_path):
                refreshed_ok = await refresh_and_persist_authenticated_cookies(
                    browser_instance,
                    target_cookie_path,
                    detected_account=detected_account_info
                )
                if not refreshed_ok and detected_account_info:
                    try:
                        with open(target_cookie_path, "r", encoding="utf-8") as f_read:
                            saved_cookie_doc = json.load(f_read)
                        saved_cookie_doc = normalize_storage_state_payload(saved_cookie_doc)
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

    resolved_cookie_path = _resolve_single_candidate_cookie_path(cookie_file_path)
    if not resolved_cookie_path:
        return {
            "success": False,
            "is_authenticated": False,
            "detected_account": "",
            "error": f"Cookie file not found at: {cookie_file_path}"
        }

    # Execute in a dedicated thread with its own ProactorEventLoop so Uvicorn's event loop is not blocked
    return await asyncio.to_thread(_sync_verify_worker, resolved_cookie_path)

