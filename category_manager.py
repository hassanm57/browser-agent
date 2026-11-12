import os
import sys
import json
import sqlite3

# Ensure project root directory is resolvable
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.abspath(__file__))
CATEGORIES_DIRECTORY = os.path.join(PROJECT_ROOT_DIRECTORY, "categories")
REGISTRY_FILE_PATH = os.path.join(CATEGORIES_DIRECTORY, "registry.json")
DATABASE_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "app", "backend", "intelligence_records.db")

# In-memory cache for loaded category configs to avoid redundant disk reads
_loaded_category_configs_cache = {}


def get_available_categories_list():
    # Procedurally loads the list of registered categories from registry.json.
    # Each entry contains slug, display name, icon, description, and UI theme.
    if not os.path.exists(REGISTRY_FILE_PATH):
        # Fallback default registry if file is somehow missing
        return [
            {
                "slug": "defence",
                "name": "Defence & Geopolitics",
                "icon": "Shield",
                "description": "Military operations, weapons systems, foreign policy, and strategic intelligence",
                "is_default": True,
                "ui_theme": {
                    "badge": "DEFENCE INTEL",
                    "tagline": "Curating real-time defense & breaking global intelligence",
                    "accent_color": "blue"
                }
            }
        ]

    try:
        with open(REGISTRY_FILE_PATH, "r", encoding="utf-8") as registry_file:
            categories_list = json.load(registry_file)
            return categories_list
    except Exception as read_error:
        print(f"Warning: Failed to read categories registry: {read_error}")
        return []


def get_active_category_slug():
    # Procedurally retrieves the active category slug from the SQLite application_settings table.
    # If not set or if database is inaccessible, safely defaults to 'defence'.
    if not os.path.exists(DATABASE_FILE_PATH):
        return "defence"

    try:
        connection = sqlite3.connect(DATABASE_FILE_PATH)
        cursor = connection.cursor()
        cursor.execute("""
            SELECT setting_value FROM application_settings
            WHERE setting_key = 'active_category_profile'
            LIMIT 1
        """)
        row = cursor.fetchone()
        connection.close()

        if row is not None and row[0]:
            candidate_slug = str(row[0]).strip().lower()
            # Verify the slug exists in registry
            available_categories = get_available_categories_list()
            for cat in available_categories:
                if cat.get("slug") == candidate_slug:
                    return candidate_slug

        return "defence"
    except Exception:
        return "defence"


def set_active_category_slug(category_slug_string):
    # Procedurally updates the active category slug in the SQLite application_settings table.
    # Validates that the provided category slug is registered.
    clean_slug = str(category_slug_string).strip().lower()
    
    # Validate against registered categories
    available_categories = get_available_categories_list()
    is_valid_category = False
    for single_category in available_categories:
        if single_category.get("slug") == clean_slug:
            is_valid_category = True
            break

    if not is_valid_category:
        return False, f"Unknown category profile: {clean_slug}"

    if not os.path.exists(DATABASE_FILE_PATH):
        return False, "Database file does not exist"

    try:
        connection = sqlite3.connect(DATABASE_FILE_PATH)
        cursor = connection.cursor()
        cursor.execute("""
            INSERT INTO application_settings (setting_key, setting_value)
            VALUES ('active_category_profile', ?)
            ON CONFLICT(setting_key) DO UPDATE SET setting_value = excluded.setting_value
        """, (clean_slug,))
        connection.commit()
        connection.close()

        return True, f"Active category switched to '{clean_slug}' successfully"
    except Exception as db_error:
        return False, f"Failed to persist category setting: {str(db_error)}"


def load_category_configuration(category_slug=None):
    # Procedurally loads the config.json dictionary for the requested category profile.
    # If category_slug is None, uses the currently active category.
    # Falls back to 'defence' if the requested category config cannot be loaded.
    if category_slug is None:
        category_slug = get_active_category_slug()

    clean_slug = str(category_slug).strip().lower()

    if clean_slug in _loaded_category_configs_cache:
        return _loaded_category_configs_cache[clean_slug]

    category_config_path = os.path.join(CATEGORIES_DIRECTORY, clean_slug, "config.json")
    if not os.path.exists(category_config_path):
        # Fallback to defence
        category_config_path = os.path.join(CATEGORIES_DIRECTORY, "defence", "config.json")

    try:
        with open(category_config_path, "r", encoding="utf-8") as config_file:
            configuration_data = json.load(config_file)
            _loaded_category_configs_cache[clean_slug] = configuration_data
            return configuration_data
    except Exception as load_error:
        print(f"Warning: Failed to load config for category '{clean_slug}': {load_error}")
        return {}


def get_category_sources_file_path(category_slug=None):
    # Procedurally resolves the absolute file path to sources.json for the active category.
    if category_slug is None:
        category_slug = get_active_category_slug()

    clean_slug = str(category_slug).strip().lower()
    category_sources_path = os.path.join(CATEGORIES_DIRECTORY, clean_slug, "sources.json")
    if os.path.exists(category_sources_path):
        return category_sources_path

    # Fallback to root sources.json
    return os.path.join(PROJECT_ROOT_DIRECTORY, "sources.json")


def load_category_sources(category_slug=None):
    # Procedurally loads the list of sources dictionaries for the active category.
    sources_path = get_category_sources_file_path(category_slug)
    if not os.path.exists(sources_path):
        return []

    try:
        with open(sources_path, "r", encoding="utf-8") as sources_file:
            sources_data = json.load(sources_file)
            return sources_data
    except Exception as read_error:
        print(f"Warning: Failed to read sources from '{sources_path}': {read_error}")
        return []


def save_category_sources(sources_list, category_slug=None):
    # Procedurally saves the list of sources dictionaries to the appropriate category sources.json.
    if category_slug is None:
        category_slug = get_active_category_slug()
    clean_slug = str(category_slug).strip().lower()

    sources_path = get_category_sources_file_path(clean_slug)
    try:
        with open(sources_path, "w", encoding="utf-8") as sources_file:
            json.dump(sources_list, sources_file, indent=2, ensure_ascii=False)

        # For defence category, keep root sources.json synchronized for backwards compatibility
        if clean_slug == "defence":
            root_sources_path = os.path.join(PROJECT_ROOT_DIRECTORY, "sources.json")
            try:
                with open(root_sources_path, "w", encoding="utf-8") as root_file:
                    json.dump(sources_list, root_file, indent=2, ensure_ascii=False)
            except Exception:
                pass

        return True, "Sources saved successfully"
    except Exception as write_error:
        return False, f"Failed to save sources: {str(write_error)}"


def get_category_relevance_keywords(category_slug=None):
    # Retrieves the positive relevance keywords list for filtering headlines
    config = load_category_configuration(category_slug)
    return config.get("relevance_keywords", [])


def get_category_noise_keywords(category_slug=None):
    # Retrieves the negative noise keywords list for rejecting headlines
    config = load_category_configuration(category_slug)
    return config.get("noise_keywords", [])


def get_category_trusted_domains(category_slug=None):
    # Retrieves domains that bypass keyword gating
    config = load_category_configuration(category_slug)
    return config.get("trusted_domains", [])


def get_category_llm_settings(category_slug=None):
    # Retrieves LLM persona, domain directive, and topic guidelines
    config = load_category_configuration(category_slug)
    return config.get("llm_settings", {})


def get_category_query_settings(category_slug=None):
    # Retrieves query extraction settings (salient nouns, action words, fallback query)
    config = load_category_configuration(category_slug)
    return config.get("query_settings", {})


def get_category_google_news_queries(category_slug=None):
    # Retrieves Google News RSS search queries
    config = load_category_configuration(category_slug)
    return config.get("google_news_queries", [])
