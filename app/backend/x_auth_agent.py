import os
import sys
import json
import asyncio
import datetime
import urllib.parse
from typing import Dict, Any, Optional, Callable
import httpx
from browser_use import Agent, Browser
from browser_use.browser.profile import ProxySettings
from browser_use.llm import ChatOpenAI

import trends
import app.backend.cookie_manager as cookie_manager

# File path where X.com credentials and authentication status are stored
def get_credentials_file_path() -> str:
    cookies_directory_path = cookie_manager.get_cookies_directory_path()
    return os.path.join(cookies_directory_path, "x_credentials.json")


def load_x_credentials() -> Dict[str, Any]:
    # Loads stored X credentials from disk or returns default empty values
    file_path = get_credentials_file_path()
    default_state = {
        "username_or_email": "",
        "password": "",
        "totp_secret": "",
        "account_name": "account_default",
        "is_authenticated": False,
        "detected_handle": "",
        "detected_display_name": "",
        "last_verified_at": "",
        "active_cookie_file": ""
    }

    if not os.path.exists(file_path):
        return default_state

    try:
        with open(file_path, "r", encoding="utf-8") as file_pointer:
            stored_data = json.load(file_pointer)
        if isinstance(stored_data, dict):
            for key_name in default_state:
                if key_name in stored_data:
                    default_state[key_name] = stored_data[key_name]
    except Exception as read_error:
        print(f"Notice: unable to read x_credentials.json: {read_error}")

    # Cross-reference with existing cookie account on disk if marked authenticated
    active_cookie_file = default_state.get("active_cookie_file", "")
    if active_cookie_file and not os.path.exists(active_cookie_file):
        # Fall back to checking relative path in cookies/
        possible_path = os.path.join(cookie_manager.get_cookies_directory_path(), os.path.basename(active_cookie_file))
        if os.path.exists(possible_path):
            default_state["active_cookie_file"] = possible_path

    return default_state


def save_x_credentials(credentials_data: Dict[str, Any]) -> Dict[str, Any]:
    # Persists updated credentials and authentication status to disk
    current_data = load_x_credentials()

    for key_name in credentials_data:
        current_data[key_name] = credentials_data[key_name]

    current_data["updated_at"] = datetime.datetime.now().isoformat()

    file_path = get_credentials_file_path()
    try:
        with open(file_path, "w", encoding="utf-8") as file_pointer:
            json.dump(current_data, file_pointer, indent=2, ensure_ascii=False)
    except Exception as write_error:
        print(f"Error saving x_credentials.json: {write_error}")

    return current_data


def clear_x_credentials() -> Dict[str, Any]:
    # Resets the stored credentials and marks authentication state as false
    cleared_state = {
        "username_or_email": "",
        "password": "",
        "totp_secret": "",
        "account_name": "account_default",
        "is_authenticated": False,
        "detected_handle": "",
        "detected_display_name": "",
        "last_verified_at": "",
        "active_cookie_file": ""
    }
    return save_x_credentials(cleared_state)


def _sync_autonomous_login_worker(
    raw_account_name: str,
    username_or_email: str,
    password: str,
    totp_secret: str = "",
    is_headless: bool = False,
    progress_callback: Optional[Callable[[str, str], None]] = None
) -> Dict[str, Any]:
    # Dedicated worker function running in a separate thread with a clean Windows Proactor event loop
    if sys.platform == "win32":
        trends.apply_windows_browser_launcher_patch()
        worker_event_loop = asyncio.WindowsProactorEventLoopPolicy().new_event_loop()
    else:
        worker_event_loop = asyncio.new_event_loop()

    asyncio.set_event_loop(worker_event_loop)

    safe_account_name = cookie_manager.sanitize_account_name_for_filename(raw_account_name)
    cookies_folder = cookie_manager.get_cookies_directory_path()
    target_output_file = os.path.join(cookies_folder, f"{safe_account_name}.json")

    def notify_progress(step_phase: str, message_text: str):
        if progress_callback:
            try:
                progress_callback(step_phase, message_text)
            except Exception:
                pass
        print(f"[X Sign-In Agent] [{step_phase}] {message_text}")

    async def _async_inner():
        notify_progress("INIT", "Preparing browser environment and local LLM client...")

        # 1. Configure browser proxy settings if enabled
        active_proxy_configuration = trends.get_configured_proxy_settings()
        browser_proxy_settings = None
        if active_proxy_configuration.get("is_enabled") and active_proxy_configuration.get("browser_proxy"):
            browser_proxy_settings = active_proxy_configuration.get("browser_proxy")

        chrome_executable = trends.find_system_chrome_executable_path()

        # 2. Build browser configuration with storage state auto-saving
        browser_options = {
            "headless": is_headless,
            "storage_state": target_output_file if os.path.exists(target_output_file) else None,
            "allowed_domains": ["*.x.com", "x.com", "*.twitter.com", "twitter.com"],
            "ignore_default_args": [
                "--disable-window-activation",
                "--disable-focus-on-load"
            ],
            "args": [
                "--start-maximized",
                "--new-window"
            ]
        }

        if chrome_executable and os.path.exists(chrome_executable):
            browser_options["executable_path"] = chrome_executable

        if browser_proxy_settings:
            browser_options["proxy"] = browser_proxy_settings

        browser_instance = Browser(**browser_options)

        # 3. Build local LLM client for browser-use agent
        # We ensure trust_env=False so the local LLM IP address is never routed through proxies
        vllm_base_url = os.getenv("VLLM_BASE_URL", "http://10.13.14.45:8000/v1")
        vllm_model_name = os.getenv("VLLM_MODEL_NAME", "Qwen/Qwen2.5-VL-7B-Instruct")
        vllm_api_key = os.getenv("VLLM_API_KEY", "EMPTY")

        httpx_client_for_llm = httpx.AsyncClient(
            trust_env=False,
            timeout=180.0
        )

        language_model_client = ChatOpenAI(
            model=vllm_model_name,
            base_url=vllm_base_url,
            api_key=vllm_api_key,
            http_client=httpx_client_for_llm,
            temperature=0.1
        )
        if not hasattr(language_model_client, "provider"):
            setattr(language_model_client, "provider", "openai")

        # 4. Configure sensitive credentials using browser-use's sensitive_data feature
        # This guarantees credentials are never visible to the LLM in plain text
        sensitive_data_dictionary: Dict[str, str] = {
            "x_user": username_or_email.strip(),
            "x_pass": password.strip(),
        }

        has_totp_code = False
        if totp_secret and totp_secret.strip():
            # browser-use requires TOTP secret placeholders to end with bu_2fa_code
            sensitive_data_dictionary["bu_2fa_code"] = totp_secret.strip()
            has_totp_code = True

        # 5. Formulate precise, step-by-step instructions for logging into X.com directly from https://x.com
        step_directives = [
            "1. You are starting on https://x.com directly. If already logged in and on the home feed, call done.",
            "2. FIRST ACTION - WRITE THE EMAIL/USERNAME FIRST:",
            "   - Look for the text input box (with placeholder 'Phone, email, or username' or labeled 'Email' or 'Username').",
            "   - Type x_user directly into this input box.",
            "   - If you see a 'Sign in' button and no input box yet, click 'Sign in' to open the dialog, then immediately type x_user into the input box.",
            "   - CRITICAL: DO NOT click 'Continue with Phone Number', 'Sign in with Apple', or 'Sign in with Google'! You must type x_user into the email input box.",
            "3. After typing x_user into the input box, click the 'Next' button.",
            "4. AFTER ENTERING EMAIL/USERNAME:",
            "   - If the modal asks for 2FA, a verification code, or phone number, look at the top right of the modal for the 'Use password' button and CLICK IT to reveal the password input.",
            "   - If X asks to confirm your identity by re-entering your username or phone, type x_user and click Next.",
            "5. ENTERING PASSWORD & LOGGING IN:",
            "   - Once the PASSWORD field appears (labeled 'Password' or type='password'), enter x_pass into it.",
            "   - Click the primary 'Log in' (or 'Sign in') button to submit.",
            "   - CRITICAL: DO NOT CLICK 'Forgot password?' or 'Forgot password'.",
        ]

        if has_totp_code:
            step_directives.append("6. If prompted for a 2-factor authentication code or confirmation code after password, enter bu_2fa_code and click Next.")
        else:
            step_directives.append("6. If prompted for a verification code sent to your email or SMS, wait briefly for confirmation.")

        step_directives.append("7. Confirm that you have successfully reached the X home feed (https://x.com/home) and see the navigation menu.")

        login_task_instructions = "\n".join(step_directives)

        # 6. Instantiate autonomous Browser Agent with vision strictly disabled
        # to ensure screenshots containing sensitive fields are never sent to the model
        outputs_directory_path = os.path.join(os.getcwd(), "outputs")
        os.makedirs(outputs_directory_path, exist_ok=True)

        notify_progress("STARTING", "Launching browser and autonomous agent...")

        login_agent = Agent(
            task=login_task_instructions,
            browser=browser_instance,
            llm=language_model_client,
            sensitive_data=sensitive_data_dictionary,
            initial_actions=[
                {"navigate": {"url": "https://x.com"}}
            ],
            use_vision=False,
            use_thinking=False,
            max_history_items=6,
            llm_timeout=180,
            step_timeout=240,
            file_system_path=outputs_directory_path,
            max_clickable_elements_length=40000,
            extend_system_message=(
                "You are an automated authentication specialist. Your ONLY mission is to log into X.com "
                "using the provided credentials (x_user, x_pass) and reach the authenticated home feed.\n"
                "STRICT RULES:\n"
                "1. Always start at https://x.com directly.\n"
                "2. FIRST ACTION: WRITE THE EMAIL/USERNAME FIRST (x_user). "
                "DO NOT CLICK 'Continue with Phone Number' or any 'Continue with...' buttons! "
                "Type x_user directly into the text input box, then click 'Next'.\n"
                "3. After clicking Next, if asked for phone number, 2FA, or confirmation, look for the 'Use password' button "
                "(usually at the top right of the modal) and CLICK 'Use password' to switch to password input.\n"
                "4. Only enter x_pass into the field when it is specifically a PASSWORD field (type='password' or labeled 'Password').\n"
                "5. After entering x_pass, click the primary 'Log in' or 'Sign in' button. "
                "DO NOT MISCLICK 'Forgot password?' or 'Forgot password' under any circumstances!\n"
                "6. If 2FA is prompted after password, enter bu_2fa_code.\n"
                "7. Once on https://x.com/home, you are done."
            )
        )

        agent_execution_error = None
        try:
            notify_progress("NAVIGATING", "Agent is executing login flow on X.com...")
            await login_agent.run()
        except Exception as run_err:
            agent_execution_error = run_err
            notify_progress("WARNING", f"Agent finished with notice: {str(run_err)}")

        # 7. Verify whether login succeeded and inspect authenticated profile DOM
        notify_progress("VERIFYING", "Verifying authenticated session and capturing cookies...")
        is_authenticated = False
        detected_handle = ""
        detected_display_name = ""

        try:
            # Check via DOM cookies and current page evaluation
            current_page = await browser_instance.get_current_page()
            if current_page:
                current_url = current_page.url
                if "x.com" in current_url and "login" not in current_url:
                    is_authenticated = await trends.check_is_x_logged_in(browser_instance)

            # Try navigating to home if not yet there to verify
            if not is_authenticated:
                await browser_instance.navigate_to("https://x.com/home")
                await asyncio.sleep(3)
                is_authenticated = await trends.check_is_x_logged_in(browser_instance)

            # If authenticated, evaluate profile link to extract username/handle
            if is_authenticated:
                for profile_attempt in range(3):
                    try:
                        account_dom = await current_page.evaluate("""
                            () => {
                                const profile_link = document.querySelector('[data-testid="AppTabBar_Profile_Link"]');
                                const href = profile_link ? profile_link.getAttribute('href') : '';
                                const switcher = document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]');
                                const text = switcher ? switcher.innerText : '';
                                return { href: href, text: text };
                            }
                        """)
                        if isinstance(account_dom, dict):
                            raw_href = str(account_dom.get("href", "")).strip().lstrip("/")
                            raw_text = str(account_dom.get("text", "")).strip().replace("\n", " ")
                            if raw_href:
                                detected_handle = f"@{raw_href}"
                            if raw_text:
                                detected_display_name = raw_text
                            if detected_handle:
                                break
                    except Exception:
                        pass
                    await asyncio.sleep(1)

            # 8. Export cookies to standardized storage_state JSON file
            notify_progress("SAVING_COOKIES", f"Exporting session storage to {target_output_file}...")
            await browser_instance.export_storage_state(output_path=target_output_file)

            # Save detected account directly into cookie JSON metadata
            if is_authenticated and detected_handle and os.path.exists(target_output_file):
                try:
                    with open(target_output_file, "r", encoding="utf-8") as f_read:
                        cookie_json_content = json.load(f_read)
                    cookie_json_content["detected_account"] = detected_handle
                    if detected_display_name:
                        cookie_json_content["detected_display_name"] = detected_display_name
                    with open(target_output_file, "w", encoding="utf-8") as f_write:
                        json.dump(cookie_json_content, f_write, indent=2, ensure_ascii=False)
                except Exception:
                    pass

        finally:
            try:
                await browser_instance.close()
            except Exception:
                pass

        return {
            "is_authenticated": is_authenticated,
            "detected_handle": detected_handle,
            "detected_display_name": detected_display_name,
            "target_output_file": target_output_file,
            "agent_error": str(agent_execution_error) if agent_execution_error else None
        }

    try:
        execution_result = worker_event_loop.run_until_complete(_async_inner())
        is_authenticated = execution_result.get("is_authenticated", False)
        detected_handle = execution_result.get("detected_handle", "")
        detected_display_name = execution_result.get("detected_display_name", "")

        # If not detected via DOM, perform fallback verification via cookie_manager
        if not is_authenticated and os.path.exists(target_output_file):
            notify_progress("SECONDARY_CHECK", "Performing secondary session verification on exported cookies...")
            verification_result = cookie_manager._sync_verify_worker(target_output_file)
            if verification_result.get("is_authenticated"):
                is_authenticated = True
                detected_handle = verification_result.get("detected_handle", "")
                detected_display_name = verification_result.get("detected_display_name", "")

        relative_cookie_path = os.path.join("cookies", f"{safe_account_name}.json")

        # Update saved credentials record with latest authentication outcome
        updated_credentials = {
            "username_or_email": username_or_email,
            "password": password,
            "totp_secret": totp_secret,
            "account_name": safe_account_name,
            "is_authenticated": is_authenticated,
            "detected_handle": detected_handle,
            "detected_display_name": detected_display_name,
            "last_verified_at": datetime.datetime.now().isoformat() if is_authenticated else "",
            "active_cookie_file": relative_cookie_path if is_authenticated else ""
        }
        save_x_credentials(updated_credentials)

        if is_authenticated:
            notify_progress("SUCCESS", f"Successfully signed into X as {detected_handle or username_or_email}! Cookies saved to {relative_cookie_path}")
            return {
                "success": True,
                "is_authenticated": True,
                "detected_handle": detected_handle,
                "detected_display_name": detected_display_name,
                "cookie_file_path": target_output_file,
                "relative_path": relative_cookie_path,
                "account_name": safe_account_name,
                "message": f"Successfully signed into X as {detected_handle or username_or_email}."
            }
        else:
            error_message = execution_result.get("agent_error") or "Autonomous sign-in finished without reaching an authenticated X session. Please verify your credentials or check if X prompted for unusual verification."
            notify_progress("ERROR", error_message)
            return {
                "success": False,
                "is_authenticated": False,
                "error": error_message,
                "account_name": safe_account_name
            }

    except Exception as general_error:
        notify_progress("FATAL_ERROR", f"Sign-in worker error: {str(general_error)}")
        return {
            "success": False,
            "is_authenticated": False,
            "error": str(general_error),
            "account_name": safe_account_name
        }
    finally:
        worker_event_loop.close()


async def run_autonomous_x_agent_login(
    account_name: str,
    username_or_email: str,
    password: str,
    totp_secret: str = "",
    is_headless: bool = False,
    progress_callback: Optional[Callable[[str, str], None]] = None
) -> Dict[str, Any]:
    # Executes the autonomous sign-in in a background worker thread
    return await asyncio.to_thread(
        _sync_autonomous_login_worker,
        account_name,
        username_or_email,
        password,
        totp_secret,
        is_headless,
        progress_callback
    )


async def verify_stored_x_session() -> Dict[str, Any]:
    # Re-verifies whether the currently saved cookie session is authenticated on X.com
    credentials = load_x_credentials()
    active_cookie_file = credentials.get("active_cookie_file", "")

    if not active_cookie_file:
        # Check default account file in cookies/
        default_file = os.path.join(cookie_manager.get_cookies_directory_path(), "account_default.json")
        if os.path.exists(default_file):
            active_cookie_file = default_file

    if not active_cookie_file or not os.path.exists(active_cookie_file):
        credentials["is_authenticated"] = False
        save_x_credentials(credentials)
        return {
            "is_authenticated": False,
            "detected_handle": "",
            "detected_display_name": "",
            "error": "No saved cookie file found to verify."
        }

    verification = await cookie_manager.verify_cookie_session_authenticity(active_cookie_file)
    is_auth = verification.get("is_authenticated", False)
    handle = verification.get("detected_handle", "")
    display_name = verification.get("detected_display_name", "")

    credentials["is_authenticated"] = is_auth
    if is_auth:
        credentials["detected_handle"] = handle or credentials.get("detected_handle", "")
        credentials["detected_display_name"] = display_name or credentials.get("detected_display_name", "")
        credentials["last_verified_at"] = datetime.datetime.now().isoformat()
    save_x_credentials(credentials)

    return {
        "is_authenticated": is_auth,
        "detected_handle": credentials.get("detected_handle", ""),
        "detected_display_name": credentials.get("detected_display_name", ""),
        "last_verified_at": credentials.get("last_verified_at", ""),
        "cookie_file": active_cookie_file
    }
