import sqlite3
import os
import re
import json
import hashlib
from datetime import datetime, timedelta
import numpy as np

# We store the SQLite database file in the backend directory so it persists locally
BACKEND_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
DATABASE_FILE_PATH = os.path.join(BACKEND_DIRECTORY, "intelligence_records.db")

# We locate the project root directory where the .env configuration file lives
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.dirname(BACKEND_DIRECTORY))
ENV_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, ".env")

def sanitize_vllm_base_url(raw_endpoint_url_string):
    # We clean up the URL to ensure it points to the OpenAI-compatible /v1 endpoint
    cleaned_url_string = str(raw_endpoint_url_string).strip()

    # Remove trailing slashes first
    while cleaned_url_string.endswith("/"):
        cleaned_url_string = cleaned_url_string[:-1].strip()

    # If the user pasted the models list endpoint, strip /models
    if cleaned_url_string.endswith("/models"):
        cleaned_url_string = cleaned_url_string[:-7].strip()
        while cleaned_url_string.endswith("/"):
            cleaned_url_string = cleaned_url_string[:-1].strip()

    # Ensure the URL ends with /v1 as expected by OpenAI client
    if not cleaned_url_string.endswith("/v1"):
        cleaned_url_string = cleaned_url_string + "/v1"

    return cleaned_url_string

def sync_settings_to_env_file(settings_dictionary):
    # We map application setting keys to the environment variable names used in .env
    environment_variable_key_mapping = {
        "vllm_base_url": "VLLM_BASE_URL",
        "vllm_api_key": "VLLM_API_KEY",
        "llm_model_name": "LLM_MODEL",
        "headless_mode": "HEADLESS",
        "use_real_chrome": "USE_REAL_CHROME",
        "x_cookie_file_path": "X_COOKIE_FILE_PATH",
        "ask_for_login_enabled": "ASK_FOR_LOGIN_ENABLED",
        "use_proxy": "USE_PROXY",
        "proxy_server": "PROXY_SERVER",
        "proxy_bypass": "PROXY_BYPASS"
    }

    environment_updates_dictionary = {}
    for database_key_name, environment_variable_name in environment_variable_key_mapping.items():
        if database_key_name in settings_dictionary and settings_dictionary[database_key_name] is not None:
            cleaned_setting_value = str(settings_dictionary[database_key_name]).strip()
            if database_key_name == "vllm_base_url":
                cleaned_setting_value = sanitize_vllm_base_url(cleaned_setting_value)
            environment_updates_dictionary[environment_variable_name] = cleaned_setting_value

    if len(environment_updates_dictionary) == 0:
        return

    # Step 1: Update os.environ immediately so current process sees changes
    for env_var_name, updated_value in environment_updates_dictionary.items():
        os.environ[env_var_name] = updated_value

    # Step 2: Read existing lines in .env file
    existing_lines_in_env_file = []
    if os.path.exists(ENV_FILE_PATH):
        with open(ENV_FILE_PATH, "r", encoding="utf-8") as env_file_pointer:
            existing_lines_in_env_file = env_file_pointer.readlines()

    updated_lines_for_env_file = []
    keys_already_updated_set = set()

    for line_text in existing_lines_in_env_file:
        stripped_line = line_text.strip()
        matched_env_variable = None

        for env_var_name in environment_updates_dictionary:
            prefix_check = env_var_name + "="
            if stripped_line.startswith(prefix_check) or stripped_line == env_var_name:
                matched_env_variable = env_var_name
                break

        if matched_env_variable is not None:
            new_line_content = matched_env_variable + "=" + environment_updates_dictionary[matched_env_variable] + "\n"
            updated_lines_for_env_file.append(new_line_content)
            keys_already_updated_set.add(matched_env_variable)
        else:
            updated_lines_for_env_file.append(line_text)

    # Step 3: Append any variables that were not originally present in .env
    for env_var_name, updated_value in environment_updates_dictionary.items():
        if env_var_name not in keys_already_updated_set:
            new_line_content = env_var_name + "=" + updated_value + "\n"
            updated_lines_for_env_file.append(new_line_content)

    # Step 4: Write back to .env file on disk
    with open(ENV_FILE_PATH, "w", encoding="utf-8") as env_file_pointer:
        env_file_pointer.writelines(updated_lines_for_env_file)

    # Step 5: Update trends.py module variables if it has been imported
    try:
        import sys
        if "trends" in sys.modules:
            trends_module = sys.modules["trends"]
            if "VLLM_BASE_URL" in environment_updates_dictionary:
                trends_module.vllm_base_url_string = environment_updates_dictionary["VLLM_BASE_URL"]
            if "VLLM_API_KEY" in environment_updates_dictionary:
                trends_module.vllm_api_key_string = environment_updates_dictionary["VLLM_API_KEY"]
            if "LLM_MODEL" in environment_updates_dictionary:
                trends_module.llm_model_name_string = environment_updates_dictionary["LLM_MODEL"]
            if "HEADLESS" in environment_updates_dictionary:
                trends_module.is_headless_mode_enabled = (environment_updates_dictionary["HEADLESS"] == "true")
            if "USE_REAL_CHROME" in environment_updates_dictionary:
                trends_module.is_real_chrome_enabled = (environment_updates_dictionary["USE_REAL_CHROME"] != "false")
    except Exception as module_error:
        print("Notice: Could not update trends module variables:", module_error)

def get_database_connection():
    # We set detect_types and autocommit handling cleanly
    connection = sqlite3.connect(DATABASE_FILE_PATH)
    connection.row_factory = sqlite3.Row
    return connection

def initialize_database():
    # Load .env into os.environ if .env file exists so database picks up current settings
    if os.path.exists(ENV_FILE_PATH):
        try:
            from dotenv import load_dotenv
            load_dotenv(ENV_FILE_PATH, override=True)
        except Exception:
            pass

    connection = get_database_connection()
    cursor = connection.cursor()

    # Create the table for storing runs if it does not already exist
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pipeline_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            country_name TEXT NOT NULL,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            status TEXT NOT NULL DEFAULT 'running',
            error_message TEXT,
            raw_sources_json TEXT,
            keywords_json TEXT,
            log_output_text TEXT,
            run_type TEXT DEFAULT 'incremental',
            category_profile TEXT DEFAULT 'defence'
        )
    """)

    # Migration check: Ensure the run_type and category_profile columns exist for existing databases
    cursor.execute("PRAGMA table_info(pipeline_runs)")
    existing_pipeline_columns = cursor.fetchall()
    has_run_type_column = False
    has_category_profile_column = False
    for single_column_record in existing_pipeline_columns:
        if single_column_record["name"] == "run_type":
            has_run_type_column = True
        elif single_column_record["name"] == "category_profile":
            has_category_profile_column = True

    # If this is an existing database created before run_type was introduced, add it now
    if not has_run_type_column:
        cursor.execute("ALTER TABLE pipeline_runs ADD COLUMN run_type TEXT DEFAULT 'incremental'")

    # If this is an existing database created before category_profile was introduced, add it now
    if not has_category_profile_column:
        cursor.execute("ALTER TABLE pipeline_runs ADD COLUMN category_profile TEXT DEFAULT 'defence'")

    # Create the table for storing configurable user settings
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS application_settings (
            setting_key TEXT PRIMARY KEY,
            setting_value TEXT NOT NULL
        )
    """)

    # Default settings to seed if the table is empty
    default_settings_list = [
        ("vllm_base_url", os.getenv("VLLM_BASE_URL", "http://10.13.11.75:8000/v1")),
        ("vllm_api_key", os.getenv("VLLM_API_KEY", "EMPTY")),
        ("llm_model_name", os.getenv("LLM_MODEL", "qwen3-14b")),
        ("llm_maximum_tokens", "8192"),
        ("llm_timeout_seconds", "180"),
        ("headless_mode", os.getenv("HEADLESS", "true")),
        ("use_real_chrome", os.getenv("USE_REAL_CHROME", "true")),
        ("maximum_tweets_per_trend", "20"),
        ("maximum_scroll_rounds", "12"),
        ("number_of_trends_to_mine", "6"),
        ("pipeline_schedule_interval_minutes", "30"),
        ("pipeline_schedule_countries", "Worldwide"),
        ("pipeline_schedule_quiet_hours_enabled", "false"),
        ("pipeline_schedule_quiet_hours_start", "01:00"),
        ("pipeline_schedule_quiet_hours_end", "06:00"),
        ("x_cookie_file_path", os.getenv("X_COOKIE_FILE_PATH", "cookies/account_default.json")),
        ("ask_for_login_enabled", os.getenv("ASK_FOR_LOGIN_ENABLED", "false")),
        ("use_proxy", os.getenv("USE_PROXY", "false")),
        ("proxy_server", os.getenv("PROXY_SERVER", "socks5://127.0.0.1:40000")),
        ("proxy_bypass", os.getenv("PROXY_BYPASS", "localhost,127.0.0.1,10.*,192.168.*")),
        ("active_category_profile", "defence")
    ]

    for setting_tuple in default_settings_list:
        key_name = setting_tuple[0]
        default_value = setting_tuple[1]

        # Check if the key already exists before inserting
        cursor.execute(
            "SELECT setting_value FROM application_settings WHERE setting_key = ?",
            (key_name,)
        )
        existing_row = cursor.fetchone()
        if existing_row is None:
            cursor.execute(
                "INSERT INTO application_settings (setting_key, setting_value) VALUES (?, ?)",
                (key_name, default_value)
            )

    # Clean up any interrupted runs left in 'running' state from previous crashes or restarts
    cursor.execute("SELECT id, started_at, keywords_json FROM pipeline_runs WHERE status = 'running'")
    interrupted_runs_list = cursor.fetchall()
    for interrupted_run in interrupted_runs_list:
        run_id_val = interrupted_run["id"]
        started_at_val = interrupted_run["started_at"]
        keywords_val = interrupted_run["keywords_json"]

        # If keywords were already generated, use their generation timestamp as finish time
        finish_time_to_use = None
        if keywords_val:
            try:
                parsed_kw = json.loads(keywords_val)
                if isinstance(parsed_kw, dict) and parsed_kw.get("generated_at"):
                    finish_time_to_use = str(parsed_kw["generated_at"]).strip()
            except Exception:
                finish_time_to_use = None

        # If not available, cap the finish time at started_at + 2 minutes to prevent multi-hour glitches
        if not finish_time_to_use and started_at_val:
            try:
                started_dt_obj = datetime.fromisoformat(started_at_val)
                finish_time_to_use = (started_dt_obj + timedelta(minutes=2)).isoformat()
            except Exception:
                finish_time_to_use = None

        cursor.execute("""
            UPDATE pipeline_runs
            SET status = 'cancelled', finished_at = ?, error_message = 'Interrupted by server restart'
            WHERE id = ?
        """, (finish_time_to_use, run_id_val))

    # Sanitize and repair any historically corrupted pipeline run finish timestamps (e.g. Run #12)
    # where an external maintenance script overwrote finished_at with a timestamp from a subsequent day
    cursor.execute("SELECT id, started_at, finished_at, keywords_json FROM pipeline_runs WHERE status = 'completed'")
    completed_runs_list = cursor.fetchall()
    for completed_run in completed_runs_list:
        run_id_val = completed_run["id"]
        started_at_str = completed_run["started_at"]
        finished_at_str = completed_run["finished_at"]
        kw_json_str = completed_run["keywords_json"]

        if started_at_str and finished_at_str and kw_json_str:
            try:
                start_dt = datetime.fromisoformat(started_at_str)
                finish_dt = datetime.fromisoformat(finished_at_str)
                diff_seconds = (finish_dt - start_dt).total_seconds()

                parsed_kw_obj = json.loads(kw_json_str)
                if isinstance(parsed_kw_obj, dict) and parsed_kw_obj.get("generated_at"):
                    actual_gen_at = str(parsed_kw_obj["generated_at"]).strip()
                    gen_dt = datetime.fromisoformat(actual_gen_at)
                    bump_seconds = (finish_dt - gen_dt).total_seconds()
                    # If duration exceeds 2 hours or finished_at was bumped > 15 minutes after generation
                    if diff_seconds > 7200 or bump_seconds > 900:
                        if gen_dt >= start_dt:
                            cursor.execute(
                                "UPDATE pipeline_runs SET finished_at = ? WHERE id = ?",
                                (actual_gen_at, run_id_val)
                            )
            except Exception:
                pass

    # Create table for Twitter/X handles list
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS twitter_handles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            handle TEXT NOT NULL UNIQUE,
            display_name TEXT,
            category TEXT DEFAULT 'General',
            is_active INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL,
            last_scraped_at TEXT,
            last_tweet_count INTEGER DEFAULT 0
        )
    """)

    # Create table for Twitter scrape runs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS twitter_scrape_runs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            started_at TEXT NOT NULL,
            finished_at TEXT,
            status TEXT NOT NULL DEFAULT 'running',
            total_handles INTEGER NOT NULL DEFAULT 0,
            scraped_handles INTEGER NOT NULL DEFAULT 0,
            total_tweets_found INTEGER NOT NULL DEFAULT 0,
            concurrency_level INTEGER NOT NULL DEFAULT 3,
            error_message TEXT,
            log_output_text TEXT
        )
    """)

    # Create table for individual scraped tweets with metrics
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS twitter_scraped_tweets (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            run_id INTEGER,
            handle TEXT NOT NULL,
            author_display_name TEXT,
            tweet_text TEXT NOT NULL,
            tweet_timestamp_text TEXT,
            tweet_time_iso TEXT,
            is_within_24h INTEGER NOT NULL DEFAULT 1,
            views_count INTEGER DEFAULT 0,
            likes_count INTEGER DEFAULT 0,
            reposts_count INTEGER DEFAULT 0,
            replies_count INTEGER DEFAULT 0,
            bookmarks_count INTEGER DEFAULT 0,
            tweet_url TEXT,
            scraped_at TEXT NOT NULL
        )
    """)

    # Create table for tracking persistent article history across recurring pipeline runs
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS articles_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            headline_hash TEXT UNIQUE NOT NULL,
            canonical_url TEXT,
            headline_text TEXT NOT NULL,
            source_name TEXT NOT NULL,
            first_seen_at TEXT NOT NULL,
            last_seen_at TEXT NOT NULL,
            first_run_id INTEGER,
            last_run_id INTEGER
        )
    """)
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_articles_headline_hash ON articles_history(headline_hash)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_articles_last_seen ON articles_history(last_seen_at)")

    # Create table for caching 384-dimensional dense semantic embedding vectors
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS headline_embeddings_cache (
            headline_hash TEXT PRIMARY KEY,
            embedding_blob BLOB NOT NULL,
            created_at TEXT NOT NULL
        )
    """)

    # Create table for caching synthesized topic records by cluster fingerprint
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS synthesized_topics_cache (
            cluster_fingerprint TEXT PRIMARY KEY,
            label TEXT NOT NULL,
            category TEXT NOT NULL,
            boolean_query TEXT NOT NULL,
            terms_json TEXT NOT NULL,
            synthesized_at TEXT NOT NULL,
            run_id INTEGER
        )
    """)

    # Clean up interrupted twitter scrape runs from previous crashes/restarts
    cursor.execute("""
        UPDATE twitter_scrape_runs
        SET status = 'cancelled', error_message = 'Interrupted by server restart'
        WHERE status = 'running'
    """)

    # Seed initial handles from R3_handles.pdf if the handles table is empty
    cursor.execute("SELECT COUNT(*) AS total_count FROM twitter_handles")
    handles_count_row = cursor.fetchone()
    total_existing_handles = handles_count_row["total_count"]

    if total_existing_handles == 0:
        current_time_iso = datetime.now().isoformat()
        
        # Initial 79 handles categorized by domain
        initial_pakistan_handles = [
            "ISSIslamabad", "CISS_Islamabad", "ciss_ajk", "CISSS_Karachi", "bttn_quetta",
            "IPRI_Pak", "IRSIslamabad", "SVI_Pakistan", "CGSS_Pakistan", "for_issi",
            "ACDC_ISSI", "CPSC_ISSI", "CAMEA_ISSI", "CassThinkers", "CRSSpak",
            "SassiUniversity", "cpgs_org", "RSIL_Pak", "IPS_Pak", "SDPIPakistan",
            "PciPakChina", "JinnahInstitute", "PIDEpk"
        ]
        
        initial_global_handles = [
            "IISS_org", "RUSI_org", "ChathamHouse", "CSIS", "RANDCorporation",
            "CNASdc", "CarnegieEndow", "BrookingsInst", "CFR_org", "AtlanticCouncil",
            "StimsonCenter", "NTI_WMD", "ArmsControlNow", "BulletinAtomic", "CSBAonline",
            "BelferCenter", "TheWilsonCenter", "USIP", "SIPRIorg", "SWP_Berlin",
            "gmfus", "CrisisGroup", "ecfr", "EU_ISS", "IFRI_",
            "PISM_Poland", "ASPI_ICPC", "LowyInstitute", "AsiaPolicy", "IISS_Asia"
        ]
        
        initial_india_handles = [
            "IDSAIndia", "orfonline", "VIFIndia", "OfficialCLAWSIN", "CENJOWS",
            "USIofIndia", "CAPS_INDIA", "nmfindia", "TakshashilaInst", "CarnegieIndia",
            "delhipolicygrp", "GatewayHouseIND", "indiafoundation", "ICWA_NewDelhi", "IPCS_org",
            "ics_delhi", "CCCS_India", "C3SIndia", "NIAS_Institute", "Synergia_Fdn",
            "RIS_NewDelhi", "namstcentre", "SAAG_org", "CSDR_India", "CSEP_Org",
            "ChintanResearch"
        ]

        for handle_name in initial_pakistan_handles:
            cursor.execute("""
                INSERT INTO twitter_handles (handle, display_name, category, is_active, created_at)
                VALUES (?, ?, 'Pakistan', 1, ?)
            """, (handle_name, handle_name, current_time_iso))

        for handle_name in initial_global_handles:
            cursor.execute("""
                INSERT INTO twitter_handles (handle, display_name, category, is_active, created_at)
                VALUES (?, ?, 'Global Think Tanks', 1, ?)
            """, (handle_name, handle_name, current_time_iso))

        for handle_name in initial_india_handles:
            cursor.execute("""
                INSERT INTO twitter_handles (handle, display_name, category, is_active, created_at)
                VALUES (?, ?, 'India Think Tanks', 1, ?)
            """, (handle_name, handle_name, current_time_iso))

    connection.commit()
    connection.close()

def mark_active_runs_cancelled(reason="Cancelled by user"):
    # Cancels any runs currently marked as running.
    # If a run was started hours or days ago (e.g. left orphaned overnight),
    # we avoid stamping the current moment as its finish time to prevent 19-hour duration glitches.
    connection = get_database_connection()
    cursor = connection.cursor()
    current_time_now = datetime.now()

    cursor.execute("SELECT id, started_at, keywords_json FROM pipeline_runs WHERE status = 'running'")
    running_rows_list = cursor.fetchall()

    for running_row in running_rows_list:
        row_identifier = running_row["id"]
        started_at_string = running_row["started_at"]
        keywords_json_string = running_row["keywords_json"]

        # Check if keywords were already generated before the cancellation occurred
        finish_timestamp_to_set = None
        if keywords_json_string:
            try:
                parsed_keywords_data = json.loads(keywords_json_string)
                if isinstance(parsed_keywords_data, dict) and parsed_keywords_data.get("generated_at"):
                    finish_timestamp_to_set = str(parsed_keywords_data["generated_at"]).strip()
            except Exception:
                finish_timestamp_to_set = None

        if not finish_timestamp_to_set and started_at_string:
            try:
                started_datetime_obj = datetime.fromisoformat(started_at_string)
                elapsed_seconds_count = (current_time_now - started_datetime_obj).total_seconds()
                # If the run started more than 2 hours ago, cap the finish duration at started_at + 2 minutes
                if elapsed_seconds_count > 7200:
                    finish_timestamp_to_set = (started_datetime_obj + timedelta(minutes=2)).isoformat()
                else:
                    finish_timestamp_to_set = current_time_now.isoformat()
            except Exception:
                finish_timestamp_to_set = current_time_now.isoformat()

        cursor.execute("""
            UPDATE pipeline_runs
            SET status = 'cancelled', finished_at = ?, error_message = ?
            WHERE id = ?
        """, (finish_timestamp_to_set, reason, row_identifier))

    connection.commit()
    connection.close()

def get_all_settings():
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT setting_key, setting_value FROM application_settings")
    rows = cursor.fetchall()
    
    settings_dictionary = {}
    for row in rows:
        settings_dictionary[row["setting_key"]] = row["setting_value"]
        
    connection.close()
    return settings_dictionary

def update_setting_value(setting_key, setting_value):
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("""
        INSERT INTO application_settings (setting_key, setting_value)
        VALUES (?, ?)
        ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value
    """, (setting_key, str(setting_value)))
    connection.commit()
    connection.close()

def create_new_pipeline_run(country_name: str, run_type_name: str = "incremental", category_profile_name: str = "defence") -> int:
    # Inserts a new run row recording the country, run type, and category profile
    connection = get_database_connection()
    cursor = connection.cursor()
    current_time_iso = datetime.now().isoformat()

    cursor.execute("""
        INSERT INTO pipeline_runs (country_name, started_at, status, run_type, category_profile)
        VALUES (?, ?, 'running', ?, ?)
    """, (country_name, current_time_iso, run_type_name, category_profile_name))

    run_identifier = cursor.lastrowid
    connection.commit()
    connection.close()
    return run_identifier

def update_pipeline_run_status(run_identifier, status_name, error_message=None):
    connection = get_database_connection()
    cursor = connection.cursor()
    finished_time_iso = datetime.now().isoformat()
    
    cursor.execute("""
        UPDATE pipeline_runs
        SET status = ?, finished_at = ?, error_message = ?
        WHERE id = ?
    """, (status_name, finished_time_iso, error_message, run_identifier))
    
    connection.commit()
    connection.close()

def update_pipeline_run_intelligence_data(run_identifier, raw_sources_string, keywords_string, log_output_string=None):
    # Updates only the stored raw sources and keywords data of a run without modifying its completion timestamps.
    # This prevents correlation recomputation scripts from corrupting run execution duration.
    connection = get_database_connection()
    cursor = connection.cursor()

    if log_output_string is not None:
        cursor.execute("""
            UPDATE pipeline_runs
            SET raw_sources_json = ?,
                keywords_json = ?,
                log_output_text = ?
            WHERE id = ?
        """, (raw_sources_string, keywords_string, log_output_string, run_identifier))
    else:
        cursor.execute("""
            UPDATE pipeline_runs
            SET raw_sources_json = ?,
                keywords_json = ?
            WHERE id = ?
        """, (raw_sources_string, keywords_string, run_identifier))

    connection.commit()
    connection.close()

def complete_pipeline_run_with_data(run_identifier, raw_sources_string, keywords_string, log_output_string, finished_at_iso=None):
    # Persists intelligence data and marks the run as completed while strictly preserving original timestamps
    connection = get_database_connection()
    cursor = connection.cursor()

    # Step 1: Check if this run record already has a recorded finished_at timestamp
    cursor.execute("SELECT started_at, finished_at FROM pipeline_runs WHERE id = ?", (run_identifier,))
    existing_row = cursor.fetchone()

    finished_time_iso = None
    if finished_at_iso is not None and len(str(finished_at_iso).strip()) > 0:
        finished_time_iso = str(finished_at_iso).strip()
    elif existing_row is not None and existing_row["finished_at"]:
        # Preserve previously recorded finish timestamp so data refreshes do not corrupt run duration
        finished_time_iso = existing_row["finished_at"]
    else:
        # Check if the keywords json payload itself contains a generated_at timestamp
        generated_at_from_keywords = None
        if keywords_string:
            try:
                parsed_keywords_object = json.loads(keywords_string)
                if isinstance(parsed_keywords_object, dict) and parsed_keywords_object.get("generated_at"):
                    generated_at_from_keywords = str(parsed_keywords_object["generated_at"]).strip()
            except Exception:
                generated_at_from_keywords = None

        if generated_at_from_keywords is not None and len(generated_at_from_keywords) > 0:
            finished_time_iso = generated_at_from_keywords
        else:
            finished_time_iso = datetime.now().isoformat()

    cursor.execute("""
        UPDATE pipeline_runs
        SET status = 'completed',
            finished_at = ?,
            raw_sources_json = ?,
            keywords_json = ?,
            log_output_text = ?
        WHERE id = ?
    """, (finished_time_iso, raw_sources_string, keywords_string, log_output_string, run_identifier))

    connection.commit()
    connection.close()

def get_all_pipeline_runs(category_profile_name=None):
    # Returns historical pipeline runs ordered newest to oldest, optionally filtered by category
    connection = get_database_connection()
    cursor = connection.cursor()

    if category_profile_name:
        cursor.execute("""
            SELECT id, country_name, started_at, finished_at, status, error_message, run_type, category_profile
            FROM pipeline_runs
            WHERE category_profile = ?
            ORDER BY id DESC
        """, (str(category_profile_name).strip().lower(),))
    else:
        cursor.execute("""
            SELECT id, country_name, started_at, finished_at, status, error_message, run_type, category_profile
            FROM pipeline_runs
            ORDER BY id DESC
        """)

    rows = cursor.fetchall()
    
    runs_list = []
    for row in rows:
        run_type_value = "incremental"
        if "run_type" in row.keys() and row["run_type"]:
            run_type_value = row["run_type"]

        category_profile_value = "defence"
        if "category_profile" in row.keys() and row["category_profile"]:
            category_profile_value = row["category_profile"]

        runs_list.append({
            "id": row["id"],
            "country_name": row["country_name"],
            "started_at": row["started_at"],
            "finished_at": row["finished_at"],
            "status": row["status"],
            "error_message": row["error_message"],
            "run_type": run_type_value,
            "category_profile": category_profile_value
        })
        
    connection.close()
    return runs_list

def get_pipeline_run_details(run_identifier):
    # Retrieves full stored intelligence run details including run_type and category_profile
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("SELECT * FROM pipeline_runs WHERE id = ?", (run_identifier,))
    row = cursor.fetchone()
    connection.close()
    
    if row is None:
        return None

    run_type_value = "incremental"
    if "run_type" in row.keys() and row["run_type"]:
        run_type_value = row["run_type"]

    category_profile_value = "defence"
    if "category_profile" in row.keys() and row["category_profile"]:
        category_profile_value = row["category_profile"]
        
    return {
        "id": row["id"],
        "country_name": row["country_name"],
        "started_at": row["started_at"],
        "finished_at": row["finished_at"],
        "status": row["status"],
        "error_message": row["error_message"],
        "raw_sources_json": row["raw_sources_json"],
        "keywords_json": row["keywords_json"],
        "log_output_text": row["log_output_text"],
        "run_type": run_type_value,
        "category_profile": category_profile_value
    }

def delete_pipeline_run_by_id(run_identifier):
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM pipeline_runs WHERE id = ?", (run_identifier,))
    connection.commit()
    connection.close()

def update_run_keywords_data(run_identifier, new_keywords_json_string):
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("""
        UPDATE pipeline_runs
        SET keywords_json = ?
        WHERE id = ?
    """, (new_keywords_json_string, run_identifier))
    connection.commit()
    connection.close()

def clear_all_pipeline_runs():
    # Deletes all recorded pipeline runs from the SQLite database table
    # and resets the autoincrement sequence so new runs start counting from 1
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM pipeline_runs")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name = 'pipeline_runs'")
    connection.commit()
    connection.close()

def clear_all_pipeline_caches():
    # Clears incremental headline embeddings, articles history, and synthesized topics
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM articles_history")
    cursor.execute("DELETE FROM headline_embeddings_cache")
    cursor.execute("DELETE FROM synthesized_topics_cache")
    connection.commit()
    connection.close()



# ==============================================================================
# TWITTER / X HANDLES & SCRAPED TWEETS DATABASE FUNCTIONS
# ==============================================================================

def get_all_twitter_handles():
    # Return all configured handles ordered alphabetically by handle name
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, handle, display_name, category, is_active, created_at, last_scraped_at, last_tweet_count
        FROM twitter_handles
        ORDER BY category ASC, handle ASC
    """)
    rows = cursor.fetchall()

    handles_list = []
    for row in rows:
        handles_list.append({
            "id": row["id"],
            "handle": row["handle"],
            "display_name": row["display_name"] if row["display_name"] else row["handle"],
            "category": row["category"],
            "is_active": bool(row["is_active"]),
            "created_at": row["created_at"],
            "last_scraped_at": row["last_scraped_at"],
            "last_tweet_count": row["last_tweet_count"]
        })

    connection.close()
    return handles_list


def add_twitter_handle(handle_string, display_name_string="", category_string="General"):
    # Strip any leading '@' or whitespace so handles are stored consistently
    clean_handle = handle_string.strip().lstrip("@")
    if not display_name_string:
        clean_display_name = clean_handle
    else:
        clean_display_name = display_name_string.strip()

    connection = get_database_connection()
    cursor = connection.cursor()
    current_time_iso = datetime.now().isoformat()

    cursor.execute("""
        INSERT INTO twitter_handles (handle, display_name, category, is_active, created_at)
        VALUES (?, ?, ?, 1, ?)
        ON CONFLICT(handle) DO UPDATE SET
            display_name = excluded.display_name,
            category = excluded.category,
            is_active = 1
    """, (clean_handle, clean_display_name, category_string.strip(), current_time_iso))

    inserted_handle_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return inserted_handle_id


def update_twitter_handle(handle_identifier, display_name_string, category_string, is_active_boolean):
    connection = get_database_connection()
    cursor = connection.cursor()

    active_integer_value = 1 if is_active_boolean else 0
    cursor.execute("""
        UPDATE twitter_handles
        SET display_name = ?, category = ?, is_active = ?
        WHERE id = ?
    """, (display_name_string.strip(), category_string.strip(), active_integer_value, handle_identifier))

    connection.commit()
    connection.close()


def delete_twitter_handle(handle_identifier):
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM twitter_handles WHERE id = ?", (handle_identifier,))
    connection.commit()
    connection.close()


def create_twitter_scrape_run(total_handles_count, concurrency_level_count=3):
    connection = get_database_connection()
    cursor = connection.cursor()
    current_time_iso = datetime.now().isoformat()

    cursor.execute("""
        INSERT INTO twitter_scrape_runs (
            started_at, status, total_handles, scraped_handles, total_tweets_found, concurrency_level
        ) VALUES (?, 'running', ?, 0, 0, ?)
    """, (current_time_iso, total_handles_count, concurrency_level_count))

    scrape_run_id = cursor.lastrowid
    connection.commit()
    connection.close()
    return scrape_run_id


def update_twitter_scrape_run_progress(scrape_run_id, scraped_handles_count, total_tweets_count):
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("""
        UPDATE twitter_scrape_runs
        SET scraped_handles = ?, total_tweets_found = ?
        WHERE id = ?
    """, (scraped_handles_count, total_tweets_count, scrape_run_id))
    connection.commit()
    connection.close()


def complete_twitter_scrape_run(scrape_run_id, status_name="completed", error_message=None, log_output_string=""):
    connection = get_database_connection()
    cursor = connection.cursor()
    finished_time_iso = datetime.now().isoformat()

    cursor.execute("""
        UPDATE twitter_scrape_runs
        SET status = ?, finished_at = ?, error_message = ?, log_output_text = ?
        WHERE id = ?
    """, (status_name, finished_time_iso, error_message, log_output_string, scrape_run_id))

    connection.commit()
    connection.close()


def get_latest_twitter_scrape_run():
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT id, started_at, finished_at, status, total_handles, scraped_handles, total_tweets_found, concurrency_level, error_message
        FROM twitter_scrape_runs
        ORDER BY id DESC
        LIMIT 1
    """)
    row = cursor.fetchone()
    connection.close()

    if row is None:
        return None

    return {
        "id": row["id"],
        "started_at": row["started_at"],
        "finished_at": row["finished_at"],
        "status": row["status"],
        "total_handles": row["total_handles"],
        "scraped_handles": row["scraped_handles"],
        "total_tweets_found": row["total_tweets_found"],
        "concurrency_level": row["concurrency_level"],
        "error_message": row["error_message"]
    }


def insert_scraped_tweet(tweet_data_dictionary):
    connection = get_database_connection()
    cursor = connection.cursor()
    current_time_iso = datetime.now().isoformat()

    # Extract all tweet fields explicitly
    run_identifier = tweet_data_dictionary.get("run_id")
    handle_string = tweet_data_dictionary.get("handle", "").lstrip("@")
    author_name_string = tweet_data_dictionary.get("author_display_name", "")
    body_text_string = tweet_data_dictionary.get("tweet_text", "")
    timestamp_text_string = tweet_data_dictionary.get("tweet_timestamp_text", "")
    time_iso_string = tweet_data_dictionary.get("tweet_time_iso", current_time_iso)
    is_within_24h_int = 1 if tweet_data_dictionary.get("is_within_24h", True) else 0
    views_int = int(tweet_data_dictionary.get("views_count", 0))
    likes_int = int(tweet_data_dictionary.get("likes_count", 0))
    reposts_int = int(tweet_data_dictionary.get("reposts_count", 0))
    replies_int = int(tweet_data_dictionary.get("replies_count", 0))
    bookmarks_int = int(tweet_data_dictionary.get("bookmarks_count", 0))
    url_string = tweet_data_dictionary.get("tweet_url", "")

    # Prevent saving duplicate tweets for the same handle and text content
    cursor.execute("""
        SELECT id FROM twitter_scraped_tweets
        WHERE handle = ? AND tweet_text = ?
        LIMIT 1
    """, (handle_string, body_text_string))
    existing_tweet_row = cursor.fetchone()

    if existing_tweet_row is None:
        cursor.execute("""
            INSERT INTO twitter_scraped_tweets (
                run_id, handle, author_display_name, tweet_text, tweet_timestamp_text,
                tweet_time_iso, is_within_24h, views_count, likes_count,
                reposts_count, replies_count, bookmarks_count, tweet_url, scraped_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            run_identifier, handle_string, author_name_string, body_text_string, timestamp_text_string,
            time_iso_string, is_within_24h_int, views_int, likes_int,
            reposts_int, replies_int, bookmarks_int, url_string, current_time_iso
        ))
    else:
        # Gracefully refresh engagement metrics and 24h classification when re-scraping
        existing_tweet_id = existing_tweet_row["id"]
        cursor.execute("""
            UPDATE twitter_scraped_tweets
            SET run_id = ?,
                author_display_name = ?,
                tweet_timestamp_text = ?,
                is_within_24h = ?,
                views_count = ?,
                likes_count = ?,
                reposts_count = ?,
                replies_count = ?,
                bookmarks_count = ?,
                scraped_at = ?
            WHERE id = ?
        """, (
            run_identifier, author_name_string, timestamp_text_string,
            is_within_24h_int, views_int, likes_int,
            reposts_int, replies_int, bookmarks_int, current_time_iso,
            existing_tweet_id
        ))

    # Update handle metadata with latest scraping timestamp
    cursor.execute("""
        UPDATE twitter_handles
        SET last_scraped_at = ?
        WHERE handle = ?
    """, (current_time_iso, handle_string))

    connection.commit()
    connection.close()


def update_handle_last_tweet_count(handle_string, tweets_count):
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("""
        UPDATE twitter_handles
        SET last_tweet_count = ?
        WHERE handle = ?
    """, (tweets_count, handle_string.lstrip("@")))
    connection.commit()
    connection.close()


def get_all_scraped_tweets(handle_filter_string=None, category_filter_string=None, within_24h_only_boolean=False, sort_by_string="views", search_query_string=""):
    connection = get_database_connection()
    cursor = connection.cursor()

    query_sql = """
        SELECT 
            t.id, t.run_id, t.handle, t.author_display_name, t.tweet_text,
            t.tweet_timestamp_text, t.tweet_time_iso, t.is_within_24h,
            t.views_count, t.likes_count, t.reposts_count, t.replies_count,
            t.bookmarks_count, t.tweet_url, t.scraped_at,
            h.category AS handle_category
        FROM twitter_scraped_tweets t
        LEFT JOIN twitter_handles h ON t.handle = h.handle
        WHERE 1 = 1
    """
    query_parameters = []

    if handle_filter_string and handle_filter_string.strip():
        query_sql += " AND LOWER(t.handle) = LOWER(?)"
        query_parameters.append(handle_filter_string.strip().lstrip("@"))

    if category_filter_string and category_filter_string.strip():
        query_sql += " AND h.category = ?"
        query_parameters.append(category_filter_string.strip())

    if within_24h_only_boolean:
        query_sql += " AND t.is_within_24h = 1"

    if search_query_string and search_query_string.strip():
        query_sql += " AND (LOWER(t.tweet_text) LIKE ? OR LOWER(t.handle) LIKE ? OR LOWER(t.author_display_name) LIKE ?)"
        wildcard_search = f"%{search_query_string.strip().lower()}%"
        query_parameters.append(wildcard_search)
        query_parameters.append(wildcard_search)
        query_parameters.append(wildcard_search)

    # Apply sorting
    if sort_by_string == "likes":
        query_sql += " ORDER BY t.likes_count DESC, t.id DESC"
    elif sort_by_string == "views":
        query_sql += " ORDER BY t.views_count DESC, t.id DESC"
    elif sort_by_string == "reposts":
        query_sql += " ORDER BY t.reposts_count DESC, t.id DESC"
    elif sort_by_string == "replies":
        query_sql += " ORDER BY t.replies_count DESC, t.id DESC"
    else:
        # Default order by newest scraped ID first
        query_sql += " ORDER BY t.id DESC"

    cursor.execute(query_sql, query_parameters)
    rows = cursor.fetchall()

    tweets_list = []
    for row in rows:
        tweets_list.append({
            "id": row["id"],
            "run_id": row["run_id"],
            "handle": row["handle"],
            "author_display_name": row["author_display_name"] if row["author_display_name"] else row["handle"],
            "tweet_text": row["tweet_text"],
            "tweet_timestamp_text": row["tweet_timestamp_text"],
            "tweet_time_iso": row["tweet_time_iso"],
            "is_within_24h": bool(row["is_within_24h"]),
            "views_count": row["views_count"],
            "likes_count": row["likes_count"],
            "reposts_count": row["reposts_count"],
            "replies_count": row["replies_count"],
            "bookmarks_count": row["bookmarks_count"],
            "tweet_url": row["tweet_url"],
            "scraped_at": row["scraped_at"],
            "handle_category": row["handle_category"] if row["handle_category"] else "General"
        })

    connection.close()
    return tweets_list


def clear_all_scraped_tweets():
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("DELETE FROM twitter_scraped_tweets")
    cursor.execute("DELETE FROM twitter_scrape_runs")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name = 'twitter_scraped_tweets'")
    cursor.execute("DELETE FROM sqlite_sequence WHERE name = 'twitter_scrape_runs'")
    cursor.execute("UPDATE twitter_handles SET last_tweet_count = 0")
    connection.commit()
    connection.close()


def record_and_check_articles_history(articles_input, current_run_identifier=None, current_iso_timestamp=None, run_id=None):
    # Tracks every ingested news headline across pipeline runs to identify brand new vs repeating stories.
    # Accepts either a dictionary mapping headline -> metadata, or a list of article items.
    # Updates metadata in-place and returns a summary dictionary with counts.
    if current_run_identifier is None and run_id is not None:
        current_run_identifier = run_id

    if current_iso_timestamp is None:
        current_iso_timestamp = datetime.now().isoformat()

    connection = get_database_connection()
    cursor = connection.cursor()

    status_results_dictionary = {}
    new_articles_count = 0
    seen_articles_count = 0

    items_to_process = []
    if isinstance(articles_input, dict):
        for headline_string, meta_dictionary in articles_input.items():
            if not isinstance(meta_dictionary, dict):
                meta_dictionary = {}
            items_to_process.append({
                "headline_text": headline_string,
                "canonical_url": meta_dictionary.get("url", ""),
                "source_name": meta_dictionary.get("source_name", "News Wire"),
                "meta_ref": meta_dictionary
            })
    elif isinstance(articles_input, list):
        for article_item in articles_input:
            if isinstance(article_item, dict):
                items_to_process.append(article_item)

    for item in items_to_process:
        headline_text = str(item.get("headline_text", "")).strip()
        headline_hash = str(item.get("headline_hash", "")).strip()
        if len(headline_hash) == 0 and len(headline_text) > 0:
            clean_norm = " ".join(re.sub(r'[^a-zA-Z0-9\s]', ' ', headline_text.lower()).split())
            headline_hash = hashlib.sha256(clean_norm.encode("utf-8")).hexdigest()

        if len(headline_hash) == 0:
            continue

        canonical_url = str(item.get("canonical_url", "")).strip()
        source_name = str(item.get("source_name", "News Wire")).strip()

        cursor.execute("SELECT id, first_seen_at FROM articles_history WHERE headline_hash = ?", (headline_hash,))
        existing_row = cursor.fetchone()

        if existing_row is not None:
            first_seen_at = str(existing_row["first_seen_at"])
            cursor.execute(
                "UPDATE articles_history SET last_seen_at = ?, last_run_id = ? WHERE id = ?",
                (current_iso_timestamp, current_run_identifier, existing_row["id"])
            )
            is_new = False
            seen_articles_count = seen_articles_count + 1
        else:
            first_seen_at = current_iso_timestamp
            cursor.execute(
                """
                INSERT INTO articles_history (
                    headline_hash, canonical_url, headline_text, source_name,
                    first_seen_at, last_seen_at, first_run_id, last_run_id
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    headline_hash, canonical_url, headline_text, source_name,
                    current_iso_timestamp, current_iso_timestamp,
                    current_run_identifier, current_run_identifier
                )
            )
            is_new = True
            new_articles_count = new_articles_count + 1

        status_results_dictionary[headline_hash] = {
            "is_new": is_new,
            "first_seen_at": first_seen_at
        }

        # If a metadata reference was provided, update it in-place
        if "meta_ref" in item and isinstance(item["meta_ref"], dict):
            item["meta_ref"]["is_new"] = is_new
            item["meta_ref"]["first_seen_at"] = first_seen_at

    connection.commit()
    connection.close()

    return {
        "new_articles_count": new_articles_count,
        "seen_articles_count": seen_articles_count,
        "total_articles_count": len(items_to_process),
        "status_by_hash": status_results_dictionary
    }


def get_cached_embeddings_batch(headline_hashes_list):
    # Retrieves cached 384-dimensional dense semantic embedding vectors from SQLite for headline hashes
    if not headline_hashes_list or len(headline_hashes_list) == 0:
        return {}

    connection = get_database_connection()
    cursor = connection.cursor()

    cached_embeddings_map = {}
    batch_size = 500

    for start_index in range(0, len(headline_hashes_list), batch_size):
        batch_hashes = headline_hashes_list[start_index:start_index + batch_size]
        placeholders_string = ",".join(["?"] * len(batch_hashes))
        cursor.execute(
            f"SELECT headline_hash, embedding_blob FROM headline_embeddings_cache WHERE headline_hash IN ({placeholders_string})",
            batch_hashes
        )
        rows = cursor.fetchall()
        for row in rows:
            hash_key = str(row["headline_hash"])
            raw_blob = row["embedding_blob"]
            if raw_blob is not None:
                vector_array = np.frombuffer(raw_blob, dtype=np.float32)
                cached_embeddings_map[hash_key] = vector_array

    connection.close()
    return cached_embeddings_map


def save_cached_embeddings_batch(hash_to_embedding_map, current_iso_timestamp=None):
    # Persists newly computed 384-dimensional dense embedding vectors to SQLite
    if not hash_to_embedding_map or len(hash_to_embedding_map) == 0:
        return

    if current_iso_timestamp is None:
        current_iso_timestamp = datetime.now().isoformat()

    items_to_save = []
    if isinstance(hash_to_embedding_map, dict):
        for headline_hash, vector_array in hash_to_embedding_map.items():
            items_to_save.append((headline_hash, vector_array))
    elif isinstance(hash_to_embedding_map, list):
        for tuple_item in hash_to_embedding_map:
            if isinstance(tuple_item, (tuple, list)) and len(tuple_item) >= 2:
                items_to_save.append((tuple_item[0], tuple_item[1]))

    if len(items_to_save) == 0:
        return

    connection = get_database_connection()
    cursor = connection.cursor()

    for headline_hash, vector_array in items_to_save:
        if vector_array is None:
            continue
        vector_bytes = vector_array.astype(np.float32).tobytes()
        cursor.execute(
            """
            INSERT OR REPLACE INTO headline_embeddings_cache (headline_hash, embedding_blob, created_at)
            VALUES (?, ?, ?)
            """,
            (headline_hash, vector_bytes, current_iso_timestamp)
        )

    connection.commit()
    connection.close()


def get_cached_synthesized_topic(cluster_fingerprint):
    # Retrieves cached topic synthesis data for unchanged headline clusters
    if not cluster_fingerprint:
        return None

    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute(
        "SELECT label, category, boolean_query, terms_json FROM synthesized_topics_cache WHERE cluster_fingerprint = ?",
        (cluster_fingerprint,)
    )
    row = cursor.fetchone()
    connection.close()

    if row is None:
        return None

    try:
        parsed_terms = json.loads(row["terms_json"])
    except Exception:
        parsed_terms = []

    return {
        "label": str(row["label"]),
        "category": str(row["category"]),
        "boolean_query": str(row["boolean_query"]),
        "terms": parsed_terms
    }


def save_cached_synthesized_topic(cluster_fingerprint, label, category, boolean_query, terms_list, current_run_identifier, current_iso_timestamp):
    # Persists synthesized topic metadata for a story cluster to avoid re-prompting the LLM for unchanged news
    if not cluster_fingerprint or not label:
        return

    connection = get_database_connection()
    cursor = connection.cursor()

    terms_json_string = json.dumps(terms_list, ensure_ascii=False)
    cursor.execute(
        """
        INSERT OR REPLACE INTO synthesized_topics_cache (
            cluster_fingerprint, label, category, boolean_query, terms_json, synthesized_at, run_id
        ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (
            cluster_fingerprint,
            str(label),
            str(category),
            str(boolean_query),
            terms_json_string,
            current_iso_timestamp,
            current_run_identifier
        )
    )

    connection.commit()
    connection.close()


def get_latest_completed_run_topics(category_profile_name=None):
    # Retrieves the topic array from the most recent completed pipeline run, optionally filtered by category
    connection = get_database_connection()
    cursor = connection.cursor()

    if category_profile_name:
        cursor.execute("""
            SELECT keywords_json FROM pipeline_runs
            WHERE status = 'completed' AND keywords_json IS NOT NULL AND category_profile = ?
            ORDER BY id DESC LIMIT 1
        """, (str(category_profile_name).strip().lower(),))
    else:
        cursor.execute("""
            SELECT keywords_json FROM pipeline_runs
            WHERE status = 'completed' AND keywords_json IS NOT NULL
            ORDER BY id DESC LIMIT 1
        """)

    row = cursor.fetchone()
    connection.close()
    if row is not None and row["keywords_json"]:
        try:
            parsed_data = json.loads(row["keywords_json"])
            if isinstance(parsed_data, dict) and "topics" in parsed_data:
                return parsed_data["topics"]
            elif isinstance(parsed_data, list):
                return parsed_data
        except Exception:
            return []
    return []


def get_topics_for_run_identifier(run_identifier: int):
    # Retrieves the synthesized topic list for a specific historical pipeline run
    connection = get_database_connection()
    cursor = connection.cursor()
    cursor.execute("""
        SELECT keywords_json FROM pipeline_runs
        WHERE id = ? AND keywords_json IS NOT NULL
    """, (run_identifier,))
    row = cursor.fetchone()
    connection.close()
    if row is not None and row["keywords_json"]:
        try:
            parsed_data = json.loads(row["keywords_json"])
            if isinstance(parsed_data, dict) and "topics" in parsed_data:
                return parsed_data["topics"]
            elif isinstance(parsed_data, list):
                return parsed_data
        except Exception:
            return []
    return []




