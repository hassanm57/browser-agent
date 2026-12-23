import os
import sys
import json
import re
import asyncio

if sys.platform == "win32":
    # On Windows, asyncio.create_subprocess_exec (used by browser-use to launch Chrome)
    # requires WindowsProactorEventLoopPolicy. SelectorEventLoop does not support subprocesses
    # and raises NotImplementedError.
    try:
        asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())
    except Exception:
        pass

import time
import requests
import urllib.parse
from datetime import datetime
from typing import List, Dict, Any, Optional
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel

# We ensure project root is in sys.path so we can import modules cleanly
PROJECT_ROOT_DIRECTORY = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if PROJECT_ROOT_DIRECTORY not in sys.path:
    sys.path.insert(0, PROJECT_ROOT_DIRECTORY)

from app.backend.database import (
    initialize_database,
    get_all_settings,
    update_setting_value,
    create_new_pipeline_run,
    update_pipeline_run_status,
    complete_pipeline_run_with_data,
    get_all_pipeline_runs,
    get_pipeline_run_details,
    get_topics_for_run_identifier,
    delete_pipeline_run_by_id,
    clear_all_pipeline_runs,
    clear_all_pipeline_caches,
    update_run_keywords_data,
    mark_active_runs_cancelled,
    get_all_twitter_handles,
    add_twitter_handle,
    update_twitter_handle,
    delete_twitter_handle,
    get_latest_twitter_scrape_run,
    get_all_scraped_tweets,
    clear_all_scraped_tweets,
    sync_settings_to_env_file,
    sanitize_vllm_base_url
)
from app.backend.twitter_handles_runner import run_parallel_twitter_handles_pipeline
import trends
from app.backend import cookie_manager
import app.backend.app_auth as app_auth

try:
    import category_manager
except ImportError:
    category_manager = None

# Initialize the SQLite tables on startup
initialize_database()
app_auth.initialize_authentication_tables()

app = FastAPI(title="Browser Agent Intelligence API", version="1.0.0")

# Enable CORS so the React frontend on Vite (localhost:5173) can talk to this backend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# File paths for configuration files
SOURCES_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "sources.json")
COUNTRIES_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "countries.json")
RAW_SOURCES_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "raw_sources.json")
KEYWORDS_FILE_PATH = os.path.join(PROJECT_ROOT_DIRECTORY, "keywords.json")

# Pydantic models for request bodies
class CategorySelectModel(BaseModel):
    category: str

class SourceModel(BaseModel):
    name: str
    category: Optional[str] = "national_regional"
    type: str = "web"
    url: str
    enabled: bool = True

class SourceToggleModel(BaseModel):
    enabled: bool

class SettingsUpdateModel(BaseModel):
    settings: Dict[str, str]

class ProxyTestRequestModel(BaseModel):
    target_url: Optional[str] = "https://www.google.com"

class KeywordsUpdateModel(BaseModel):
    keywords_data: Dict[str, Any]

class TwitterHandleCreateModel(BaseModel):
    handle: str
    display_name: Optional[str] = ""
    category: Optional[str] = "General"

class TwitterHandleUpdateModel(BaseModel):
    display_name: Optional[str] = ""
    category: Optional[str] = "General"
    is_active: bool = True

class TwitterScrapeStartRequest(BaseModel):
    handles: Optional[List[str]] = None
    concurrency_level: Optional[int] = 6

class TwitterScheduleStartRequest(BaseModel):
    interval_minutes: Optional[int] = 15
    concurrency_level: Optional[int] = 6
    handles: Optional[List[str]] = None

class CookieExportRequest(BaseModel):
    account_name: Optional[str] = "account_default"

class CookieImportRequest(BaseModel):
    account_name: str
    cookies_data: Any

class CookieSelectRequest(BaseModel):
    account_name: str

class CookieVerifyRequest(BaseModel):
    account_name: Optional[str] = None

class CookieInteractiveLoginRequest(BaseModel):
    account_name: Optional[str] = "account_default"
    timeout_seconds: Optional[int] = 180
    prefer_firefox_tab: Optional[bool] = True

class CookieTokenImportRequest(BaseModel):
    account_name: Optional[str] = "account_default"
    auth_token: str
    ct0: str

class CookieImportPathRequest(BaseModel):
    account_name: Optional[str] = "account_default"
    file_path: str

class CookieImportFileUploadRequest(BaseModel):
    account_name: Optional[str] = "account_default"
    file_name: str
    content_base64: str

class AppLoginRequest(BaseModel):
    username: str
    password: str

class AppVerifyRequest(BaseModel):
    token: str

class AppLogoutRequest(BaseModel):
    token: str

class AppRecoveryRequest(BaseModel):
    recovery_pin: str
    action: str  # "list_users" or "reset_password"
    target_username: Optional[str] = None
    new_password: Optional[str] = None

# Active WebSocket connections list to broadcast live logs to the UI
active_websocket_connections: List[WebSocket] = []

async def broadcast_websocket_message(message_dictionary: Dict[str, Any]):
    # We iterate over all connected websockets and send the JSON message
    disconnected_connections = []
    for connection in active_websocket_connections:
        try:
            await connection.send_text(json.dumps(message_dictionary))
        except Exception:
            disconnected_connections.append(connection)
            
    # Clean up any dead connections
    for dead_connection in disconnected_connections:
        if dead_connection in active_websocket_connections:
            active_websocket_connections.remove(dead_connection)

@app.get("/api/health")
def get_health_status():
    return {"status": "ok", "message": "Browser Agent API is active"}

# ----------------- COUNTRIES API -----------------

@app.get("/api/countries")
def get_configured_countries():
    if not os.path.exists(COUNTRIES_FILE_PATH):
        raise HTTPException(status_code=404, detail="countries.json not found")
    with open(COUNTRIES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
        countries_data = json.load(file_pointer)
    return countries_data

# ----------------- CATEGORY PROFILES API -----------------

@app.get("/api/categories")
def list_available_categories():
    # Returns the list of all registered category profiles with active indicator
    if category_manager is None:
        return {"active_category": "defence", "categories": []}
    categories_list = category_manager.get_available_categories_list()
    active_slug = category_manager.get_active_category_slug()
    for cat_item in categories_list:
        cat_item["is_active"] = (cat_item.get("slug") == active_slug)
    return {
        "active_category": active_slug,
        "categories": categories_list
    }

@app.get("/api/categories/active")
def get_current_active_category():
    # Returns details and full configuration for the currently active category profile
    if category_manager is None:
        return {"active_category": "defence", "config": {}}
    active_slug = category_manager.get_active_category_slug()
    category_config = category_manager.load_category_configuration(active_slug)
    return {
        "active_category": active_slug,
        "config": category_config
    }

@app.post("/api/categories/active")
def set_current_active_category(category_data: CategorySelectModel):
    # Procedurally switches the active category profile in database application_settings
    if category_manager is None:
        raise HTTPException(status_code=500, detail="Category manager unavailable")
    success_bool, message_text = category_manager.set_active_category_slug(category_data.category)
    if not success_bool:
        raise HTTPException(status_code=400, detail=message_text)
    active_slug = category_manager.get_active_category_slug()
    return {
        "message": message_text,
        "active_category": active_slug
    }

@app.get("/api/categories/{category_slug}")
def get_specific_category_profile(category_slug: str):
    # Returns metadata, active status, source stats, and configuration for a specific category
    if category_manager is None:
        raise HTTPException(status_code=500, detail="Category manager unavailable")

    clean_slug = str(category_slug).strip().lower()
    available_categories = category_manager.get_available_categories_list()
    target_category_metadata = None
    for single_cat in available_categories:
        if single_cat.get("slug") == clean_slug:
            target_category_metadata = single_cat
            break

    if target_category_metadata is None:
        raise HTTPException(status_code=404, detail=f"Category profile '{clean_slug}' not found")

    active_slug = category_manager.get_active_category_slug()
    category_config = category_manager.load_category_configuration(clean_slug)
    category_sources = category_manager.load_category_sources(clean_slug)

    enabled_sources_count = 0
    for single_source in category_sources:
        if single_source.get("enabled", True):
            enabled_sources_count = enabled_sources_count + 1

    all_runs = get_all_pipeline_runs(category_profile_name=clean_slug)

    return {
        "slug": clean_slug,
        "name": target_category_metadata.get("name", clean_slug.capitalize()),
        "description": target_category_metadata.get("description", ""),
        "icon": target_category_metadata.get("icon", "Folder"),
        "ui_theme": target_category_metadata.get("ui_theme", {}),
        "is_default": target_category_metadata.get("is_default", False),
        "is_active": (clean_slug == active_slug),
        "total_sources": len(category_sources),
        "enabled_sources": enabled_sources_count,
        "total_runs": len(all_runs),
        "config": category_config
    }

@app.get("/api/categories/{category_slug}/sources")
def get_specific_category_sources(category_slug: str):
    # Direct endpoint to retrieve sources list for a specific category profile
    if category_manager is None:
        raise HTTPException(status_code=500, detail="Category manager unavailable")
    clean_slug = str(category_slug).strip().lower()
    return category_manager.load_category_sources(clean_slug)

@app.get("/api/categories/{category_slug}/config")
def get_specific_category_configuration(category_slug: str):
    # Direct endpoint to retrieve full configuration for a specific category profile
    if category_manager is None:
        raise HTTPException(status_code=500, detail="Category manager unavailable")
    clean_slug = str(category_slug).strip().lower()
    available_categories = category_manager.get_available_categories_list()
    is_valid = any(c.get("slug") == clean_slug for c in available_categories)
    if not is_valid:
        raise HTTPException(status_code=404, detail=f"Category profile '{clean_slug}' not found")
    return category_manager.load_category_configuration(clean_slug)

@app.get("/api/categories/{category_slug}/runs")
def get_specific_category_runs(
    category_slug: str,
    limit: Optional[int] = Query(default=None, description="Maximum number of historical runs to return"),
    run_type: Optional[str] = Query(default=None, description="Optional run type filter ('fresh' or 'incremental')")
):
    # Returns historical pipeline runs specifically executed under this category profile
    clean_slug = str(category_slug).strip().lower()
    available_categories = category_manager.get_available_categories_list()
    is_valid = any(c.get("slug") == clean_slug for c in available_categories)
    if not is_valid:
        raise HTTPException(status_code=404, detail=f"Category profile '{clean_slug}' not found")
    all_runs = get_all_pipeline_runs(category_profile_name=clean_slug)
    if run_type:
        clean_type = run_type.strip().lower()
        all_runs = [r for r in all_runs if r.get("run_type", "").lower() == clean_type]
    if limit is not None and limit > 0:
        all_runs = all_runs[:limit]
    return all_runs

@app.get("/api/categories/{category_slug}/latest")
def get_specific_category_latest_results(category_slug: str):
    # Returns the most recent run intelligence record and synthesized outputs for this category
    clean_slug = str(category_slug).strip().lower()
    available_categories = category_manager.get_available_categories_list()
    is_valid = any(c.get("slug") == clean_slug for c in available_categories)
    if not is_valid:
        raise HTTPException(status_code=404, detail=f"Category profile '{clean_slug}' not found")
    return get_latest_pipeline_results(category=clean_slug)

@app.get("/api/categories/{category_slug}/trends")
def get_specific_category_trends(
    category_slug: str,
    limit: int = Query(default=10, ge=1, le=100, description="Number of top trends to return"),
    source: Optional[str] = Query(default=None, description="Filter top trends by source outlet name"),
    search: Optional[str] = Query(default=None, description="Filter top trends containing keyword"),
    q: Optional[str] = Query(default=None, description="Alias for search query"),
    format: str = Query(default="json", description="Output format: 'json' or 'csv'")
):
    # Returns top trends specifically curated for this category
    clean_slug = str(category_slug).strip().lower()
    available_categories = category_manager.get_available_categories_list()
    is_valid = any(c.get("slug") == clean_slug for c in available_categories)
    if not is_valid:
        raise HTTPException(status_code=404, detail=f"Category profile '{clean_slug}' not found")
    return get_top_trends_endpoint(
        limit=limit,
        source=source,
        search=search,
        q=q,
        format=format,
        category=clean_slug
    )

@app.get("/api/categories/{category_slug}/keywords")
def get_specific_category_keywords(
    category_slug: str,
    source: Optional[str] = Query(default=None, description="Filter topics by news publisher"),
    search: Optional[str] = Query(default=None, description="Filter topics by search query"),
    q: Optional[str] = Query(default=None, description="Alias for search query"),
    tier: Optional[str] = Query(default=None, description="Filter by tier"),
    flat: bool = Query(default=False, description="If true, returns a flat list of keywords"),
    format: str = Query(default="json", description="Output format: 'json' or 'csv'"),
    max_terms: Optional[int] = Query(default=None, description="Max keyword terms per topic")
):
    # Returns synthesized topics and search terms specifically for this category
    clean_slug = str(category_slug).strip().lower()
    available_categories = category_manager.get_available_categories_list()
    is_valid = any(c.get("slug") == clean_slug for c in available_categories)
    if not is_valid:
        raise HTTPException(status_code=404, detail=f"Category profile '{clean_slug}' not found")
    return get_keywords_endpoint(
        source=source,
        search=search,
        q=q,
        tier=tier,
        category=clean_slug,
        flat=flat,
        format=format,
        max_terms=max_terms
    )

@app.post("/api/categories/{category_slug}/activate")
def activate_specific_category(category_slug: str):
    # Dedicated endpoint to set this category profile as active
    if category_manager is None:
        raise HTTPException(status_code=500, detail="Category manager unavailable")
    clean_slug = str(category_slug).strip().lower()
    success_bool, message_text = category_manager.set_active_category_slug(clean_slug)
    if not success_bool:
        raise HTTPException(status_code=400, detail=message_text)
    return {
        "message": message_text,
        "active_category": clean_slug
    }

# ----------------- DIRECT CATEGORY DOMAIN ALIASES -----------------
# Dedicated shortcuts for every category: /api/{domain}/sources, /api/{domain}/trends, /api/{domain}/keywords, etc.

for _cat_slug in ["sports", "finance", "technology", "entertainment", "research", "defence"]:
    def _create_category_domain_endpoints(slug: str):
        @app.get(f"/api/{slug}", tags=[f"Category: {slug.capitalize()}"])
        def _get_profile():
            return get_specific_category_profile(slug)

        @app.get(f"/api/{slug}/sources", tags=[f"Category: {slug.capitalize()}"])
        def _get_sources():
            return get_specific_category_sources(slug)

        @app.get(f"/api/{slug}/config", tags=[f"Category: {slug.capitalize()}"])
        def _get_config():
            return get_specific_category_configuration(slug)

        @app.get(f"/api/{slug}/runs", tags=[f"Category: {slug.capitalize()}"])
        def _get_runs(limit: Optional[int] = Query(default=None), run_type: Optional[str] = Query(default=None)):
            return get_specific_category_runs(slug, limit=limit, run_type=run_type)

        @app.get(f"/api/{slug}/latest", tags=[f"Category: {slug.capitalize()}"])
        def _get_latest():
            return get_specific_category_latest_results(slug)

        @app.get(f"/api/{slug}/trends", tags=[f"Category: {slug.capitalize()}"])
        def _get_trends(limit: int = Query(default=10, ge=1, le=100), source: Optional[str] = Query(default=None), search: Optional[str] = Query(default=None), q: Optional[str] = Query(default=None), format: str = Query(default="json")):
            return get_specific_category_trends(slug, limit=limit, source=source, search=search, q=q, format=format)

        @app.get(f"/api/{slug}/keywords", tags=[f"Category: {slug.capitalize()}"])
        def _get_keywords(source: Optional[str] = Query(default=None), search: Optional[str] = Query(default=None), q: Optional[str] = Query(default=None), tier: Optional[str] = Query(default=None), flat: bool = Query(default=False), format: str = Query(default="json"), max_terms: Optional[int] = Query(default=None)):
            return get_specific_category_keywords(slug, source=source, search=search, q=q, tier=tier, flat=flat, format=format, max_terms=max_terms)

    _create_category_domain_endpoints(_cat_slug)

# Dedicated endpoints for Health & Medicine under /api/health-intel (to avoid colliding with /api/health server check)
@app.get("/api/health-intel", tags=["Category: Health"])
def get_health_category_profile():
    return get_specific_category_profile("health")

@app.get("/api/health-intel/sources", tags=["Category: Health"])
def get_health_category_sources():
    return get_specific_category_sources("health")

@app.get("/api/health-intel/config", tags=["Category: Health"])
def get_health_category_configuration():
    return get_specific_category_configuration("health")

@app.get("/api/health-intel/runs", tags=["Category: Health"])
def get_health_category_runs(limit: Optional[int] = Query(default=None), run_type: Optional[str] = Query(default=None)):
    return get_specific_category_runs("health", limit=limit, run_type=run_type)

@app.get("/api/health-intel/latest", tags=["Category: Health"])
def get_health_category_latest():
    return get_specific_category_latest_results("health")

@app.get("/api/health-intel/trends", tags=["Category: Health"])
def get_health_category_trends(limit: int = Query(default=10, ge=1, le=100), source: Optional[str] = Query(default=None), search: Optional[str] = Query(default=None), q: Optional[str] = Query(default=None), format: str = Query(default="json")):
    return get_specific_category_trends("health", limit=limit, source=source, search=search, q=q, format=format)

@app.get("/api/health-intel/keywords", tags=["Category: Health"])
def get_health_category_keywords(source: Optional[str] = Query(default=None), search: Optional[str] = Query(default=None), q: Optional[str] = Query(default=None), tier: Optional[str] = Query(default=None), flat: bool = Query(default=False), format: str = Query(default="json"), max_terms: Optional[int] = Query(default=None)):
    return get_specific_category_keywords("health", source=source, search=search, q=q, tier=tier, flat=flat, format=format, max_terms=max_terms)

# ----------------- SOURCES API -----------------

@app.get("/api/sources")
def get_configured_sources(category: Optional[str] = Query(default=None)):
    if category_manager is not None:
        return category_manager.load_category_sources(category)
    if not os.path.exists(SOURCES_FILE_PATH):
        raise HTTPException(status_code=404, detail="sources.json not found")
    with open(SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
        sources_data = json.load(file_pointer)
    return sources_data

@app.post("/api/sources")
def add_new_source(new_source: SourceModel, category: Optional[str] = Query(default=None)):
    if category_manager is not None:
        sources_data = category_manager.load_category_sources(category)
    else:
        sources_data = []
        if os.path.exists(SOURCES_FILE_PATH):
            with open(SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
                sources_data = json.load(file_pointer)
            
    # Auto-detect rss if url ends with /feed or /rss or contains rss
    detected_type = new_source.type
    url_lower = new_source.url.lower()
    if "/feed" in url_lower or "/rss" in url_lower or url_lower.endswith(".xml"):
        detected_type = "rss"

    new_entry = {
        "name": new_source.name,
        "category": new_source.category or "national_regional",
        "type": detected_type,
        "url": new_source.url,
        "enabled": new_source.enabled
    }
    
    sources_data.append(new_entry)
    
    if category_manager is not None:
        category_manager.save_category_sources(sources_data, category)
    else:
        with open(SOURCES_FILE_PATH, "w", encoding="utf-8") as file_pointer:
            json.dump(sources_data, file_pointer, indent=2, ensure_ascii=False)
        
    return {"message": "Source added successfully", "source": new_entry}

@app.patch("/api/sources/{source_index}")
def update_source_status(source_index: int, toggle_data: SourceToggleModel, category: Optional[str] = Query(default=None)):
    if category_manager is not None:
        sources_data = category_manager.load_category_sources(category)
    else:
        if not os.path.exists(SOURCES_FILE_PATH):
            raise HTTPException(status_code=404, detail="sources.json not found")
        with open(SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
            sources_data = json.load(file_pointer)
        
    if source_index < 0 or source_index >= len(sources_data):
        raise HTTPException(status_code=400, detail="Invalid source index")
        
    sources_data[source_index]["enabled"] = toggle_data.enabled
    
    if category_manager is not None:
        category_manager.save_category_sources(sources_data, category)
    else:
        with open(SOURCES_FILE_PATH, "w", encoding="utf-8") as file_pointer:
            json.dump(sources_data, file_pointer, indent=2, ensure_ascii=False)
        
    return {"message": "Source updated", "source": sources_data[source_index]}

@app.delete("/api/sources/{source_index}")
def remove_configured_source(source_index: int, category: Optional[str] = Query(default=None)):
    if category_manager is not None:
        sources_data = category_manager.load_category_sources(category)
    else:
        if not os.path.exists(SOURCES_FILE_PATH):
            raise HTTPException(status_code=404, detail="sources.json not found")
        with open(SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
            sources_data = json.load(file_pointer)
        
    if source_index < 0 or source_index >= len(sources_data):
        raise HTTPException(status_code=400, detail="Invalid source index")
        
    removed_item = sources_data.pop(source_index)
    
    if category_manager is not None:
        category_manager.save_category_sources(sources_data, category)
    else:
        with open(SOURCES_FILE_PATH, "w", encoding="utf-8") as file_pointer:
            json.dump(sources_data, file_pointer, indent=2, ensure_ascii=False)
        
    return {"message": "Source removed", "removed_source": removed_item}

# ----------------- SETTINGS API -----------------

@app.get("/api/settings")
def get_current_settings():
    return get_all_settings()

@app.put("/api/settings")
def update_multiple_settings(update_payload: SettingsUpdateModel):
    # We sanitize settings values and persist them to both SQLite and the .env file
    sanitized_settings_dictionary = {}

    for key_name, value_string in update_payload.settings.items():
        cleaned_setting_value = str(value_string).strip()
        # If the user changed the model server endpoint, ensure it conforms to /v1
        if key_name == "vllm_base_url":
            cleaned_setting_value = sanitize_vllm_base_url(cleaned_setting_value)

        sanitized_settings_dictionary[key_name] = cleaned_setting_value
        update_setting_value(key_name, cleaned_setting_value)

    # Synchronize the updated settings into the .env file on disk and os.environ
    sync_settings_to_env_file(sanitized_settings_dictionary)

    return {"message": "Settings updated successfully", "settings": get_all_settings()}

# ----------------- PROXY CONFIGURATION & TEST API -----------------

@app.get("/api/proxy/status")
def get_proxy_status_endpoint():
    # Read currently configured application settings
    all_current_settings = get_all_settings()

    use_proxy_setting_string = all_current_settings.get("use_proxy", os.getenv("USE_PROXY", "false"))
    is_proxy_enabled_boolean = use_proxy_setting_string.strip().lower() == "true"

    proxy_server_url_string = all_current_settings.get("proxy_server", os.getenv("PROXY_SERVER", "socks5://127.0.0.1:40000")).strip()
    proxy_bypass_rules_string = all_current_settings.get("proxy_bypass", os.getenv("PROXY_BYPASS", "localhost,127.0.0.1,10.*,192.168.*")).strip()

    vllm_base_url_string = all_current_settings.get("vllm_base_url", os.getenv("VLLM_BASE_URL", "http://10.13.11.214:8000/v1"))

    # We verify whether local LLM network traffic is safely excluded from proxy routing
    is_vllm_bypassed_boolean = True
    bypass_rules_list = []
    for single_rule_token in proxy_bypass_rules_string.split(","):
        cleaned_token = single_rule_token.strip().lower()
        if len(cleaned_token) > 0:
            bypass_rules_list.append(cleaned_token)

    parsed_vllm_url = urllib.parse.urlparse(vllm_base_url_string)
    vllm_hostname_string = (parsed_vllm_url.hostname or "").lower()

    # Check if any bypass rule matches the LLM hostname or prefix
    has_matching_bypass_rule = False
    for rule_index in range(len(bypass_rules_list)):
        single_rule = bypass_rules_list[rule_index]
        if single_rule == vllm_hostname_string:
            has_matching_bypass_rule = True
            break
        if single_rule.endswith("*"):
            prefix_pattern = single_rule[:-1]
            if vllm_hostname_string.startswith(prefix_pattern):
                has_matching_bypass_rule = True
                break

    # Forcefully ensure the LLM host is always included in bypass rules in code
    if vllm_hostname_string and vllm_hostname_string not in bypass_rules_list:
        bypass_rules_list.append(vllm_hostname_string)
        proxy_bypass_rules_string = ",".join(bypass_rules_list)

    is_vllm_bypassed_boolean = True

    return {
        "use_proxy": is_proxy_enabled_boolean,
        "proxy_server": proxy_server_url_string,
        "proxy_bypass": proxy_bypass_rules_string,
        "vllm_base_url": vllm_base_url_string,
        "vllm_bypassed": is_vllm_bypassed_boolean
    }


@app.post("/api/proxy/test")
def test_proxy_connectivity_endpoint(payload: ProxyTestRequestModel):
    # Tests outbound connection through the currently configured proxy server
    all_current_settings = get_all_settings()

    use_proxy_setting_string = all_current_settings.get("use_proxy", os.getenv("USE_PROXY", "false"))
    is_proxy_enabled_boolean = use_proxy_setting_string.strip().lower() == "true"
    proxy_server_url_string = all_current_settings.get("proxy_server", os.getenv("PROXY_SERVER", "socks5://127.0.0.1:40000")).strip()

    target_url_string = payload.target_url or "https://www.google.com"

    request_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/128.0.0.0 Safari/537.36"
    }

    proxies_dictionary = None
    if is_proxy_enabled_boolean:
        proxies_dictionary = {
            "http": proxy_server_url_string,
            "https": proxy_server_url_string
        }

    start_time_seconds = time.time()
    try:
        http_response = requests.get(
            target_url_string,
            headers=request_headers,
            proxies=proxies_dictionary,
            timeout=10
        )
        elapsed_time_seconds = time.time() - start_time_seconds
        latency_milliseconds = round(elapsed_time_seconds * 1000, 2)

        return {
            "success": True,
            "target_url": target_url_string,
            "status_code": http_response.status_code,
            "latency_ms": latency_milliseconds,
            "used_proxy": is_proxy_enabled_boolean,
            "proxy_server": proxy_server_url_string if is_proxy_enabled_boolean else None,
            "message": f"Successfully connected to {target_url_string} ({latency_milliseconds}ms)"
        }
    except requests.exceptions.ProxyError as proxy_connection_error:
        elapsed_time_seconds = time.time() - start_time_seconds
        return {
            "success": False,
            "target_url": target_url_string,
            "latency_ms": round(elapsed_time_seconds * 1000, 2),
            "used_proxy": is_proxy_enabled_boolean,
            "proxy_server": proxy_server_url_string,
            "error": f"Proxy connection failed: {str(proxy_connection_error)}. If using Cloudflare WARP, ensure it is running in proxy mode (socks5://127.0.0.1:40000)."
        }
    except Exception as generic_network_error:
        elapsed_time_seconds = time.time() - start_time_seconds
        return {
            "success": False,
            "target_url": target_url_string,
            "latency_ms": round(elapsed_time_seconds * 1000, 2),
            "used_proxy": is_proxy_enabled_boolean,
            "proxy_server": proxy_server_url_string if is_proxy_enabled_boolean else None,
            "error": f"Connection failed: {str(generic_network_error)}"
        }

# ----------------- COOKIE AUTHENTICATION API -----------------

@app.get("/api/cookies/accounts")
def list_cookie_accounts():
    current_settings = get_all_settings()
    active_path = current_settings.get("x_cookie_file_path", "")
    resolved_active_path = cookie_manager.resolve_existing_cookie_file_path(active_path)
    if resolved_active_path:
        portable_active_path = cookie_manager.build_portable_relative_cookie_path(os.path.basename(resolved_active_path))
        if portable_active_path != active_path:
            active_path = portable_active_path
            update_setting_value("x_cookie_file_path", portable_active_path)
            sync_settings_to_env_file({"x_cookie_file_path": portable_active_path})
    accounts = cookie_manager.list_all_cookie_accounts(active_cookie_file_path=active_path)
    return {
        "accounts": accounts,
        "active_cookie_file_path": active_path,
        "total_accounts": len(accounts)
    }

@app.post("/api/cookies/export")
async def export_browser_cookies(request_payload: CookieExportRequest):
    account_name = request_payload.account_name or "account_default"
    result = await cookie_manager.export_cookies_from_browser_profile(account_name)

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", f"Failed to export cookies for '{account_name}'"))

    # If successful, set this account as active in settings
    current_settings = get_all_settings()
    active_path = current_settings.get("x_cookie_file_path", "")
    if not active_path or not os.path.exists(active_path) or account_name == "account_default":
        new_active_path = result["relative_path"]
        update_setting_value("x_cookie_file_path", new_active_path)
        sync_settings_to_env_file({"x_cookie_file_path": new_active_path})

    return {
        "message": f"Successfully exported cookies for '{account_name}'",
        "result": result,
        "settings": get_all_settings()
    }

@app.post("/api/cookies/sync-firefox")
def sync_cookies_from_open_firefox(request_payload: CookieExportRequest):
    # Immediately extracts active X.com login cookies from an already open Firefox browser
    # (including another logged-in x.com tab) without closing Firefox.
    account_name = request_payload.account_name or cookie_manager.get_suggested_next_account_name()
    result = cookie_manager.extract_x_cookies_from_open_firefox(raw_account_name=account_name)

    if not result.get("success"):
        raise HTTPException(
            status_code=400,
            detail=result.get("error", "Could not find an active X.com login in Firefox.")
        )

    new_active_path = result["relative_path"]
    update_setting_value("x_cookie_file_path", new_active_path)
    sync_settings_to_env_file({"x_cookie_file_path": new_active_path})

    return {
        "message": f"Successfully captured X.com cookies from open Firefox for '{result['account_name']}'",
        "result": result,
        "settings": get_all_settings()
    }

@app.post("/api/cookies/interactive-login")
async def start_interactive_cookie_login(request_payload: CookieInteractiveLoginRequest):
    account_name = request_payload.account_name or cookie_manager.get_suggested_next_account_name()
    timeout_secs = int(request_payload.timeout_seconds or 180)
    prefer_firefox = True if request_payload.prefer_firefox_tab is None else bool(request_payload.prefer_firefox_tab)

    # If Firefox is accessible (Linux desktop or Docker with /home:/host_home:ro mounted),
    # watch Firefox's live cookies.sqlite so the user logs in directly in their own Firefox tab
    # (or instantly capture an already logged-in x.com tab in Firefox).
    firefox_dbs = cookie_manager.find_firefox_cookie_databases()
    if prefer_firefox and len(firefox_dbs) > 0:
        result = await cookie_manager.watch_firefox_for_x_login_session(
            raw_account_name=account_name,
            timeout_seconds=timeout_secs
        )
    else:
        result = await cookie_manager.capture_interactive_login_session(
            raw_account_name=account_name,
            timeout_seconds=timeout_secs
        )

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Interactive login failed or timed out"))

    # If successful, set this account as active in settings
    new_active_path = result["relative_path"]
    update_setting_value("x_cookie_file_path", new_active_path)
    sync_settings_to_env_file({"x_cookie_file_path": new_active_path})

    return {
        "message": f"Successfully captured login session for '{account_name}'",
        "result": result,
        "settings": get_all_settings()
    }

@app.post("/api/cookies/import")
def import_cookies(request_payload: CookieImportRequest):
    result = cookie_manager.import_cookie_json_payload(
        request_payload.account_name,
        request_payload.cookies_data
    )

    # Always activate the newly imported cookies ("Save & Activate") using a portable POSIX path
    new_active_path = result["relative_path"]
    update_setting_value("x_cookie_file_path", new_active_path)
    sync_settings_to_env_file({"x_cookie_file_path": new_active_path})

    return {
        "message": f"Successfully imported cookies for '{request_payload.account_name}'",
        "result": result,
        "settings": get_all_settings()
    }

@app.post("/api/cookies/import-tokens")
def import_cookie_tokens_directly(request_payload: CookieTokenImportRequest):
    # Allows quick sign-in fallback using just auth_token + ct0 copied from a regular Firefox x.com tab
    account_name = request_payload.account_name or cookie_manager.get_suggested_next_account_name()
    result = cookie_manager.import_x_tokens_directly(
        raw_account_name=account_name,
        auth_token_value=request_payload.auth_token,
        ct0_value=request_payload.ct0
    )

    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to save X.com tokens"))

    new_active_path = result["relative_path"]
    update_setting_value("x_cookie_file_path", new_active_path)
    sync_settings_to_env_file({"x_cookie_file_path": new_active_path})

    return {
        "message": f"Saved long-lived X.com session cookies for '{result['account_name']}'",
        "result": result,
        "settings": get_all_settings()
    }

@app.get("/api/cookies/browse-files")
def browse_cookie_files_directory(path: str = Query(default="")):
    # Lets the user manually browse Linux directories (.mozilla, snap, /host_home, cookies/)
    # to select a cookies.sqlite or cookie .json file directly.
    return cookie_manager.browse_linux_cookie_directory(path)

@app.post("/api/cookies/import-path")
def import_cookie_file_by_server_path(request_payload: CookieImportPathRequest):
    account_name = request_payload.account_name or cookie_manager.get_suggested_next_account_name()
    result = cookie_manager.import_cookie_file_from_path(
        raw_account_name=account_name,
        file_path=request_payload.file_path
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to import cookie file from path"))

    new_active_path = result["relative_path"]
    update_setting_value("x_cookie_file_path", new_active_path)
    sync_settings_to_env_file({"x_cookie_file_path": new_active_path})

    return {
        "message": f"Imported cookies from '{os.path.basename(request_payload.file_path)}' for '{result['account_name']}'",
        "result": result,
        "settings": get_all_settings()
    }

@app.post("/api/cookies/import-file")
def import_cookie_file_from_upload(request_payload: CookieImportFileUploadRequest):
    account_name = request_payload.account_name or cookie_manager.get_suggested_next_account_name()
    result = cookie_manager.import_cookie_file_from_base64(
        raw_account_name=account_name,
        file_name=request_payload.file_name,
        content_base64=request_payload.content_base64
    )
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error", "Failed to import uploaded cookie file"))

    new_active_path = result["relative_path"]
    update_setting_value("x_cookie_file_path", new_active_path)
    sync_settings_to_env_file({"x_cookie_file_path": new_active_path})

    return {
        "message": f"Imported cookies from '{request_payload.file_name}' for '{result['account_name']}'",
        "result": result,
        "settings": get_all_settings()
    }

@app.post("/api/cookies/select")
def select_active_cookie_account(request_payload: CookieSelectRequest):
    safe_name = cookie_manager.sanitize_account_name_for_filename(request_payload.account_name)
    relative_path = cookie_manager.build_portable_relative_cookie_path(f"{safe_name}.json")
    full_path = os.path.join(cookie_manager.get_cookies_directory_path(), f"{safe_name}.json")

    if not os.path.exists(full_path):
        raise HTTPException(status_code=404, detail=f"Cookie file not found for account: {request_payload.account_name}")

    update_setting_value("x_cookie_file_path", relative_path)
    sync_settings_to_env_file({"x_cookie_file_path": relative_path})

    return {
        "message": f"Active cookie account set to '{safe_name}'",
        "active_cookie_file_path": relative_path,
        "settings": get_all_settings()
    }

@app.delete("/api/cookies/{account_name}")
def delete_cookie_account_endpoint(account_name: str):
    success = cookie_manager.delete_cookie_account(account_name)
    if not success:
        raise HTTPException(status_code=404, detail=f"Could not find or delete account: {account_name}")

    current_settings = get_all_settings()
    active_path = current_settings.get("x_cookie_file_path", "")
    safe_name = cookie_manager.sanitize_account_name_for_filename(account_name)
    was_active_account_deleted = False

    if active_path and f"{safe_name}.json" in active_path:
        was_active_account_deleted = True

    # If the active account was deleted, automatically select the next available one
    if was_active_account_deleted:
        remaining_accounts = cookie_manager.list_all_cookie_accounts()
        if len(remaining_accounts) > 0:
            next_active_account = remaining_accounts[0]
            new_active_path = next_active_account.get("relative_path", "")
            update_setting_value("x_cookie_file_path", new_active_path)
            sync_settings_to_env_file({"x_cookie_file_path": new_active_path})
        else:
            update_setting_value("x_cookie_file_path", "")
            sync_settings_to_env_file({"x_cookie_file_path": ""})

    return {
        "message": f"Deleted cookie account '{account_name}'",
        "settings": get_all_settings()
    }

@app.get("/api/cookies/download")
def download_active_cookie_account_zip(account_name: Optional[str] = Query(None)):
    # Downloads a zip archive containing the cookie JSON and .bak backup files for the specified or active account
    target_account_name = account_name
    if not target_account_name:
        current_settings = get_all_settings()
        active_path = current_settings.get("x_cookie_file_path", "")
        if active_path:
            # Extract account name from file path, e.g. "cookies/account_2.json" -> "account_2"
            base_filename = os.path.basename(active_path)
            if base_filename.lower().endswith(".json"):
                target_account_name = base_filename[:-5]
            else:
                target_account_name = base_filename
        else:
            target_account_name = "account_default"

    safe_account_name = cookie_manager.sanitize_account_name_for_filename(target_account_name)
    zip_result = cookie_manager.create_cookies_zip_archive_bytes(safe_account_name)

    if zip_result is None:
        raise HTTPException(
            status_code=404,
            detail=f"No cookie files found on disk for account: '{safe_account_name}'"
        )

    zip_bytes_data, included_filenames_list = zip_result
    download_filename = f"{safe_account_name}_cookies.zip"

    return Response(
        content=zip_bytes_data,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{download_filename}"'
        }
    )

@app.get("/api/cookies/{account_name}/download")
def download_specific_cookie_account_zip(account_name: str):
    # Downloads a zip archive containing the cookie JSON and .bak backup files for a specific account
    safe_account_name = cookie_manager.sanitize_account_name_for_filename(account_name)
    zip_result = cookie_manager.create_cookies_zip_archive_bytes(safe_account_name)

    if zip_result is None:
        raise HTTPException(
            status_code=404,
            detail=f"No cookie files found on disk for account: '{safe_account_name}'"
        )

    zip_bytes_data, included_filenames_list = zip_result
    download_filename = f"{safe_account_name}_cookies.zip"

    return Response(
        content=zip_bytes_data,
        media_type="application/zip",
        headers={
            "Content-Disposition": f'attachment; filename="{download_filename}"'
        }
    )

@app.post("/api/cookies/verify")
async def verify_cookie_account(request_payload: CookieVerifyRequest):
    current_settings = get_all_settings()
    target_account = request_payload.account_name

    if target_account:
        safe_name = cookie_manager.sanitize_account_name_for_filename(target_account)
        target_path = os.path.join(cookie_manager.get_cookies_directory_path(), f"{safe_name}.json")
    else:
        active_path = current_settings.get("x_cookie_file_path", "")
        resolved_active_path = cookie_manager.resolve_existing_cookie_file_path(active_path)
        if resolved_active_path:
            target_path = resolved_active_path
        else:
            target_path = os.path.join(cookie_manager.get_cookies_directory_path(), "account_default.json")

    result = await cookie_manager.verify_cookie_session_authenticity(target_path)
    return result

# ----------------- APPLICATION AUTHENTICATION API -----------------

@app.post("/api/auth/app-login")
def login_application_user_endpoint(request_payload: AppLoginRequest):
    session_token = app_auth.authenticate_user_credentials(
        username_input=request_payload.username,
        password_input=request_payload.password
    )
    if not session_token:
        raise HTTPException(status_code=401, detail="Invalid username or password.")

    return {
        "success": True,
        "token": session_token,
        "username": request_payload.username.strip()
    }

@app.post("/api/auth/app-verify")
def verify_application_session_endpoint(request_payload: AppVerifyRequest):
    username = app_auth.validate_session_token_string(request_payload.token)
    if not username:
        raise HTTPException(status_code=401, detail="Session expired or invalid.")

    return {
        "success": True,
        "is_authenticated": True,
        "username": username
    }

@app.post("/api/auth/app-logout")
def logout_application_user_endpoint(request_payload: AppLogoutRequest):
    app_auth.revoke_session_token_string(request_payload.token)
    return {
        "success": True,
        "message": "Logged out successfully."
    }

@app.post("/api/auth/app-recovery")
def recover_application_credentials_endpoint(request_payload: AppRecoveryRequest):
    is_authorized = app_auth.verify_master_recovery_pin(request_payload.recovery_pin)
    if not is_authorized:
        raise HTTPException(status_code=403, detail="Invalid Master Recovery PIN.")

    if request_payload.action == "list_users":
        usernames_list = app_auth.list_all_system_usernames_for_recovery(request_payload.recovery_pin)
        return {
            "success": True,
            "usernames": usernames_list or []
        }
    elif request_payload.action == "reset_password":
        if not request_payload.target_username or not request_payload.new_password:
            raise HTTPException(status_code=400, detail="Target username and new password are required for password reset.")

        reset_success = app_auth.reset_user_password_with_recovery_pin(
            recovery_pin_attempt=request_payload.recovery_pin,
            target_username_string=request_payload.target_username,
            new_password_string=request_payload.new_password
        )
        if not reset_success:
            raise HTTPException(status_code=400, detail="Failed to reset password.")

        return {
            "success": True,
            "message": f"Password for user '{request_payload.target_username}' has been successfully reset."
        }
    else:
        raise HTTPException(status_code=400, detail="Unknown recovery action.")

# ----------------- RUNS & HISTORY API -----------------

@app.get("/api/runs")
def list_pipeline_runs(
    run_type: Optional[str] = Query(default=None, description="Filter runs by 'fresh' or 'incremental'"),
    category: Optional[str] = Query(default=None, description="Filter runs by category profile (e.g. 'defence', 'research')")
):
    # Returns all historical pipeline runs, optionally filtered by run_type and category
    all_runs_list = get_all_pipeline_runs(category_profile_name=category)
    if run_type is None or len(run_type.strip()) == 0:
        return all_runs_list

    desired_run_type = run_type.strip().lower()
    filtered_runs_list = []
    for single_run in all_runs_list:
        single_run_type = single_run.get("run_type", "").lower()
        if single_run_type == desired_run_type:
            filtered_runs_list.append(single_run)

    return filtered_runs_list

@app.get("/api/runs/fresh")
def list_fresh_pipeline_runs():
    # Returns all historical pipeline runs that were executed in fresh standalone mode
    all_runs_list = get_all_pipeline_runs()
    fresh_runs_list = []
    for single_run in all_runs_list:
        if single_run.get("run_type", "").lower() == "fresh":
            fresh_runs_list.append(single_run)
    return fresh_runs_list

@app.get("/api/runs/incremental")
def list_incremental_pipeline_runs():
    # Returns all historical pipeline runs that were executed in incremental mode
    all_runs_list = get_all_pipeline_runs()
    incremental_runs_list = []
    for single_run in all_runs_list:
        if single_run.get("run_type", "").lower() == "incremental":
            incremental_runs_list.append(single_run)
    return incremental_runs_list

def has_meaningful_run_artifacts(parsed_raw_sources: Optional[Dict[str, Any]], parsed_keywords_data: Optional[Dict[str, Any]]) -> bool:
    # Verifies a run actually produced topics or headlines rather than an empty shell from a failed/aborted run
    if isinstance(parsed_keywords_data, dict):
        topics_list = parsed_keywords_data.get("topics", [])
        if isinstance(topics_list, list) and len(topics_list) > 0:
            return True
    if isinstance(parsed_raw_sources, dict):
        news_map = parsed_raw_sources.get("news_sources_intel", {})
        if isinstance(news_map, dict):
            for outlet_headlines in news_map.values():
                if isinstance(outlet_headlines, list) and len(outlet_headlines) > 0:
                    return True
        clusters_list = parsed_raw_sources.get("story_clusters", [])
        if isinstance(clusters_list, list) and len(clusters_list) > 0:
            return True
    return False


def enrich_keywords_counts_consistently(keywords_payload: Optional[Dict[str, Any]], category_slug: str = "defence") -> Optional[Dict[str, Any]]:
    # Sorts topics and attaches canonical total_topics and unique total_keywords counts so every endpoint matches the UI
    if not isinstance(keywords_payload, dict):
        return keywords_payload
    topics_list = keywords_payload.get("topics")
    if isinstance(topics_list, list):
        if len(topics_list) > 0:
            keywords_payload["topics"] = trends.sort_topics_by_editorial_importance(topics_list, category_slug=category_slug)
        keywords_payload["total_topics"] = len(keywords_payload["topics"])
        keywords_payload["total_keywords"] = trends.count_unique_keywords_in_topics(keywords_payload["topics"])
    else:
        keywords_payload["total_topics"] = 0
        keywords_payload["total_keywords"] = 0
    return keywords_payload


@app.get("/api/runs/latest")
def get_latest_pipeline_results(category: Optional[str] = Query(default=None)):
    # Return the most recent successful run with valid data for the requested category.
    # If the newest run failed, crashed, or was cancelled, automatically fall back to the
    # last completed run so the dashboard never resets to 0 everything.
    all_runs = get_all_pipeline_runs(category_profile_name=category)
    if len(all_runs) > 0:
        newest_run_summary = all_runs[0]
        newest_run_status = str(newest_run_summary.get("status", "")).strip().lower()
        newest_run_id = newest_run_summary.get("id")

        selected_run_record = None
        selected_raw_sources = None
        selected_keywords = None

        # Pass 1: Prefer the most recent completed run that actually saved non-empty data
        for candidate_summary in all_runs:
            candidate_status = str(candidate_summary.get("status", "")).strip().lower()
            if candidate_status != "completed":
                continue
            candidate_record = get_pipeline_run_details(candidate_summary["id"])
            if not candidate_record:
                continue

            parsed_raw = None
            parsed_kw = None
            run_cat = candidate_record.get("category_profile") or category or "defence"
            if candidate_record.get("raw_sources_json"):
                try:
                    parsed_raw = json.loads(candidate_record["raw_sources_json"])
                except Exception:
                    parsed_raw = None
            if candidate_record.get("keywords_json"):
                try:
                    parsed_kw = json.loads(candidate_record["keywords_json"])
                    parsed_kw = enrich_keywords_counts_consistently(parsed_kw, category_slug=run_cat)
                except Exception:
                    parsed_kw = None

            if has_meaningful_run_artifacts(parsed_raw, parsed_kw):
                selected_run_record = candidate_record
                selected_raw_sources = parsed_raw
                selected_keywords = parsed_kw
                break

        # Pass 2: If no completed run exists, accept the most recent run with any meaningful saved artifacts
        if selected_run_record is None:
            for candidate_summary in all_runs:
                candidate_record = get_pipeline_run_details(candidate_summary["id"])
                if not candidate_record:
                    continue
                parsed_raw = None
                parsed_kw = None
                run_cat = candidate_record.get("category_profile") or category or "defence"
                if candidate_record.get("raw_sources_json"):
                    try:
                        parsed_raw = json.loads(candidate_record["raw_sources_json"])
                    except Exception:
                        parsed_raw = None
                if candidate_record.get("keywords_json"):
                    try:
                        parsed_kw = json.loads(candidate_record["keywords_json"])
                        parsed_kw = enrich_keywords_counts_consistently(parsed_kw, category_slug=run_cat)
                    except Exception:
                        parsed_kw = None
                if has_meaningful_run_artifacts(parsed_raw, parsed_kw):
                    selected_run_record = candidate_record
                    selected_raw_sources = parsed_raw
                    selected_keywords = parsed_kw
                    break

        if selected_run_record is not None:
            is_fallback = (selected_run_record["id"] != newest_run_id)
            return {
                "run_id": selected_run_record["id"],
                "country_name": selected_run_record["country_name"],
                "started_at": selected_run_record["started_at"],
                "finished_at": selected_run_record["finished_at"],
                "status": selected_run_record["status"],
                "is_fallback_to_last_successful": is_fallback,
                "latest_attempted_run_id": newest_run_id,
                "latest_attempted_status": newest_run_status,
                "raw_sources": selected_raw_sources,
                "keywords": selected_keywords
            }
            
    # Fallback: If no DB runs yet, ONLY read from disk files if category is None or defence
    raw_sources_disk = None
    keywords_disk = None
    if category is None or category == "defence":
        if os.path.exists(RAW_SOURCES_FILE_PATH):
            try:
                with open(RAW_SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
                    raw_sources_disk = json.load(file_pointer)
            except Exception:
                pass
        if os.path.exists(KEYWORDS_FILE_PATH):
            try:
                with open(KEYWORDS_FILE_PATH, "r", encoding="utf-8") as file_pointer:
                    keywords_disk = json.load(file_pointer)
                    keywords_disk = enrich_keywords_counts_consistently(keywords_disk, category_slug="defence")
            except Exception:
                pass
            
    return {
        "run_id": None,
        "country_name": "Worldwide",
        "started_at": None,
        "finished_at": None,
        "status": "idle",
        "raw_sources": raw_sources_disk,
        "keywords": keywords_disk
    }

# Cached visualization data dictionary to make page loads instant
cached_clusters_visualization_result = {}
cached_clusters_visualization_key = None

@app.get("/api/clusters/visualization")
def get_clusters_visualization_data(run_id: Optional[int] = None, category: Optional[str] = Query(default=None)):
    # This endpoint returns 2D projected cluster and article data for graph visualization
    global cached_clusters_visualization_result
    global cached_clusters_visualization_key

    # Check if a specific run was requested
    target_raw_sources_dictionary = None
    cache_lookup_key = f"run_{run_id}" if run_id is not None else f"latest_{category or 'default'}"

    if run_id is not None:
        run_record = get_pipeline_run_details(run_id)
        if run_record and run_record.get("raw_sources_json"):
            try:
                target_raw_sources_dictionary = json.loads(run_record["raw_sources_json"])
            except Exception:
                target_raw_sources_dictionary = None
    else:
        # Check SQLite runs filtered by category, preferring the latest completed run with valid data
        all_runs = get_all_pipeline_runs(category_profile_name=category)
        for run_summary_entry in all_runs:
            run_status_str = str(run_summary_entry.get("status", "")).strip().lower()
            if run_status_str != "completed":
                continue
            run_record = get_pipeline_run_details(run_summary_entry["id"])
            if run_record and run_record.get("raw_sources_json"):
                try:
                    target_raw_sources_dictionary = json.loads(run_record["raw_sources_json"])
                    cache_lookup_key = f"run_{run_summary_entry['id']}"
                    break
                except Exception:
                    target_raw_sources_dictionary = None

        # Fallback to any run with raw_sources_json if no completed run found
        if target_raw_sources_dictionary is None:
            for run_summary_entry in all_runs:
                run_record = get_pipeline_run_details(run_summary_entry["id"])
                if run_record and run_record.get("raw_sources_json"):
                    try:
                        target_raw_sources_dictionary = json.loads(run_record["raw_sources_json"])
                        cache_lookup_key = f"run_{run_summary_entry['id']}"
                        break
                    except Exception:
                        target_raw_sources_dictionary = None

    # Check file modification time if reading from disk (defence only)
    if target_raw_sources_dictionary is None and (category is None or category == "defence") and os.path.exists(RAW_SOURCES_FILE_PATH):
        file_mtime = os.path.getmtime(RAW_SOURCES_FILE_PATH)
        cache_lookup_key = f"file_{file_mtime}"

    # Return cached data if valid
    if cached_clusters_visualization_key == cache_lookup_key and len(cached_clusters_visualization_result) > 0:
        return cached_clusters_visualization_result

    # Compute visualization coordinates
    visualization_data = trends.generate_story_clusters_visualization_data(
        raw_sources_file_path=RAW_SOURCES_FILE_PATH,
        raw_sources_dictionary=target_raw_sources_dictionary
    )

    cached_clusters_visualization_key = cache_lookup_key
    cached_clusters_visualization_result = visualization_data

    return visualization_data

@app.get("/api/runs/{run_identifier}")
def get_single_run_details(run_identifier: int):
    record = get_pipeline_run_details(run_identifier)
    if not record:
        raise HTTPException(status_code=404, detail="Run not found")
        
    raw_sources = None
    keywords = None
    if record["raw_sources_json"]:
        try:
            raw_sources = json.loads(record["raw_sources_json"])
        except Exception:
            pass
    if record["keywords_json"]:
        try:
            keywords = json.loads(record["keywords_json"])
            run_cat = record.get("category_profile") or "defence"
            keywords = enrich_keywords_counts_consistently(keywords, category_slug=run_cat)
        except Exception:
            pass

    return {
        "id": record["id"],
        "country_name": record["country_name"],
        "started_at": record["started_at"],
        "finished_at": record["finished_at"],
        "status": record["status"],
        "error_message": record["error_message"],
        "raw_sources": raw_sources,
        "keywords": keywords,
        "log_output_text": record["log_output_text"],
        "run_type": record.get("run_type", "incremental")
    }

@app.get("/api/runs/{run_identifier}/topics")
def get_topics_for_run_endpoint(run_identifier: int):
    # Returns the list of synthesized topics for a specific historical pipeline run
    record = get_pipeline_run_details(run_identifier)
    if not record:
        raise HTTPException(status_code=404, detail=f"Pipeline run #{run_identifier} not found")

    topics_list = get_topics_for_run_identifier(run_identifier)
    return {
        "run_id": run_identifier,
        "country_name": record.get("country_name", "Worldwide"),
        "run_type": record.get("run_type", "incremental"),
        "total_topics": len(topics_list),
        "topics": topics_list
    }

@app.get("/api/runs/{run_identifier}/raw-sources")
@app.get("/api/runs/{run_identifier}/raw_sources")
def get_raw_sources_for_run_endpoint(run_identifier: int):
    # Returns raw ingested news and X intelligence data for a specific historical pipeline run
    record = get_pipeline_run_details(run_identifier)
    if not record:
        raise HTTPException(status_code=404, detail=f"Pipeline run #{run_identifier} not found")

    raw_sources_data = None
    if record.get("raw_sources_json"):
        try:
            raw_sources_data = json.loads(record["raw_sources_json"])
        except Exception:
            raw_sources_data = None

    return {
        "run_id": run_identifier,
        "country_name": record.get("country_name", "Worldwide"),
        "run_type": record.get("run_type", "incremental"),
        "raw_sources": raw_sources_data
    }

@app.post("/api/database/clear")
@app.delete("/api/runs")
def clear_entire_database_and_all_intelligence():
    global cached_clusters_visualization_result
    global cached_clusters_visualization_key
    cached_clusters_visualization_result = {}
    cached_clusters_visualization_key = None

    # Clears all run records and embedding/articles caches in the SQLite database
    clear_all_pipeline_runs()
    clear_all_pipeline_caches()

    # Reset on-disk JSON cache files to empty structures
    empty_raw_sources_dictionary = {
        "news_sources_intel": {},
        "curated_x_sources_intel": {},
        "x_native_explore": {
            "country": "Worldwide",
            "trends_observed": [],
            "sample_tweets_by_trend": {}
        }
    }
    empty_keywords_dictionary = {
        "generated_at": None,
        "country": "Worldwide",
        "sources_consulted": [],
        "total_topics": 0,
        "topics": []
    }

    try:
        with open(RAW_SOURCES_FILE_PATH, "w", encoding="utf-8") as file_pointer:
            json.dump(empty_raw_sources_dictionary, file_pointer, indent=2, ensure_ascii=False)
    except Exception as raw_cache_error:
        print("Warning: Could not clear raw_sources.json: " + str(raw_cache_error))

    try:
        with open(KEYWORDS_FILE_PATH, "w", encoding="utf-8") as file_pointer:
            json.dump(empty_keywords_dictionary, file_pointer, indent=2, ensure_ascii=False)
    except Exception as keywords_cache_error:
        print("Warning: Could not clear keywords.json: " + str(keywords_cache_error))

    return {
        "message": "Database and caches cleared successfully",
        "raw_sources": empty_raw_sources_dictionary,
        "keywords": empty_keywords_dictionary
    }

@app.delete("/api/runs/{run_identifier}")
def delete_single_run(run_identifier: int):
    delete_pipeline_run_by_id(run_identifier)
    return {"message": "Run deleted successfully"}

@app.put("/api/runs/{run_identifier}/keywords")
def update_keywords_for_run(run_identifier: int, payload: KeywordsUpdateModel):
    updated_keywords_dict = dict(payload.keywords_data) if isinstance(payload.keywords_data, dict) else {}
    topics_list = updated_keywords_dict.get("topics", [])
    if isinstance(topics_list, list):
        updated_keywords_dict["total_topics"] = len(topics_list)
        updated_keywords_dict["total_keywords"] = trends.count_unique_keywords_in_topics(topics_list)

    new_json_str = json.dumps(updated_keywords_dict, indent=2, ensure_ascii=False)
    update_run_keywords_data(run_identifier, new_json_str)
    
    # Also update keywords.json on disk so downstream consumers see the latest
    with open(KEYWORDS_FILE_PATH, "w", encoding="utf-8") as file_pointer:
        file_pointer.write(new_json_str)
        
    return {
        "message": "Keywords updated",
        "total_topics": updated_keywords_dict.get("total_topics", 0),
        "total_keywords": updated_keywords_dict.get("total_keywords", 0)
    }

@app.get("/api/runs/{run_identifier}/export")
def export_keywords(
    run_identifier: int,
    format: str = Query(default="json", description="Export format: 'json' or 'csv'"),
    source: Optional[str] = Query(default=None, description="Filter exported topics by news source name"),
    search: Optional[str] = Query(default=None, description="Filter exported topics containing keyword"),
    q: Optional[str] = Query(default=None, description="Alias for search query")
):
    record = get_pipeline_run_details(run_identifier)
    keywords_data = None
    if record and record["keywords_json"]:
        try:
            keywords_data = json.loads(record["keywords_json"])
        except Exception:
            pass

    if not keywords_data and os.path.exists(KEYWORDS_FILE_PATH):
        with open(KEYWORDS_FILE_PATH, "r", encoding="utf-8") as file_pointer:
            keywords_data = json.load(file_pointer)

    if not keywords_data:
        raise HTTPException(status_code=404, detail="No keywords data available to export")

    effective_search = search if search is not None else q
    raw_topics = keywords_data.get("topics", [])
    filtered_topics = []
    for topic_index in range(len(raw_topics)):
        topic_entry = raw_topics[topic_index]
        if check_topic_matches_filters(
            topic_item=topic_entry,
            source_filter_string=source,
            search_filter_string=effective_search,
            topic_index=topic_index
        ):
            filtered_topics.append(topic_entry)

    if format == "json":
        export_payload = dict(keywords_data)
        export_payload["topics"] = filtered_topics
        export_payload["total_topics"] = len(filtered_topics)
        export_payload["filter_applied"] = {"source": source, "search": effective_search}
        return PlainTextResponse(
            content=json.dumps(export_payload, indent=2),
            media_type="application/json",
            headers={"Content-Disposition": f"attachment; filename=keywords_run_{run_identifier}.json"}
        )

    # Build CSV procedural string
    csv_rows = ["Topic Label,Category,Tier,Source Name,Source URL,Keyword Term"]
    for topic_item in filtered_topics:
        topic_label = topic_item.get("label", "").replace('"', '""')
        category_name = topic_item.get("category", "").replace('"', '""')
        tier_val = str(topic_item.get("tier", 1))

        # Collect unique source names and URLs across primary and multi-source references
        all_source_names = []
        all_source_urls = []
        primary_source_name = str(topic_item.get("source_name", "")).strip()
        primary_source_url = str(topic_item.get("source_url", "")).strip()
        if primary_source_name and primary_source_name not in all_source_names:
            all_source_names.append(primary_source_name)
        if primary_source_url and primary_source_url not in all_source_urls:
            all_source_urls.append(primary_source_url)

        for extracted_source in topic_item.get("sources", []):
            if isinstance(extracted_source, dict):
                s_name = str(extracted_source.get("source_name", "")).strip()
                s_url = str(extracted_source.get("url", "")).strip()
                if s_name and s_name not in all_source_names:
                    all_source_names.append(s_name)
                if s_url and s_url not in all_source_urls:
                    all_source_urls.append(s_url)

        combined_source_names = "; ".join(all_source_names).replace('"', '""')
        combined_source_urls = "; ".join(all_source_urls).replace('"', '""')

        terms_list = topic_item.get("terms", [])
        for term_string in terms_list:
            escaped_term = term_string.replace('"', '""')
            csv_rows.append(f'"{topic_label}","{category_name}","{tier_val}","{combined_source_names}","{combined_source_urls}","{escaped_term}"')

    csv_output_string = "\n".join(csv_rows)
    return PlainTextResponse(
        content=csv_output_string,
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=keywords_run_{run_identifier}.csv"}
    )

# ----------------- TWITTER HANDLES & SCRAPING API -----------------

current_running_twitter_scrape_task: Optional[asyncio.Task] = None
twitter_scrape_cancellation_event: Optional[asyncio.Event] = None
current_twitter_scrape_state: Dict[str, Any] = {
    "is_running": False,
    "status": "idle",
    "total_handles": 0,
    "completed_handles": 0,
    "total_tweets_collected": 0,
    "concurrency_level": 6,
    "active_workers": {},
    "started_at": None,
    "finished_at": None
}

current_running_twitter_scheduler_task: Optional[asyncio.Task] = None
twitter_scheduler_cancellation_event: Optional[asyncio.Event] = None
current_twitter_scheduler_state: Dict[str, Any] = {
    "is_active": False,
    "interval_minutes": 15,
    "concurrency_level": 6,
    "seconds_remaining": 0,
    "next_run_timestamp": None,
    "last_run_timestamp": None,
    "total_cycles_completed": 0,
    "is_scraping_now": False
}

@app.get("/api/twitter/handles")
def get_twitter_handles_endpoint():
    # Returns all configured handles with their categories and status
    handles = get_all_twitter_handles()
    return handles

def sanitize_twitter_handle_string(raw_handle_input_string):
    # We strip URLs, query strings, path segments, and @ symbols from the handle input
    cleaned_string = str(raw_handle_input_string).strip()

    # Remove https://x.com/ or https://twitter.com/ prefixes
    cleaned_string = re.sub(r"^https?://(www\.)?(twitter|x)\.com/", "", cleaned_string, flags=re.IGNORECASE)

    # Remove any query parameters like ?s=20
    cleaned_string = cleaned_string.split("?")[0]

    # Remove any additional path segments or slashes
    cleaned_string = cleaned_string.split("/")[0]

    # Strip any leading @ symbols and whitespace
    cleaned_string = cleaned_string.strip().lstrip("@").strip()

    return cleaned_string

@app.post("/api/twitter/handles")
def create_twitter_handle_endpoint(payload: TwitterHandleCreateModel):
    # Adds a new handle to the database with validation
    cleaned_handle = sanitize_twitter_handle_string(payload.handle)
    if not re.match(r'^[A-Za-z0-9_]{1,50}$', cleaned_handle):
        raise HTTPException(status_code=400, detail="Invalid Twitter handle format. Use letters, numbers, and underscores only (max 50 chars).")

    clean_display_name = re.sub(r'<[^>]*>', '', payload.display_name or "").strip()[:100]
    if len(clean_display_name) == 0 or clean_display_name == payload.handle:
        clean_display_name = cleaned_handle

    clean_category = re.sub(r'[^a-zA-Z0-9\s\-]', '', payload.category or "General").strip()[:50]
    if len(clean_category) == 0:
        clean_category = "General"

    new_id = add_twitter_handle(
        handle_string=cleaned_handle,
        display_name_string=clean_display_name,
        category_string=clean_category
    )
    return {
        "message": "Handle saved successfully",
        "id": new_id,
        "handle": cleaned_handle,
        "category": clean_category
    }

@app.put("/api/twitter/handles/{handle_identifier}")
def update_twitter_handle_endpoint(handle_identifier: int, payload: TwitterHandleUpdateModel):
    # Updates a handle's category, display name, or active status
    clean_display_name = re.sub(r'<[^>]*>', '', payload.display_name or "").strip()[:100]
    clean_category = re.sub(r'[^a-zA-Z0-9\s\-]', '', payload.category or "General").strip()[:50]
    if len(clean_category) == 0:
        clean_category = "General"

    update_twitter_handle(
        handle_identifier=handle_identifier,
        display_name_string=clean_display_name,
        category_string=clean_category,
        is_active_boolean=payload.is_active
    )
    return {"message": "Handle updated successfully", "id": handle_identifier}

@app.delete("/api/twitter/handles/{handle_identifier}")
def delete_twitter_handle_endpoint(handle_identifier: int):
    # Deletes a handle from the database
    delete_twitter_handle(handle_identifier)
    return {"message": "Handle deleted successfully", "id": handle_identifier}

@app.get("/api/twitter/tweets")
def get_twitter_tweets_endpoint(
    handle: Optional[str] = None,
    category: Optional[str] = None,
    within_24h_only: bool = True,
    sort_by: str = "views",
    search: Optional[str] = None
):
    # Query scraped tweets with optional filters for handle, category, 24h, and sorting
    tweets = get_all_scraped_tweets(
        handle_filter_string=handle,
        category_filter_string=category,
        within_24h_only_boolean=within_24h_only,
        sort_by_string=sort_by,
        search_query_string=search
    )
    return tweets

@app.delete("/api/twitter/tweets")
def clear_twitter_tweets_endpoint():
    # Deletes all recorded tweets and resets tweet counts
    clear_all_scraped_tweets()
    return {"message": "All scraped tweets cleared successfully"}

@app.get("/api/twitter/scrape/status")
def get_twitter_scrape_status_endpoint():
    # Return active in-memory progress if currently running
    if current_twitter_scrape_state["is_running"]:
        elapsed_seconds = 0
        if current_twitter_scrape_state.get("started_at"):
            try:
                start_datetime = datetime.fromisoformat(current_twitter_scrape_state["started_at"])
                elapsed_seconds = max(0, int((datetime.now() - start_datetime).total_seconds()))
            except Exception:
                pass
        return {
            **current_twitter_scrape_state,
            "elapsed_seconds": elapsed_seconds,
            "scheduler": current_twitter_scheduler_state
        }

    # Otherwise return latest completed/cancelled run from database
    latest_run = get_latest_twitter_scrape_run()
    if latest_run is not None:
        elapsed_seconds = 0
        if latest_run["started_at"] and latest_run["finished_at"]:
            try:
                start_datetime = datetime.fromisoformat(latest_run["started_at"])
                end_datetime = datetime.fromisoformat(latest_run["finished_at"])
                elapsed_seconds = max(0, int((end_datetime - start_datetime).total_seconds()))
            except Exception:
                pass
        return {
            "is_running": False,
            "status": latest_run["status"],
            "total_handles": latest_run["total_handles"],
            "completed_handles": latest_run["scraped_handles"],
            "total_tweets_collected": latest_run["total_tweets_found"],
            "concurrency_level": latest_run["concurrency_level"],
            "active_workers": {},
            "started_at": latest_run["started_at"],
            "finished_at": latest_run["finished_at"],
            "elapsed_seconds": elapsed_seconds,
            "scheduler": current_twitter_scheduler_state
        }

    return {
        **current_twitter_scrape_state,
        "scheduler": current_twitter_scheduler_state
    }

async def execute_twitter_scrape_run(handles_to_scrape: List[str], concurrency_level: int):
    # Core procedural runner: initializes progress state, executes workers, and cleanly terminates
    global current_twitter_scrape_state, twitter_scrape_cancellation_event

    twitter_scrape_cancellation_event = asyncio.Event()
    current_time_iso = datetime.now().isoformat()

    current_twitter_scrape_state["is_running"] = True
    current_twitter_scrape_state["status"] = "running"
    current_twitter_scrape_state["total_handles"] = len(handles_to_scrape)
    current_twitter_scrape_state["completed_handles"] = 0
    current_twitter_scrape_state["total_tweets_collected"] = 0
    current_twitter_scrape_state["concurrency_level"] = concurrency_level
    current_twitter_scrape_state["active_workers"] = {}
    current_twitter_scrape_state["started_at"] = current_time_iso
    current_twitter_scrape_state["finished_at"] = None

    # Initialize worker status labels for UI display
    for worker_index in range(1, concurrency_level + 1):
        current_twitter_scrape_state["active_workers"][str(worker_index)] = "Starting..."

    async def log_callback(level_name: str, message_text: str):
        timestamp_str = datetime.now().strftime("%H:%M:%S")
        await broadcast_websocket_message({
            "type": "twitter_scrape_log",
            "level": level_name,
            "timestamp": timestamp_str,
            "message": message_text
        })
#       # Also append to the SQLite run log if a run record exists
    async def progress_callback(progress_data: Dict[str, Any]):
        current_twitter_scrape_state["completed_handles"] = progress_data.get("completed_handles", 0)
        current_twitter_scrape_state["total_tweets_collected"] = progress_data.get("total_tweets_collected", 0)
        current_twitter_scrape_state["active_workers"] = progress_data.get("active_workers", {})
        await broadcast_websocket_message({
            "type": "twitter_scrape_progress",
            "data": progress_data
        })

    async def status_callback(status_name: str): # "running", "completed", "cancelled", "error"
        current_twitter_scrape_state["status"] = status_name
        await broadcast_websocket_message({
            "type": "twitter_scrape_status",
            "status": status_name
        })

    async def tweet_saved_callback(tweet_data: Dict[str, Any]):
        await broadcast_websocket_message({
            "type": "twitter_scrape_tweet",
            "tweet": tweet_data
        })

    try:
        await run_parallel_twitter_handles_pipeline(
            handles_to_scrape_list=handles_to_scrape,
            concurrency_level=concurrency_level,
            cancellation_event=twitter_scrape_cancellation_event,
            log_callback=log_callback,
            progress_callback=progress_callback,
            status_callback=status_callback,
            tweet_saved_callback=tweet_saved_callback
        )
    except Exception as unhandled_error:
        current_twitter_scrape_state["status"] = "error"
        await log_callback("ERROR", f"Twitter scraper error: {str(unhandled_error)}")
        await status_callback("error")
    finally:
        # Guarantee state cleanup when scrape finishes; all browser instances are cleanly closed
        current_twitter_scrape_state["is_running"] = False
        current_twitter_scrape_state["finished_at"] = datetime.now().isoformat()

async def run_twitter_scheduler_background_loop(
    interval_minutes: int,
    concurrency_level: int,
    specified_handles: Optional[List[str]] = None
):
    # Recurring loop: scrapes fresh tweets, closes browsers, and counts down during idle intervals
    global current_twitter_scheduler_state, twitter_scheduler_cancellation_event
    global current_running_twitter_scrape_task

    while not twitter_scheduler_cancellation_event.is_set():
        current_twitter_scheduler_state["is_scraping_now"] = True
        current_twitter_scheduler_state["seconds_remaining"] = 0
        current_twitter_scheduler_state["next_run_timestamp"] = None

        await broadcast_websocket_message({
            "type": "twitter_schedule_status",
            "data": current_twitter_scheduler_state
        })

        # Load active handles dynamically so any newly added handles are automatically included
        handles_to_scrape = []
        if specified_handles is not None and len(specified_handles) > 0:
            handles_to_scrape = specified_handles
        else:
            all_configured_handles = get_all_twitter_handles()
            for handle_record in all_configured_handles:
                if handle_record.get("is_active", True):
                    handles_to_scrape.append(handle_record.get("handle"))

        if len(handles_to_scrape) > 0:
            scrape_task = asyncio.create_task(
                execute_twitter_scrape_run(
                    handles_to_scrape=handles_to_scrape,
                    concurrency_level=concurrency_level
                )
            )
            current_running_twitter_scrape_task = scrape_task
            try:
                await scrape_task
            except asyncio.CancelledError:
                break
            except Exception as scrape_error:
                print(f"[Twitter Scheduler] Scrape cycle error: {scrape_error}")
            finally:
                current_running_twitter_scrape_task = None

        # If cancelled while scraping was active, exit the scheduler loop immediately
        if twitter_scheduler_cancellation_event.is_set():
            break

        # Increment cycle count and note completion timestamp
        current_twitter_scheduler_state["is_scraping_now"] = False
        current_twitter_scheduler_state["total_cycles_completed"] += 1
        current_twitter_scheduler_state["last_run_timestamp"] = datetime.now().isoformat()

        # Calculate exact seconds until next cycle
        wait_seconds_total = interval_minutes * 60
        next_run_epoch_seconds = datetime.now().timestamp() + wait_seconds_total
        next_run_iso_string = datetime.fromtimestamp(next_run_epoch_seconds).isoformat()
        current_twitter_scheduler_state["next_run_timestamp"] = next_run_iso_string
        current_twitter_scheduler_state["seconds_remaining"] = wait_seconds_total

        # Broadcast that scraping has completed and idle countdown has started
        await broadcast_websocket_message({
            "type": "twitter_schedule_status",
            "data": current_twitter_scheduler_state
        })

        # Count down second-by-second while ZERO browser processes run
        remaining_seconds = wait_seconds_total
        while remaining_seconds > 0 and not twitter_scheduler_cancellation_event.is_set():
            try:
                await asyncio.sleep(1)
            except asyncio.CancelledError:
                break
            remaining_seconds -= 1
            current_twitter_scheduler_state["seconds_remaining"] = remaining_seconds

            # Broadcast countdown tick every second to keep the UI timer synchronized
            await broadcast_websocket_message({
                "type": "twitter_schedule_tick",
                "data": {
                    "is_active": True,
                    "interval_minutes": interval_minutes,
                    "seconds_remaining": remaining_seconds,
                    "next_run_timestamp": next_run_iso_string,
                    "total_cycles_completed": current_twitter_scheduler_state["total_cycles_completed"],
                    "is_scraping_now": False
                }
            })

    # Scheduler loop finished or stopped; clean up state
    current_twitter_scheduler_state["is_active"] = False
    current_twitter_scheduler_state["is_scraping_now"] = False
    current_twitter_scheduler_state["seconds_remaining"] = 0
    current_twitter_scheduler_state["next_run_timestamp"] = None

    await broadcast_websocket_message({
        "type": "twitter_schedule_status",
        "data": current_twitter_scheduler_state
    })

@app.post("/api/twitter/scrape/start")
async def start_twitter_scrape_endpoint(payload: Optional[TwitterScrapeStartRequest] = None):
    # Single run endpoint (Run Once)
    global current_running_twitter_scrape_task, current_twitter_scrape_state

    if current_twitter_scrape_state["is_running"]:
        return {
            "status": "already_running",
            "message": "A Twitter scrape pipeline is already actively running.",
            **current_twitter_scrape_state
        }

    concurrency_level = 6
    if payload and payload.concurrency_level:
        concurrency_level = max(1, min(8, payload.concurrency_level))

    handles_to_scrape = []
    if payload and payload.handles and len(payload.handles) > 0:
        handles_to_scrape = payload.handles
    else:
        all_handles = get_all_twitter_handles()
        for handle_item in all_handles:
            if handle_item.get("is_active", True):
                handles_to_scrape.append(handle_item.get("handle"))

    if len(handles_to_scrape) == 0:
        raise HTTPException(status_code=400, detail="No active Twitter handles found to scrape")

    async def background_single_run_wrapper():
        global current_running_twitter_scrape_task
        try:
            await execute_twitter_scrape_run(handles_to_scrape, concurrency_level)
        finally:
            current_running_twitter_scrape_task = None

    current_running_twitter_scrape_task = asyncio.create_task(background_single_run_wrapper())

    return {
        "status": "started",
        **current_twitter_scrape_state # this will show the initial state of the scrape run, including is_running=True
    }

@app.get("/api/twitter/schedule/status")
def get_twitter_schedule_status_endpoint():
    # Returns the current active recurring scheduler state
    return current_twitter_scheduler_state

@app.post("/api/twitter/schedule/start")
async def start_twitter_schedule_endpoint(payload: Optional[TwitterScheduleStartRequest] = None):
    # Starts recurring scheduler loop with specified interval in minutes
    global current_running_twitter_scheduler_task, twitter_scheduler_cancellation_event, current_twitter_scheduler_state

    if current_twitter_scheduler_state["is_active"]:
        return {
            "status": "already_active",
            "message": "A recurring Twitter scraper schedule is already active.",
            **current_twitter_scheduler_state
        }

    interval_minutes = 15
    concurrency_level = 6
    handles_to_scrape = None

    if payload is not None:
        if payload.interval_minutes and payload.interval_minutes > 0:
            interval_minutes = max(1, payload.interval_minutes)
        if payload.concurrency_level:
            concurrency_level = max(1, min(8, payload.concurrency_level))
        if payload.handles and len(payload.handles) > 0:
            handles_to_scrape = payload.handles

    twitter_scheduler_cancellation_event = asyncio.Event()
    current_twitter_scheduler_state["is_active"] = True
    current_twitter_scheduler_state["interval_minutes"] = interval_minutes
    current_twitter_scheduler_state["concurrency_level"] = concurrency_level
    current_twitter_scheduler_state["seconds_remaining"] = 0
    current_twitter_scheduler_state["next_run_timestamp"] = None
    current_twitter_scheduler_state["total_cycles_completed"] = 0
    current_twitter_scheduler_state["is_scraping_now"] = False

    current_running_twitter_scheduler_task = asyncio.create_task(
        run_twitter_scheduler_background_loop(
            interval_minutes=interval_minutes,
            concurrency_level=concurrency_level,
            specified_handles=handles_to_scrape
        )
    )

    await broadcast_websocket_message({
        "type": "twitter_schedule_status",
        "data": current_twitter_scheduler_state
    })

    return {
        "status": "started",
        "message": f"Twitter scraper schedule started with {interval_minutes}m interval.",
        **current_twitter_scheduler_state
    }

@app.post("/api/twitter/schedule/stop")
async def stop_twitter_schedule_endpoint():
    # Stops recurring schedule and cancels any in-flight scrape or waiting countdown
    global current_running_twitter_scheduler_task, twitter_scheduler_cancellation_event
    global current_twitter_scheduler_state, twitter_scrape_cancellation_event, current_running_twitter_scrape_task

    if twitter_scheduler_cancellation_event is not None:
        twitter_scheduler_cancellation_event.set()

    if twitter_scrape_cancellation_event is not None:
        twitter_scrape_cancellation_event.set()

    if current_running_twitter_scrape_task is not None and not current_running_twitter_scrape_task.done():
        current_running_twitter_scrape_task.cancel()
        current_running_twitter_scrape_task = None

    if current_running_twitter_scheduler_task is not None and not current_running_twitter_scheduler_task.done():
        current_running_twitter_scheduler_task.cancel()
        current_running_twitter_scheduler_task = None

    current_twitter_scheduler_state["is_active"] = False
    current_twitter_scheduler_state["is_scraping_now"] = False
    current_twitter_scheduler_state["seconds_remaining"] = 0
    current_twitter_scheduler_state["next_run_timestamp"] = None

    current_twitter_scrape_state["is_running"] = False
    current_twitter_scrape_state["status"] = "cancelled"
    current_twitter_scrape_state["finished_at"] = datetime.now().isoformat()

    await broadcast_websocket_message({
        "type": "twitter_schedule_status",
        "data": current_twitter_scheduler_state
    })
    await broadcast_websocket_message({
        "type": "twitter_scrape_status",
        "status": "cancelled"
    })
    await broadcast_websocket_message({
        "type": "twitter_scrape_log",
        "level": "WARN",
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "message": "Twitter scraper recurring schedule stopped by user."
    })

    return {
        "status": "stopped",
        "message": "Twitter scraper recurring schedule stopped.",
        **current_twitter_scheduler_state
    }

@app.post("/api/twitter/scrape/cancel")
async def cancel_twitter_scrape_endpoint():
    # Stops active scraping and halts recurring schedule if active
    global current_running_twitter_scrape_task, twitter_scrape_cancellation_event, current_twitter_scrape_state
    global current_running_twitter_scheduler_task, twitter_scheduler_cancellation_event, current_twitter_scheduler_state

    # If recurring scheduler is active and halt it as welll
    if current_twitter_scheduler_state["is_active"]:
        if twitter_scheduler_cancellation_event is not None:
            twitter_scheduler_cancellation_event.set()
        if current_running_twitter_scheduler_task is not None and not current_running_twitter_scheduler_task.done():
            current_running_twitter_scheduler_task.cancel()
            current_running_twitter_scheduler_task = None
        current_twitter_scheduler_state["is_active"] = False
        current_twitter_scheduler_state["is_scraping_now"] = False
        current_twitter_scheduler_state["seconds_remaining"] = 0
        current_twitter_scheduler_state["next_run_timestamp"] = None
        await broadcast_websocket_message({
            "type": "twitter_schedule_status",
            "data": current_twitter_scheduler_state
        })

    if twitter_scrape_cancellation_event is not None:
        twitter_scrape_cancellation_event.set()

    if current_running_twitter_scrape_task is not None and not current_running_twitter_scrape_task.done():
        current_running_twitter_scrape_task.cancel()
        current_running_twitter_scrape_task = None

    current_twitter_scrape_state["is_running"] = False
    current_twitter_scrape_state["status"] = "cancelled"
    current_twitter_scrape_state["finished_at"] = datetime.now().isoformat()

    await broadcast_websocket_message({
        "type": "twitter_scrape_status",
        "status": "cancelled"
    })
    await broadcast_websocket_message({
        "type": "twitter_scrape_log",
        "level": "WARN",
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "message": "Twitter scraper cancellation processed."
    })

    return {"status": "cancelled"}

# ----------------- TRENDS & KEYWORDS HELPERS & ENDPOINTS -----------------

# List of common navigation strings to filter out non-article headlines
WEB_NAVIGATION_JUNK_WORDS_LIST = [
    "advertisement",
    "subscribe",
    "newsletter",
    "sign in",
    "login",
    "cookie",
    "privacy policy",
    "terms of service",
    "skip to content",
    "all rights reserved",
    "scroll element",
    "home page"
]

def is_genuine_news_headline(candidate_text: str) -> bool:
    # Short snippets are usually navigation elements rather than genuine news headlines
    trimmed_headline = candidate_text.strip()
    if len(trimmed_headline) < 18:
        return False

    lowercased_headline = trimmed_headline.lower()
    for junk_word in WEB_NAVIGATION_JUNK_WORDS_LIST:
        if junk_word in lowercased_headline:
            return False

    return True

def get_source_category_label(source_title: str, fallback_label: str = "Global Intel") -> str:
    # Read category dynamically from sources.json if available
    category_display_map = {
        "defense_military": "Defense & Military",
        "geopolitics_strategy": "Geopolitics & Strategy",
        "national_regional": "National / Regional",
        "international": "International / Regional",
        "global": "Global Intel"
    }
    if os.path.exists(SOURCES_FILE_PATH):
        try:
            with open(SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
                configured_sources = json.load(file_pointer)
                for source_item in configured_sources:
                    if source_item.get("name", "").strip().lower() == source_title.strip().lower():
                        raw_category = source_item.get("category", "")
                        if raw_category in category_display_map:
                            return category_display_map[raw_category]
                        elif raw_category:
                            return raw_category.replace("_", " ").title()
        except Exception:
            pass
    return fallback_label

def resolve_source_website_url(source_name_string: str) -> str:
    # 1. Dynamically search sources.json for the configured URL first
    if os.path.exists(SOURCES_FILE_PATH):
        try:
            with open(SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
                configured_sources = json.load(file_pointer)
                for source_entry in configured_sources:
                    if source_entry.get("name", "").strip().lower() == source_name_string.strip().lower():
                        configured_url = source_entry.get("url", "")
                        parsed_url = urllib.parse.urlparse(configured_url)
                        if parsed_url.scheme and parsed_url.netloc:
                            return f"{parsed_url.scheme}://{parsed_url.netloc}"
                        return configured_url
        except Exception:
            pass

    # 2. Known domain mappings fallback
    lowercased_source_name = source_name_string.lower()

    if "geo tv world" in lowercased_source_name or "geo world" in lowercased_source_name:
        return "https://www.geo.tv/category/world"

    if "geo tv" in lowercased_source_name or "geo news" in lowercased_source_name or "geo.tv" in lowercased_source_name:
        return "https://www.geo.tv"
    if "nationaldefence" in lowercased_source_name or "national defence" in lowercased_source_name:
        return "https://nationaldefence.in"
    if "indiandefensenews" in lowercased_source_name or "indian defence news" in lowercased_source_name:
        return "https://www.indiandefensenews.in"
    if "defense news" in lowercased_source_name:
        return "https://www.defensenews.com"
    if "the news" in lowercased_source_name or "thenews" in lowercased_source_name:
        return "https://www.thenews.com.pk/latest/category/world"
    if "dawn" in lowercased_source_name:
        return "https://www.dawn.com"
    if "tribune" in lowercased_source_name:
        return "https://tribune.com.pk"
    if "breaking defense" in lowercased_source_name:
        return "https://breakingdefense.com"
    if "bbc" in lowercased_source_name:
        return "https://www.bbc.com/news/world"
    if "reuters" in lowercased_source_name:
        return "https://www.reuters.com/world"
    if "defense one" in lowercased_source_name:
        return "https://www.defenseone.com"
    if "janes" in lowercased_source_name:
        return "https://www.janes.com/defence-intelligence-insights/defence-news"
    if "foreign affairs" in lowercased_source_name:
        return "https://www.foreignaffairs.com"
    if "iiss" in lowercased_source_name:
        return "https://www.iiss.org"
    if "csis" in lowercased_source_name:
        return "https://www.csis.org"
    if "atlantic council" in lowercased_source_name:
        return "https://www.atlanticcouncil.org"

    return "https://www.google.com"

def extract_curated_top_trends(raw_intelligence_dictionary: Dict[str, Any], requested_limit: int = 10, category_slug: Optional[str] = None) -> List[Dict[str, Any]]:
    # Curates top trends tailored specifically to the active or requested category domain
    curated_trends_list = []
    seen_headlines_set = set()

    news_sources_intel_map = raw_intelligence_dictionary.get("news_sources_intel", {})
    if not news_sources_intel_map:
        return curated_trends_list

    clean_category_slug = str(category_slug or (category_manager.get_active_category_slug() if category_manager else "defence")).strip().lower()
    headline_metadata_lookup = raw_intelligence_dictionary.get("headline_sources_metadata", {})
    raw_clusters_lookup = raw_intelligence_dictionary.get("story_clusters", [])

    # Build a fast headline -> direct article URL map preferring specific article URLs over homepages
    cluster_article_url_map: Dict[str, str] = {}
    if isinstance(raw_clusters_lookup, list):
        for cluster_rec in raw_clusters_lookup:
            if not isinstance(cluster_rec, dict):
                continue
            for art_rec in cluster_rec.get("articles", []):
                if not isinstance(art_rec, dict):
                    continue
                art_title_key = str(art_rec.get("headline", "")).strip()
                art_url_candidate = str(art_rec.get("url", "")).strip()
                if not art_title_key or not art_url_candidate.startswith("http"):
                    continue
                if art_title_key not in cluster_article_url_map:
                    cluster_article_url_map[art_title_key] = art_url_candidate
                else:
                    existing_url = cluster_article_url_map[art_title_key]
                    if trends.is_homepage_or_section_url(existing_url) and not trends.is_homepage_or_section_url(art_url_candidate):
                        cluster_article_url_map[art_title_key] = art_url_candidate

    def resolve_specific_article_url_for_headline(headline_text: str, fallback_source_title: str) -> str:
        # 1. Check enriched cluster article map first (already canonicalized)
        cluster_url = cluster_article_url_map.get(headline_text, "")
        if cluster_url and not trends.is_homepage_or_section_url(cluster_url) and "news.google.com" not in cluster_url:
            return cluster_url

        # 2. Check headline_sources_metadata
        meta_url = ""
        if isinstance(headline_metadata_lookup, dict):
            meta_entry = headline_metadata_lookup.get(headline_text)
            if isinstance(meta_entry, dict):
                meta_url = str(meta_entry.get("url", "")).strip()
                if meta_url and "news.google.com" in meta_url:
                    meta_url = trends.resolve_canonical_article_url(meta_url, timeout_seconds=3.0)
        if meta_url and not trends.is_homepage_or_section_url(meta_url):
            return meta_url

        if cluster_url and not trends.is_homepage_or_section_url(cluster_url):
            return cluster_url

        return resolve_source_website_url(fallback_source_title)

    def attempt_add_headline(source_title: str, candidate_headline: str, category_name: str):
        if len(curated_trends_list) >= requested_limit:
            return
        if clean_category_slug == "defence" and "geo news world" in source_title.lower():
            return
        cleaned_text = candidate_headline.strip()
        if not is_genuine_news_headline(cleaned_text):
            return
        if cleaned_text in seen_headlines_set:
            return
        seen_headlines_set.add(cleaned_text)

        target_article_url = resolve_specific_article_url_for_headline(cleaned_text, source_title)
        resolved_category = get_source_category_label(source_title, fallback_label=category_name)
        current_rank_number = len(curated_trends_list) + 1
        curated_trends_list.append({
            "rank": current_rank_number,
            "headline": cleaned_text,
            "source_name": source_title,
            "source_url": target_article_url,
            "category": resolved_category
        })

    def find_matching_source_key(preferred_substrings: List[str], excluded_substrings: List[str] = []) -> str:
        for candidate_key in news_sources_intel_map.keys():
            lower_key = candidate_key.lower()
            has_excluded = False
            for excluded_item in excluded_substrings:
                if excluded_item in lower_key:
                    has_excluded = True
                    break
            if has_excluded:
                continue
            for preferred_item in preferred_substrings:
                if preferred_item in lower_key:
                    return candidate_key
        return ""

    if clean_category_slug == "sports":
        # Podium 1: ESPN or ESPNcricinfo
        espn_key = find_matching_source_key(["espn", "cricinfo"])
        if len(espn_key) > 0:
            h = news_sources_intel_map.get(espn_key, [])
            if len(h) > 0:
                attempt_add_headline(espn_key, h[0], "Tournament Headline")
        # Podium 2: Sky Sports or BBC Sport
        sky_key = find_matching_source_key(["sky sports", "bbc sport"])
        if len(sky_key) > 0:
            h = news_sources_intel_map.get(sky_key, [])
            if len(h) > 0:
                attempt_add_headline(sky_key, h[0], "Match Result")
        # Podium 3: Goal.com or The Athletic
        goal_key = find_matching_source_key(["goal.com", "the athletic", "marca"])
        if len(goal_key) > 0:
            h = news_sources_intel_map.get(goal_key, [])
            if len(h) > 0:
                attempt_add_headline(goal_key, h[0], "League Standing")

        priority_sources_list = ["formula 1", "atp tour", "wta", "nba", "cricbuzz", "dawn sport", "tribune", "reuters sports", "ap news sports"]
    elif clean_category_slug == "health":
        # Podium 1: WHO or CDC
        who_key = find_matching_source_key(["who", "cdc"])
        if len(who_key) > 0:
            h = news_sources_intel_map.get(who_key, [])
            if len(h) > 0:
                attempt_add_headline(who_key, h[0], "Public Health Alert")
        # Podium 2: The Lancet or NEJM
        lancet_key = find_matching_source_key(["the lancet", "nejm"])
        if len(lancet_key) > 0:
            h = news_sources_intel_map.get(lancet_key, [])
            if len(h) > 0:
                attempt_add_headline(lancet_key, h[0], "Clinical Trial")
        # Podium 3: NIH or BMJ
        nih_key = find_matching_source_key(["nih", "bmj", "medical news today"])
        if len(nih_key) > 0:
            h = news_sources_intel_map.get(nih_key, [])
            if len(h) > 0:
                attempt_add_headline(nih_key, h[0], "Therapeutic Study")

        priority_sources_list = ["stat news", "medscape", "mayo clinic", "fda", "jama", "nature medicine", "bbc news health"]
    elif clean_category_slug == "research":
        # Podium 1: Nature or Science
        nature_key = find_matching_source_key(["nature"])
        if len(nature_key) > 0:
            h = news_sources_intel_map.get(nature_key, [])
            if len(h) > 0:
                attempt_add_headline(nature_key, h[0], "Breakthrough Study")
        # Podium 2: Science Magazine or Phys.org
        sci_key = find_matching_source_key(["science", "phys.org"])
        if len(sci_key) > 0:
            h = news_sources_intel_map.get(sci_key, [])
            if len(h) > 0:
                attempt_add_headline(sci_key, h[0], "Peer-Reviewed Paper")
        # Podium 3: MIT Tech Review or Quanta
        mit_key = find_matching_source_key(["mit technology review", "quanta magazine", "eurekalert"])
        if len(mit_key) > 0:
            h = news_sources_intel_map.get(mit_key, [])
            if len(h) > 0:
                attempt_add_headline(mit_key, h[0], "Scientific Innovation")

        priority_sources_list = ["sciencedaily", "spacenews", "cern", "cell", "pnas", "arxiv", "biorxiv", "new scientist", "scientific american"]
    elif clean_category_slug == "finance":
        # Podium 1: Bloomberg or CNBC
        bloom_key = find_matching_source_key(["bloomberg", "cnbc"])
        if len(bloom_key) > 0:
            h = news_sources_intel_map.get(bloom_key, [])
            if len(h) > 0:
                attempt_add_headline(bloom_key, h[0], "Market Alert")
        # Podium 2: Financial Times or WSJ
        ft_key = find_matching_source_key(["financial times", "wall street journal", "wsj"])
        if len(ft_key) > 0:
            h = news_sources_intel_map.get(ft_key, [])
            if len(h) > 0:
                attempt_add_headline(ft_key, h[0], "Financial Intelligence")
        # Podium 3: MarketWatch or Business Recorder
        mw_key = find_matching_source_key(["marketwatch", "business recorder", "brecorder"])
        if len(mw_key) > 0:
            h = news_sources_intel_map.get(mw_key, [])
            if len(h) > 0:
                attempt_add_headline(mw_key, h[0], "Economic Movement")

        priority_sources_list = ["investing.com", "yahoo finance", "fortune", "forbes", "seeking alpha", "barron", "coindesk", "reuters business", "bbc business"]
    elif clean_category_slug == "technology":
        # Podium 1: TechCrunch or The Verge
        tc_key = find_matching_source_key(["techcrunch", "the verge"])
        if len(tc_key) > 0:
            h = news_sources_intel_map.get(tc_key, [])
            if len(h) > 0:
                attempt_add_headline(tc_key, h[0], "Tech Innovation")
        # Podium 2: Ars Technica or Wired
        ars_key = find_matching_source_key(["ars technica", "wired"])
        if len(ars_key) > 0:
            h = news_sources_intel_map.get(ars_key, [])
            if len(h) > 0:
                attempt_add_headline(ars_key, h[0], "Computing Breakthrough")
        # Podium 3: BleepingComputer or The Hacker News
        sec_key = find_matching_source_key(["bleepingcomputer", "the hacker news"])
        if len(sec_key) > 0:
            h = news_sources_intel_map.get(sec_key, [])
            if len(h) > 0:
                attempt_add_headline(sec_key, h[0], "Cyber Defense Alert")

        priority_sources_list = ["venturebeat", "zdnet", "tom's hardware", "siliconangle", "9to5mac", "the register", "cnet", "bbc technology", "reuters technology"]
    elif clean_category_slug == "entertainment":
        # Podium 1: Variety or The Hollywood Reporter
        var_key = find_matching_source_key(["variety", "hollywood reporter"])
        if len(var_key) > 0:
            h = news_sources_intel_map.get(var_key, [])
            if len(h) > 0:
                attempt_add_headline(var_key, h[0], "Cinema Lead")
        # Podium 2: Deadline or IGN
        dl_key = find_matching_source_key(["deadline", "ign"])
        if len(dl_key) > 0:
            h = news_sources_intel_map.get(dl_key, [])
            if len(h) > 0:
                attempt_add_headline(dl_key, h[0], "Entertainment Headline")
        # Podium 3: Billboard or Rolling Stone or GameSpot
        bb_key = find_matching_source_key(["billboard", "rolling stone", "gamespot"])
        if len(bb_key) > 0:
            h = news_sources_intel_map.get(bb_key, [])
            if len(h) > 0:
                attempt_add_headline(bb_key, h[0], "Culture Feature")

        priority_sources_list = ["polygon", "screenrant", "collider", "indiewire", "pc gamer", "nme", "pitchfork", "bbc entertainment", "dawn images"]
    else:
        # Dynamic Latest Trending Defence Curation (No hardcoded podiums or stale/off-topic leaks)
        headline_metadata_map = raw_intelligence_dictionary.get("headline_sources_metadata", {})
        story_clusters_list = raw_intelligence_dictionary.get("story_clusters", [])
        collected_at_iso = str(raw_intelligence_dictionary.get("collected_at", "")).strip()

        def parse_iso_timestamp_seconds(iso_text: str) -> float:
            if not iso_text:
                return 0.0
            try:
                normalized_iso = str(iso_text).strip().replace("Z", "+00:00")
                parsed_dt = datetime.fromisoformat(normalized_iso)
                return parsed_dt.timestamp()
            except Exception:
                return 0.0

        reference_timestamp_seconds = parse_iso_timestamp_seconds(collected_at_iso)
        if reference_timestamp_seconds <= 0.0:
            reference_timestamp_seconds = time.time()

        stale_or_portal_markers = [
            "joe biden", "70 million years", " - india ministry of defence",
            "department of defence -", "ministry of defence -",
            "virus cases", "subway attack", "press secretary", "communications adviser"
        ]
        urgent_defence_terms = [
            "airstrike", "airstrikes", "missile", "ballistic", "hypersonic", "drone",
            "attack", "strike", "killed", "martyred", "neutralised", "neutralized",
            "warship", "submarine", "nuclear", "incursion", "intercepted", "ceasefire",
            "terrorist", "terrorists", "operation", "troops", "sanctions", "houthi",
            "escalation", "retaliation", "summons", "deployed"
        ]
        premier_defence_outlets = [
            "reuters", "bbc", "ap news", "associated press", "dawn", "express tribune",
            "tribune", "geo tv", "geo news", "defense news", "breaking defense",
            "defense one", "war zone", "usni", "janes", "csis", "al jazeera",
            "national defence", "livefist", "the diplomat", "the news", "idrw",
            "indiandefensenews", "defencexp", "quwa", "firstpost", "ndtv"
        ]
        generic_stop_words = {
            "the", "and", "for", "with", "from", "that", "this", "over", "into",
            "after", "amid", "says", "said", "will", "have", "has", "are", "was",
            "were", "its", "their", "about", "more", "than", "near", "under", "latest"
        }

        def is_valid_latest_defence_headline(candidate_text: str) -> bool:
            cleaned_text = str(candidate_text or "").strip()
            if not is_genuine_news_headline(cleaned_text):
                return False
            lower_text = cleaned_text.lower()
            if trends.is_navigation_or_tagline_noise(cleaned_text):
                return False
            if trends.is_entertainment_or_lifestyle_noise(cleaned_text):
                return False
            if trends.is_historical_or_archival_analysis(cleaned_text):
                return False
            for blocked_marker in stale_or_portal_markers:
                if blocked_marker in lower_text:
                    return False
            if not trends.is_headline_relevant_to_category(cleaned_text, "defence"):
                return False
            return True

        def extract_significant_words(text_value: str) -> List[str]:
            alphanumeric_text = re.sub(r"[^a-z0-9\s]", " ", text_value.lower())
            words_list = []
            for single_word in alphanumeric_text.split():
                if len(single_word) >= 3 and single_word not in generic_stop_words:
                    if single_word not in words_list:
                        words_list.append(single_word)
            return words_list

        def are_headlines_near_duplicate(first_headline: str, second_headline: str) -> bool:
            words_a = extract_significant_words(first_headline)
            words_b = extract_significant_words(second_headline)
            if len(words_a) == 0 or len(words_b) == 0:
                return False
            shared_count = 0
            for word_item in words_a:
                if word_item in words_b:
                    shared_count = shared_count + 1
            min_len = min(len(words_a), len(words_b))
            return (shared_count / float(min_len)) >= 0.5 or shared_count >= 4

        def calculate_defence_trend_score(
            headline_text: str,
            source_name_text: str,
            distinct_sources_count: int,
            is_fresh_flag: bool,
            fresh_count: int,
            latest_ts_seconds: float
        ) -> int:
            score_value = distinct_sources_count * 220
            if is_fresh_flag:
                score_value = score_value + 400
            score_value = score_value + (fresh_count * 40)

            if latest_ts_seconds > 0.0:
                age_seconds = reference_timestamp_seconds - latest_ts_seconds
                if age_seconds <= 12 * 3600:
                    score_value = score_value + 200
                elif age_seconds <= 24 * 3600:
                    score_value = score_value + 100
                elif age_seconds > 72 * 3600:
                    score_value = score_value - 600

            lower_hl = headline_text.lower()
            for urgent_word in urgent_defence_terms:
                if urgent_word in lower_hl:
                    score_value = score_value + 180
                    break

            lower_src = source_name_text.lower()
            for outlet_word in premier_defence_outlets:
                if outlet_word in lower_src:
                    score_value = score_value + 120
                    break

            return score_value

        defence_candidates_list = []

        # 1. Candidates from live multi-source story clusters
        if isinstance(story_clusters_list, list):
            for cluster_entry in story_clusters_list:
                if not isinstance(cluster_entry, dict):
                    continue
                cluster_articles = cluster_entry.get("articles", [])
                chosen_headline = str(cluster_entry.get("representative_headline", "")).strip()
                chosen_source_name = ""
                chosen_article_url = ""
                newest_ts = 0.0
                cluster_is_fresh = bool(cluster_entry.get("is_fresh", False))
                distinct_sources_set = set()

                if isinstance(cluster_articles, list):
                    for art_entry in cluster_articles:
                        if not isinstance(art_entry, dict):
                            continue
                        art_src = str(art_entry.get("source_name", "")).strip()
                        if art_src:
                            distinct_sources_set.add(art_src.lower())
                        if art_entry.get("is_fresh"):
                            cluster_is_fresh = True
                        art_ts = parse_iso_timestamp_seconds(str(art_entry.get("first_seen_at", "")))
                        if art_ts > newest_ts:
                            newest_ts = art_ts
                        art_hl = str(art_entry.get("headline", "")).strip()
                        art_url_val = str(art_entry.get("url", "")).strip()
                        is_specific_art_url = art_url_val.startswith("http") and not trends.is_homepage_or_section_url(art_url_val)

                        if art_hl and is_valid_latest_defence_headline(art_hl):
                            # Prefer an article in the cluster that carries a direct, non-homepage article URL
                            chosen_has_specific_url = chosen_article_url.startswith("http") and not trends.is_homepage_or_section_url(chosen_article_url)
                            if not chosen_source_name or (not chosen_has_specific_url and is_specific_art_url):
                                if not is_valid_latest_defence_headline(chosen_headline) or (not chosen_has_specific_url and is_specific_art_url):
                                    chosen_headline = art_hl
                                chosen_source_name = art_src
                                if art_url_val.startswith("http"):
                                    chosen_article_url = art_url_val

                if not is_valid_latest_defence_headline(chosen_headline):
                    continue

                if not chosen_source_name:
                    raw_src_names = cluster_entry.get("source_names", [])
                    if isinstance(raw_src_names, list) and len(raw_src_names) > 0:
                        chosen_source_name = str(raw_src_names[0])
                    else:
                        chosen_source_name = "Defence Intelligence"

                raw_sources_len = len(cluster_entry.get("source_names", [])) if isinstance(cluster_entry.get("source_names", []), list) else 1
                distinct_count = max(len(distinct_sources_set), raw_sources_len, 1)
                fresh_count = int(cluster_entry.get("fresh_headlines_count", 1 if cluster_is_fresh else 0))

                candidate_score = calculate_defence_trend_score(
                    chosen_headline,
                    chosen_source_name,
                    distinct_count,
                    cluster_is_fresh,
                    fresh_count,
                    newest_ts
                )
                resolved_cluster_url = chosen_article_url
                if not resolved_cluster_url or trends.is_homepage_or_section_url(resolved_cluster_url):
                    resolved_cluster_url = resolve_specific_article_url_for_headline(chosen_headline, chosen_source_name)
                defence_candidates_list.append({
                    "headline": chosen_headline,
                    "source_name": chosen_source_name,
                    "source_url": resolved_cluster_url,
                    "category": "Trending Defence" if distinct_count >= 2 else "Breaking Defence",
                    "score": candidate_score,
                    "timestamp": newest_ts
                })

        # 2. Candidates from live news_sources_intel map
        for source_key_name, source_headlines_list in news_sources_intel_map.items():
            if not isinstance(source_headlines_list, list):
                continue
            for headline_text in source_headlines_list:
                cleaned_hl = str(headline_text or "").strip()
                if not is_valid_latest_defence_headline(cleaned_hl):
                    continue
                meta_info = headline_metadata_map.get(cleaned_hl, {}) if isinstance(headline_metadata_map, dict) else {}
                is_hl_fresh = bool(meta_info.get("is_new", False)) if isinstance(meta_info, dict) else False
                hl_ts = parse_iso_timestamp_seconds(str(meta_info.get("first_seen_at", ""))) if isinstance(meta_info, dict) else 0.0
                meta_url = str(meta_info.get("url", "")).strip() if isinstance(meta_info, dict) else ""
                candidate_score = calculate_defence_trend_score(
                    cleaned_hl,
                    source_key_name,
                    1,
                    is_hl_fresh,
                    1 if is_hl_fresh else 0,
                    hl_ts
                )
                resolved_hl_url = meta_url if (meta_url.startswith("http") and not trends.is_homepage_or_section_url(meta_url)) else resolve_specific_article_url_for_headline(cleaned_hl, source_key_name)
                defence_candidates_list.append({
                    "headline": cleaned_hl,
                    "source_name": source_key_name,
                    "source_url": resolved_hl_url,
                    "category": "Latest Defence",
                    "score": candidate_score,
                    "timestamp": hl_ts
                })

        # Procedural descending sort by trending score, then newest timestamp
        for outer_idx in range(len(defence_candidates_list)):
            for inner_idx in range(outer_idx + 1, len(defence_candidates_list)):
                outer_item = defence_candidates_list[outer_idx]
                inner_item = defence_candidates_list[inner_idx]
                if inner_item["score"] > outer_item["score"] or (
                    inner_item["score"] == outer_item["score"] and inner_item["timestamp"] > outer_item["timestamp"]
                ):
                    defence_candidates_list[outer_idx] = inner_item
                    defence_candidates_list[inner_idx] = outer_item

        for ranked_item in defence_candidates_list:
            if len(curated_trends_list) >= requested_limit:
                break
            candidate_hl = ranked_item["headline"]
            if candidate_hl in seen_headlines_set:
                continue
            is_near_dup = False
            for existing_trend in curated_trends_list:
                if are_headlines_near_duplicate(candidate_hl, existing_trend["headline"]):
                    is_near_dup = True
                    break
            if is_near_dup:
                continue
            seen_headlines_set.add(candidate_hl)
            curated_trends_list.append({
                "rank": len(curated_trends_list) + 1,
                "headline": candidate_hl,
                "source_name": ranked_item["source_name"],
                "source_url": ranked_item["source_url"],
                "category": ranked_item["category"]
            })

        return curated_trends_list

    for target_substring in priority_sources_list:
        if len(curated_trends_list) >= requested_limit:
            break
        for candidate_source_key in news_sources_intel_map.keys():
            if target_substring in candidate_source_key.lower():
                source_headlines = news_sources_intel_map.get(candidate_source_key, [])
                for headline_item in source_headlines:
                    initial_count = len(curated_trends_list)
                    attempt_add_headline(candidate_source_key, headline_item, "Trending Intelligence")
                    if len(curated_trends_list) > initial_count or len(curated_trends_list) >= requested_limit:
                        break
            if len(curated_trends_list) >= requested_limit:
                break

    # Final fallback pass: if still under requested_limit, add any remaining headlines
    for candidate_source_key in news_sources_intel_map.keys():
        if len(curated_trends_list) >= requested_limit:
            break
        source_headlines = news_sources_intel_map.get(candidate_source_key, [])
        for headline_item in source_headlines:
            if len(curated_trends_list) >= requested_limit:
                break
            attempt_add_headline(candidate_source_key, headline_item, "Global Intel")

    return curated_trends_list

def load_latest_keywords_dictionary(specific_run_identifier: Optional[int] = None, category_profile_name: Optional[str] = None) -> tuple[Optional[int], Dict[str, Any]]:
    # Loads keywords data from SQLite by run id or latest completed run with non-empty topics, falling back to keywords.json
    if specific_run_identifier is not None:
        run_record = get_pipeline_run_details(specific_run_identifier)
        if run_record and run_record.get("keywords_json"):
            try:
                parsed_keywords = json.loads(run_record["keywords_json"])
                run_cat = run_record.get("category_profile") or "defence"
                parsed_keywords = enrich_keywords_counts_consistently(parsed_keywords, category_slug=run_cat)
                return (specific_run_identifier, parsed_keywords)
            except Exception:
                pass

    # Pass 1: Strictly prefer the most recent COMPLETED run with non-empty topics
    all_runs_list = get_all_pipeline_runs(category_profile_name=category_profile_name)
    for run_summary in all_runs_list:
        if str(run_summary.get("status", "")).strip().lower() != "completed":
            continue
        run_record = get_pipeline_run_details(run_summary["id"])
        if run_record and run_record.get("keywords_json"):
            try:
                parsed_keywords = json.loads(run_record["keywords_json"])
                if parsed_keywords and isinstance(parsed_keywords.get("topics"), list) and len(parsed_keywords["topics"]) > 0:
                    run_cat = run_record.get("category_profile") or category_profile_name or "defence"
                    parsed_keywords = enrich_keywords_counts_consistently(parsed_keywords, category_slug=run_cat)
                    return (run_summary["id"], parsed_keywords)
            except Exception:
                pass

    # Pass 2: Fallback to any run with non-empty topics if zero completed runs exist
    for run_summary in all_runs_list:
        run_record = get_pipeline_run_details(run_summary["id"])
        if run_record and run_record.get("keywords_json"):
            try:
                parsed_keywords = json.loads(run_record["keywords_json"])
                if parsed_keywords and isinstance(parsed_keywords.get("topics"), list) and len(parsed_keywords["topics"]) > 0:
                    run_cat = run_record.get("category_profile") or category_profile_name or "defence"
                    parsed_keywords = enrich_keywords_counts_consistently(parsed_keywords, category_slug=run_cat)
                    return (run_summary["id"], parsed_keywords)
            except Exception:
                pass

    # Fallback to keywords.json file on disk (for defence or default)
    if (category_profile_name is None or category_profile_name == "defence") and os.path.exists(KEYWORDS_FILE_PATH):
        try:
            with open(KEYWORDS_FILE_PATH, "r", encoding="utf-8") as file_pointer:
                file_keywords_data = json.load(file_pointer)
                if file_keywords_data and isinstance(file_keywords_data.get("topics"), list) and len(file_keywords_data["topics"]) > 0:
                    fallback_cat = category_profile_name or "defence"
                    file_keywords_data = enrich_keywords_counts_consistently(file_keywords_data, category_slug=fallback_cat)
                    latest_run_id = all_runs_list[0]["id"] if len(all_runs_list) > 0 else None
                    return (latest_run_id, file_keywords_data)
        except Exception:
            pass

    return (None, {})

def load_latest_raw_sources_dictionary(specific_run_identifier: Optional[int] = None, category_profile_name: Optional[str] = None) -> tuple[Optional[int], Dict[str, Any]]:
    # Loads raw intelligence sources data from SQLite by run id or latest completed run, falling back to raw_sources.json
    if specific_run_identifier is not None:
        run_record = get_pipeline_run_details(specific_run_identifier)
        if run_record and run_record.get("raw_sources_json"):
            try:
                parsed_raw_sources = json.loads(run_record["raw_sources_json"])
                return (specific_run_identifier, parsed_raw_sources)
            except Exception:
                pass

    # Pass 1: Strictly prefer the most recent COMPLETED run with non-empty news/clusters
    all_runs_list = get_all_pipeline_runs(category_profile_name=category_profile_name)
    for run_summary in all_runs_list:
        if str(run_summary.get("status", "")).strip().lower() != "completed":
            continue
        run_record = get_pipeline_run_details(run_summary["id"])
        if run_record and run_record.get("raw_sources_json"):
            try:
                candidate_data = json.loads(run_record["raw_sources_json"])
                if has_meaningful_run_artifacts(candidate_data, None):
                    return (run_summary["id"], candidate_data)
            except Exception:
                pass

    # Pass 2: Fallback to any run with non-empty news/clusters
    for run_summary in all_runs_list:
        run_record = get_pipeline_run_details(run_summary["id"])
        if run_record and run_record.get("raw_sources_json"):
            try:
                candidate_data = json.loads(run_record["raw_sources_json"])
                if has_meaningful_run_artifacts(candidate_data, None):
                    return (run_summary["id"], candidate_data)
            except Exception:
                pass

    # Fallback to raw_sources.json file on disk (only for defence or default)
    if (category_profile_name is None or category_profile_name == "defence") and os.path.exists(RAW_SOURCES_FILE_PATH):
        try:
            with open(RAW_SOURCES_FILE_PATH, "r", encoding="utf-8") as file_pointer:
                file_raw_data = json.load(file_pointer)
                latest_run_id = all_runs_list[0]["id"] if len(all_runs_list) > 0 else None
                return (latest_run_id, file_raw_data)
        except Exception:
            pass

    return (None, {})

def check_topic_matches_filters(
    topic_item: Dict[str, Any],
    source_filter_string: Optional[str] = None,
    search_filter_string: Optional[str] = None,
    tier_filter_string: Optional[str] = None,
    category_filter_string: Optional[str] = None,
    topic_index: int = 0
) -> bool:
    # Verifies whether a topic item satisfies all supplied query filters.
    # Returns True only if every active filter condition is met.

    # 1. Check tier filter if provided (e.g. 'tier1', 'tier2', '1', '2')
    if tier_filter_string is not None and len(tier_filter_string.strip()) > 0:
        clean_tier_filter = tier_filter_string.strip().lower()
        topic_tier = topic_item.get("tier", 1)
        is_tier_1 = (topic_tier == 1 or topic_index < 13)
        if clean_tier_filter in ["tier1", "1", "top"] and not is_tier_1:
            return False
        if clean_tier_filter in ["tier2", "2"] and is_tier_1:
            return False

    # 2. Check category filter if provided (e.g. 'defence', 'general')
    if category_filter_string is not None and len(category_filter_string.strip()) > 0:
        clean_category_filter = category_filter_string.strip().lower()
        topic_category = str(topic_item.get("category", "")).strip().lower()
        if clean_category_filter != "all" and clean_category_filter not in topic_category:
            return False

    # 3. Check source outlet filter if provided (e.g. 'Dawn', 'The Hindu', 'pib.gov.in')
    if source_filter_string is not None and len(source_filter_string.strip()) > 0:
        clean_source_filter = source_filter_string.strip().lower()
        source_matched = False

        # Check primary source fields on the topic
        primary_source_name = str(topic_item.get("source_name", "")).lower()
        primary_source_url = str(topic_item.get("source_url", "")).lower()
        if clean_source_filter in primary_source_name or clean_source_filter in primary_source_url:
            source_matched = True

        # Check all multi-source references attached to this topic
        if not source_matched:
            extracted_sources_list = topic_item.get("sources", [])
            for extracted_source in extracted_sources_list:
                if isinstance(extracted_source, dict):
                    nested_source_name = str(extracted_source.get("source_name", "")).lower()
                    nested_source_url = str(extracted_source.get("url", "")).lower()
                    nested_title = str(extracted_source.get("title", "")).lower()
                    if clean_source_filter in nested_source_name or clean_source_filter in nested_source_url or clean_source_filter in nested_title:
                        source_matched = True
                        break

        if not source_matched:
            return False

    # 4. Check search term filter if provided (e.g. 'India', 'missile', 'Saudi')
    if search_filter_string is not None and len(search_filter_string.strip()) > 0:
        clean_search_query = search_filter_string.strip().lower()
        search_matched = False

        # Check headline label
        topic_label_text = str(topic_item.get("label", "")).lower()
        if clean_search_query in topic_label_text:
            search_matched = True

        # Check boolean query
        if not search_matched:
            boolean_query_text = str(topic_item.get("boolean_query", "")).lower()
            if clean_search_query in boolean_query_text:
                search_matched = True

        # Check individual keyword terms
        if not search_matched:
            keyword_terms_list = topic_item.get("terms", [])
            for single_term in keyword_terms_list:
                if clean_search_query in str(single_term).lower():
                    search_matched = True
                    break

        # Check source headlines and source titles
        if not search_matched:
            source_headline_text = str(topic_item.get("source_headline", "")).lower()
            if clean_search_query in source_headline_text:
                search_matched = True

        if not search_matched:
            extracted_sources_list = topic_item.get("sources", [])
            for extracted_source in extracted_sources_list:
                if isinstance(extracted_source, dict):
                    nested_title = str(extracted_source.get("title", "")).lower()
                    nested_url = str(extracted_source.get("url", "")).lower()
                    nested_name = str(extracted_source.get("source_name", "")).lower()
                    if clean_search_query in nested_title or clean_search_query in nested_url or clean_search_query in nested_name:
                        search_matched = True
                        break

        if not search_matched:
            return False

    return True

def build_flat_keywords_list(keywords_dictionary: Dict[str, Any]) -> List[str]:
    # Gathers all unique keyword terms across topics using case-insensitive deduplication
    # so API total_keywords matches count_unique_keywords_in_topics() and the UI 100%.
    flat_keywords_list = []
    seen_keywords_lower_set = set()

    topics_list = keywords_dictionary.get("topics", [])
    for topic_item in topics_list:
        terms_list = topic_item.get("terms", [])
        for term_string in terms_list:
            clean_term = str(term_string).strip()
            clean_term_lower = clean_term.lower()
            if len(clean_term_lower) > 0 and clean_term_lower not in seen_keywords_lower_set:
                seen_keywords_lower_set.add(clean_term_lower)
                flat_keywords_list.append(clean_term)

    return flat_keywords_list

@app.get("/api/trends")
@app.get("/api/trends/top")
@app.get("/api/pipeline/trends")
def get_top_trends_endpoint(
    limit: int = Query(default=10, ge=1, le=100, description="Number of top trends to return"),
    run_id: Optional[int] = Query(default=None, description="Optional pipeline run ID"),
    source: Optional[str] = Query(default=None, description="Filter top trends by source outlet name (e.g. 'Geo TV', 'Dawn', 'National Defence')"),
    search: Optional[str] = Query(default=None, description="Filter top trends containing keyword (e.g. 'India', 'missile')"),
    q: Optional[str] = Query(default=None, description="Alias for search query"),
    format: str = Query(default="json", description="Output format: 'json' or 'csv'"),
    category: Optional[str] = Query(default=None, description="Filter top trends by category profile")
):
    actual_run_id, raw_intelligence_data = load_latest_raw_sources_dictionary(specific_run_identifier=run_id, category_profile_name=category)

    if not raw_intelligence_data or not raw_intelligence_data.get("news_sources_intel"):
        raise HTTPException(status_code=404, detail="No trends data available. Please run the pipeline first.")

    # Request a larger pool of curated trends if filters are active so limit can be satisfied
    effective_search = search if search is not None else q
    clean_search = effective_search.strip().lower() if effective_search else ""
    clean_source = source.strip().lower() if source else ""

    pool_size = max(limit * 3, 50) if (clean_search or clean_source) else limit
    curated_trends = extract_curated_top_trends(raw_intelligence_data, requested_limit=pool_size, category_slug=category)

    # Procedural filtering loop
    filtered_trends = []
    for trend_item in curated_trends:
        trend_source = str(trend_item.get("source_name", "")).lower()
        trend_title = str(trend_item.get("headline", "") or trend_item.get("title", "")).lower()

        if clean_source and clean_source not in trend_source:
            continue
        if clean_search and clean_search not in trend_title and clean_search not in trend_source:
            continue

        filtered_trends.append(trend_item)
        if len(filtered_trends) >= limit:
            break

    updated_at_timestamp = raw_intelligence_data.get("collected_at", "")
    sources_count = len(raw_intelligence_data.get("news_sources_intel", {}))

    if format == "csv":
        csv_rows = ["Rank,Source Name,Category,Headline,Is Breaking,Source URL"]
        for rank_index in range(len(filtered_trends)):
            t_item = filtered_trends[rank_index]
            escaped_rank = str(rank_index + 1)
            escaped_source = str(t_item.get("source_name", "")).replace('"', '""')
            escaped_category = str(t_item.get("category", "")).replace('"', '""')
            escaped_headline = str(t_item.get("headline", "") or t_item.get("title", "")).replace('"', '""')
            is_breaking = str(t_item.get("is_live_breaking_banner", False))
            escaped_url = str(t_item.get("source_url", "") or t_item.get("url", "")).replace('"', '""')
            csv_rows.append(f'"{escaped_rank}","{escaped_source}","{escaped_category}","{escaped_headline}","{is_breaking}","{escaped_url}"')

        csv_content = "\n".join(csv_rows)
        export_basename = "top_trends"
        if effective_search:
            clean_search_filename = "".join(c for c in effective_search if c.isalnum() or c in ('-', '_')).strip()
            if clean_search_filename:
                export_basename = f"trends_{clean_search_filename}"
        elif source:
            clean_source_filename = "".join(c for c in source if c.isalnum() or c in ('-', '_')).strip()
            if clean_source_filename:
                export_basename = f"trends_{clean_source_filename}"

        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={export_basename}.csv"}
        )

    return {
        "run_id": actual_run_id,
        "total_trends": len(filtered_trends),
        "updated_at": updated_at_timestamp,
        "sources_consulted_count": sources_count,
        "filter_applied": {
            "source": source,
            "search": effective_search,
            "limit": limit
        },
        "trends": filtered_trends
    }

@app.get("/api/trends/csv")
def get_top_trends_csv_endpoint(
    limit: int = Query(default=20, ge=1, le=100, description="Number of top trends to return"),
    run_id: Optional[int] = Query(default=None, description="Optional pipeline run ID"),
    source: Optional[str] = Query(default=None, description="Filter top trends by source outlet name"),
    search: Optional[str] = Query(default=None, description="Filter top trends containing keyword"),
    q: Optional[str] = Query(default=None, description="Alias for search query")
):
    return get_top_trends_endpoint(
        limit=limit,
        run_id=run_id,
        source=source,
        search=search,
        q=q,
        format="csv"
    )

@app.get("/api/headlines")
@app.get("/api/pipeline/headlines")
def get_headlines_endpoint(
    run_id: Optional[int] = Query(default=None, description="Optional pipeline run ID"),
    source: Optional[str] = Query(default=None, description="Filter headlines by news outlet or publisher name (e.g. 'Dawn', 'The Hindu', 'Reuters')"),
    search: Optional[str] = Query(default=None, description="Filter headlines containing search query (e.g. 'India', 'defense')"),
    q: Optional[str] = Query(default=None, description="Alias for search query"),
    fresh_only: bool = Query(default=False, description="If true, returns only fresh/new articles ingested in this run"),
    limit: Optional[int] = Query(default=None, description="Maximum number of headlines to return"),
    format: str = Query(default="json", description="Output format: 'json' or 'csv'")
):
    # Returns all ingested news headlines across configured RSS and web news outlets,
    # with full filtering by news source publisher, search keyword query, and CSV export.
    actual_run_id, raw_sources_dictionary = load_latest_raw_sources_dictionary(specific_run_identifier=run_id)

    if not raw_sources_dictionary:
        raise HTTPException(status_code=404, detail="No news intelligence data found. Please run the pipeline first.")

    news_sources_intel = raw_sources_dictionary.get("news_sources_intel", {})
    headline_metadata_map = raw_sources_dictionary.get("headline_sources_metadata", {})

    effective_search_query = search if search is not None else q
    clean_search = effective_search_query.strip().lower() if effective_search_query else ""
    clean_source = source.strip().lower() if source else ""

    collected_headlines = []
    source_names_list = list(news_sources_intel.keys())

    for source_index in range(len(source_names_list)):
        current_source_name = source_names_list[source_index]

        # Check if source filter matches this outlet name
        if clean_source and clean_source not in current_source_name.lower():
            continue

        headlines_for_source = news_sources_intel.get(current_source_name, [])
        for headline_index in range(len(headlines_for_source)):
            headline_text = headlines_for_source[headline_index]

            # Check if search keyword matches headline text
            if clean_search and clean_search not in headline_text.lower():
                continue

            metadata_entry = headline_metadata_map.get(headline_text, {})
            is_article_fresh = bool(metadata_entry.get("is_new", False))
            first_seen_timestamp = metadata_entry.get("first_seen_at", "")

            # Filter by freshness if requested
            if fresh_only and not is_article_fresh:
                continue

            collected_headlines.append({
                "source_name": current_source_name,
                "headline": headline_text,
                "url": metadata_entry.get("url", ""),
                "first_seen_at": first_seen_timestamp,
                "is_fresh": is_article_fresh
            })

            # Check limit cap
            if limit is not None and limit > 0 and len(collected_headlines) >= limit:
                break

        if limit is not None and limit > 0 and len(collected_headlines) >= limit:
            break

    if format == "csv":
        csv_rows = ["Source Name,Headline,First Seen At,Is Fresh"]
        for headline_item in collected_headlines:
            escaped_source = str(headline_item.get("source_name", "")).replace('"', '""')
            escaped_headline = str(headline_item.get("headline", "")).replace('"', '""')
            first_seen = str(headline_item.get("first_seen_at", "")).replace('"', '""')
            is_fresh = str(headline_item.get("is_fresh", False))
            csv_rows.append(f'"{escaped_source}","{escaped_headline}","{first_seen}","{is_fresh}"')

        csv_content = "\n".join(csv_rows)

        # Dynamic filename reflecting the filter applied
        export_basename = "news_headlines"
        if effective_search_query:
            clean_search_filename = "".join(c for c in effective_search_query if c.isalnum() or c in ('-', '_')).strip()
            if clean_search_filename:
                export_basename = f"headlines_{clean_search_filename}"
        elif source:
            clean_source_filename = "".join(c for c in source if c.isalnum() or c in ('-', '_')).strip()
            if clean_source_filename:
                export_basename = f"headlines_{clean_source_filename}"

        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={export_basename}.csv"}
        )

    return {
        "run_id": actual_run_id,
        "total_headlines": len(collected_headlines),
        "filter_applied": {
            "source": source,
            "search": effective_search_query,
            "fresh_only": fresh_only,
            "limit": limit
        },
        "headlines": collected_headlines
    }


@app.get("/api/headlines/csv")
def get_headlines_csv_endpoint(
    run_id: Optional[int] = Query(default=None, description="Optional pipeline run ID"),
    source: Optional[str] = Query(default=None, description="Filter headlines by news outlet or publisher name"),
    search: Optional[str] = Query(default=None, description="Filter headlines containing search query"),
    q: Optional[str] = Query(default=None, description="Alias for search query"),
    fresh_only: bool = Query(default=False, description="If true, returns only fresh/new articles"),
    limit: Optional[int] = Query(default=None, description="Maximum number of headlines to return")
):
    return get_headlines_endpoint(
        run_id=run_id,
        source=source,
        search=search,
        q=q,
        fresh_only=fresh_only,
        limit=limit,
        format="csv"
    )

@app.get("/api/keywords")
@app.get("/api/pipeline/keywords")
def get_keywords_endpoint(
    run_id: Optional[int] = Query(default=None, description="Optional pipeline run ID"),
    source: Optional[str] = Query(default=None, description="Filter topics by news publisher or source domain (e.g. 'Dawn', 'The Hindu', 'pib.gov.in')"),
    search: Optional[str] = Query(default=None, description="Filter topics by search query (e.g. 'India', 'missile')"),
    q: Optional[str] = Query(default=None, description="Alias for search query"),
    tier: Optional[str] = Query(default=None, description="Filter by tier: 'tier1', 'tier2', 'all'"),
    category: Optional[str] = Query(default=None, description="Filter by category (e.g. 'defence', 'general')"),
    flat: bool = Query(default=False, description="If true, returns a flat list of keywords"),
    format: str = Query(default="json", description="Output format: 'json' or 'csv'"),
    max_terms: Optional[int] = Query(default=None, description="If set, limits how many keyword terms are returned per topic (e.g. max_terms=2)")
):
    run_identifier, keywords_data = load_latest_keywords_dictionary(specific_run_identifier=run_id, category_profile_name=category)

    if not keywords_data:
        raise HTTPException(status_code=404, detail="No keywords data found. Please run the pipeline first.")

    # Resolve combined search parameter
    effective_search_query = search if search is not None else q

    # Procedural filtering loop
    all_topics_in_data = keywords_data.get("topics", [])
    filtered_topics_list = []
    for topic_index in range(len(all_topics_in_data)):
        current_topic_item = all_topics_in_data[topic_index]
        is_topic_match = check_topic_matches_filters(
            topic_item=current_topic_item,
            source_filter_string=source,
            search_filter_string=effective_search_query,
            tier_filter_string=tier,
            category_filter_string=category,
            topic_index=topic_index
        )
        if is_topic_match:
            filtered_topics_list.append(current_topic_item)

    flat_keywords = build_flat_keywords_list({"topics": filtered_topics_list})

    if format == "csv":
        csv_rows = ["Topic Label,Category,Tier,Source Name,Source URL,Keyword Term"]
        for topic_item in filtered_topics_list:
            topic_label = topic_item.get("label", "").replace('"', '""')
            category_name = topic_item.get("category", "").replace('"', '""')
            tier_value = str(topic_item.get("tier", 1))

            # Collect unique source names and URLs across primary and multi-source references
            all_source_names = []
            all_source_urls = []
            primary_source_name = str(topic_item.get("source_name", "")).strip()
            primary_source_url = str(topic_item.get("source_url", "")).strip()
            if primary_source_name and primary_source_name not in all_source_names:
                all_source_names.append(primary_source_name)
            if primary_source_url and primary_source_url not in all_source_urls:
                all_source_urls.append(primary_source_url)

            for extracted_source in topic_item.get("sources", []):
                if isinstance(extracted_source, dict):
                    s_name = str(extracted_source.get("source_name", "")).strip()
                    s_url = str(extracted_source.get("url", "")).strip()
                    if s_name and s_name not in all_source_names:
                        all_source_names.append(s_name)
                    if s_url and s_url not in all_source_urls:
                        all_source_urls.append(s_url)

            combined_source_names = "; ".join(all_source_names).replace('"', '""')
            combined_source_urls = "; ".join(all_source_urls).replace('"', '""')

            all_terms_for_topic = topic_item.get("terms", [])

            # Respect max_terms cap in CSV output too
            if max_terms is not None and max_terms > 0:
                terms_to_write = all_terms_for_topic[:max_terms]
            else:
                terms_to_write = all_terms_for_topic

            for term_string in terms_to_write:
                escaped_term = term_string.replace('"', '""')
                csv_rows.append(f'"{topic_label}","{category_name}","{tier_value}","{combined_source_names}","{combined_source_urls}","{escaped_term}"')

        csv_content = "\n".join(csv_rows)

        # Dynamic filename reflecting active filters
        export_file_basename = "intelligence_keywords"
        if effective_search_query:
            clean_search_for_filename = "".join(c for c in effective_search_query if c.isalnum() or c in ('-', '_')).strip()
            if clean_search_for_filename:
                export_file_basename = f"keywords_{clean_search_for_filename}"
        elif source:
            clean_source_for_filename = "".join(c for c in source if c.isalnum() or c in ('-', '_')).strip()
            if clean_source_for_filename:
                export_file_basename = f"keywords_{clean_source_for_filename}"

        return PlainTextResponse(
            content=csv_content,
            media_type="text/csv",
            headers={"Content-Disposition": f"attachment; filename={export_file_basename}.csv"}
        )

    if flat:
        return {
            "run_id": run_identifier,
            "generated_at": keywords_data.get("generated_at", ""),
            "filter_applied": {
                "source": source,
                "search": effective_search_query,
                "tier": tier,
                "category": category
            },
            "total_keywords": len(flat_keywords),
            "keywords": flat_keywords
        }

    # Standard detailed JSON output
    formatted_topics = []
    topic_counter = 1
    for topic_item in filtered_topics_list:
        all_terms_for_topic = topic_item.get("terms", [])

        # Slice the terms list if the caller only wants a few keywords per topic
        if max_terms is not None and max_terms > 0:
            terms_to_return = all_terms_for_topic[:max_terms]
        else:
            terms_to_return = all_terms_for_topic

        formatted_topics.append({
            "topic_id": topic_counter,
            "label": topic_item.get("label", ""),
            "category": topic_item.get("category", ""),
            "tier": topic_item.get("tier", 1),
            "boolean_query": topic_item.get("boolean_query", ""),
            "terms": terms_to_return,
            "sample_tweets": topic_item.get("sample_tweets", []),
            "source_headline": topic_item.get("source_headline", ""),
            "source_name": topic_item.get("source_name", ""),
            "source_url": topic_item.get("source_url", ""),
            "sources": topic_item.get("sources", [])
        })
        topic_counter = topic_counter + 1

    return {
        "run_id": run_identifier,
        "generated_at": keywords_data.get("generated_at", ""),
        "filter_applied": {
            "source": source,
            "search": effective_search_query,
            "tier": tier,
            "category": category
        },
        "total_topics": len(formatted_topics),
        "total_keywords": len(flat_keywords),
        "topics": formatted_topics,
        "flat_keywords_list": flat_keywords
    }

@app.get("/api/keywords/csv")
def get_keywords_csv_endpoint(
    run_id: Optional[int] = Query(default=None, description="Optional pipeline run ID"),
    source: Optional[str] = Query(default=None, description="Filter by publisher or source domain"),
    search: Optional[str] = Query(default=None, description="Filter by search query"),
    q: Optional[str] = Query(default=None, description="Alias for search query"),
    tier: Optional[str] = Query(default=None, description="Filter by tier"),
    category: Optional[str] = Query(default=None, description="Filter by category"),
    max_terms: Optional[int] = Query(default=None, description="Max keyword terms per topic")
):
    return get_keywords_endpoint(
        run_id=run_id,
        source=source,
        search=search,
        q=q,
        tier=tier,
        category=category,
        flat=False,
        format="csv",
        max_terms=max_terms
    )

from app.backend.pipeline_runner import run_multi_country_pipeline_orchestrator

# ----------------- WEBSOCKET & PIPELINE EXECUTION -----------------

# Global pipeline execution handles
current_running_pipeline_task: Optional[asyncio.Task] = None
pipeline_cancellation_event: Optional[asyncio.Event] = None

# In-memory dictionary tracking live pipeline execution progress
current_pipeline_progress_state: Dict[str, Any] = {
    "is_running": False,
    "status": "idle",
    "phase": "Idle",
    "current_step": 0,
    "total_steps": 0,
    "progress_percentage": 0,
    "detail": "Pipeline is idle and ready to run.",
    "started_at": None,
    "finished_at": None
}

class PipelineStartRequest(BaseModel):
    countries: List[str] = ["Worldwide"]
    is_fresh_run: Optional[bool] = False
    category: Optional[str] = None

# Global pipeline recurring scheduler handles and in-memory state
current_running_pipeline_scheduler_task: Optional[asyncio.Task] = None
pipeline_scheduler_cancellation_event: Optional[asyncio.Event] = None
current_pipeline_scheduler_state: Dict[str, Any] = {
    "is_active": False,
    "interval_minutes": 30,
    "selected_countries": ["Worldwide"],
    "seconds_remaining": 0,
    "next_run_timestamp": None,
    "last_run_timestamp": None,
    "total_cycles_completed": 0,
    "is_pipeline_running_now": False,
    "quiet_hours_enabled": False,
    "quiet_hours_start": "01:00",
    "quiet_hours_end": "06:00",
    "is_in_quiet_hours": False
}

class PipelineScheduleStartRequest(BaseModel):
    interval_minutes: Optional[int] = 30
    countries: Optional[List[str]] = ["Worldwide"]
    quiet_hours_enabled: Optional[bool] = False
    quiet_hours_start: Optional[str] = "01:00"
    quiet_hours_end: Optional[str] = "06:00"

async def send_log_to_websockets(level_name: str, message_text: str):
    timestamp_string = datetime.now().strftime("%H:%M:%S")
    await broadcast_websocket_message({
        "type": "log",
        "level": level_name,
        "timestamp": timestamp_string,
        "message": message_text
    })

async def send_progress_to_websockets(
    phase_name: str,
    current_step_number: int,
    total_steps_count: int,
    detail_text: str,
    country_name: Optional[str] = None
):
    current_pipeline_progress_state["phase"] = phase_name
    current_pipeline_progress_state["current_step"] = current_step_number
    current_pipeline_progress_state["total_steps"] = total_steps_count
    current_pipeline_progress_state["detail"] = detail_text
    if total_steps_count > 0:
        computed_percentage = int((current_step_number / total_steps_count) * 100)
        current_pipeline_progress_state["progress_percentage"] = min(100, computed_percentage)

    await broadcast_websocket_message({
        "type": "progress",
        "phase": phase_name,
        "current_step": current_step_number,
        "total_steps": total_steps_count,
        "detail": detail_text,
        "country": country_name
    })

async def send_status_to_websockets(status_string: str):
    current_pipeline_progress_state["status"] = status_string
    if status_string == "running":
        current_pipeline_progress_state["is_running"] = True
    elif status_string in ["completed", "cancelled", "error", "idle"]:
        current_pipeline_progress_state["is_running"] = False

    await broadcast_websocket_message({
        "type": "status",
        "status": status_string
    })

async def send_result_to_websockets(result_dictionary: Dict[str, Any]):
    await broadcast_websocket_message({
        "type": "result",
        "data": result_dictionary
    })

def sanitize_backend_country_name(raw_country_name: str) -> str:
    # Sanitizes country input to prevent prompt injection and header manipulation
    if not raw_country_name:
        return "Worldwide"
    clean_country = str(raw_country_name).strip()
    clean_country = clean_country.replace("\n", " ").replace("\r", " ").replace("\t", " ")
    clean_country = re.sub(r'[^a-zA-Z0-9\s\-\(\)]', '', clean_country)
    clean_country = " ".join(clean_country.split())
    if len(clean_country) > 60:
        clean_country = clean_country[:60].strip()
    if len(clean_country) == 0:
        clean_country = "Worldwide"
    return clean_country


async def trigger_pipeline_job(
    countries_list: List[str],
    is_fresh_run: bool = False,
    category_profile_name: Optional[str] = None
):
    # Triggers pipeline job orchestrator, supporting both incremental updates and fresh standalone runs
    global current_running_pipeline_task, pipeline_cancellation_event

    if current_running_pipeline_task is not None and not current_running_pipeline_task.done():
        await send_log_to_websockets("WARN", "A pipeline execution is already in progress.")
        return {"status": "already_running"}

    # Sanitize country names to defend against indirect prompt injections
    sanitized_countries_list: List[str] = []
    for raw_country in countries_list:
        clean_country = sanitize_backend_country_name(raw_country)
        if clean_country not in sanitized_countries_list:
            sanitized_countries_list.append(clean_country)
    if len(sanitized_countries_list) == 0:
        sanitized_countries_list = ["Worldwide"]

    pipeline_cancellation_event = asyncio.Event()

    async def execute_task_wrapper():
        global current_running_pipeline_task
        current_pipeline_progress_state["is_running"] = True
        current_pipeline_progress_state["status"] = "running"
        current_pipeline_progress_state["phase"] = "Starting"
        current_pipeline_progress_state["detail"] = "Initializing intelligence gathering..."
        current_pipeline_progress_state["started_at"] = datetime.now().isoformat()
        current_pipeline_progress_state["finished_at"] = None

        try:
            await run_multi_country_pipeline_orchestrator(
                selected_countries_list=sanitized_countries_list,
                log_callback_function=send_log_to_websockets,
                progress_callback_function=send_progress_to_websockets,
                status_callback_function=send_status_to_websockets,
                result_callback_function=send_result_to_websockets,
                cancellation_event=pipeline_cancellation_event,
                is_fresh_run=is_fresh_run,
                category_profile_name=category_profile_name
            )
            current_pipeline_progress_state["status"] = "completed"
            current_pipeline_progress_state["phase"] = "Completed"
            current_pipeline_progress_state["detail"] = "Pipeline completed successfully."
            current_pipeline_progress_state["progress_percentage"] = 100
        except asyncio.CancelledError:
            mark_active_runs_cancelled("Cancelled by user")
            current_pipeline_progress_state["status"] = "cancelled"
            current_pipeline_progress_state["phase"] = "Cancelled"
            current_pipeline_progress_state["detail"] = "Pipeline was cancelled by user."
            await send_log_to_websockets("WARN", "Pipeline task was successfully aborted.")
            await send_status_to_websockets("cancelled")
        except Exception as unhandled_error:
            error_text = str(unhandled_error)
            if len(error_text.strip()) == 0:
                error_text = repr(unhandled_error)
            import traceback
            traceback.print_exc()
            mark_active_runs_cancelled(f"Failed: {error_text}")
            current_pipeline_progress_state["status"] = "error"
            current_pipeline_progress_state["phase"] = "Error"
            current_pipeline_progress_state["detail"] = error_text
            await send_log_to_websockets("ERROR", f"Unhandled pipeline exception: {error_text}")
            await send_status_to_websockets("error")
        finally:
            current_pipeline_progress_state["is_running"] = False
            current_pipeline_progress_state["finished_at"] = datetime.now().isoformat()
            current_running_pipeline_task = None

    current_running_pipeline_task = asyncio.create_task(execute_task_wrapper())
    return {"status": "started", "countries": countries_list, "is_fresh_run": is_fresh_run}

async def abort_pipeline_job():
    global current_running_pipeline_task, pipeline_cancellation_event
    global current_running_pipeline_scheduler_task, pipeline_scheduler_cancellation_event, current_pipeline_scheduler_state

    # If recurring scheduler is active, halt it as well so it does not restart
    if current_pipeline_scheduler_state["is_active"]:
        if pipeline_scheduler_cancellation_event is not None:
            pipeline_scheduler_cancellation_event.set()
        if current_running_pipeline_scheduler_task is not None and not current_running_pipeline_scheduler_task.done():
            current_running_pipeline_scheduler_task.cancel()
            current_running_pipeline_scheduler_task = None
        current_pipeline_scheduler_state["is_active"] = False
        current_pipeline_scheduler_state["is_pipeline_running_now"] = False
        current_pipeline_scheduler_state["seconds_remaining"] = 0
        current_pipeline_scheduler_state["next_run_timestamp"] = None
        await broadcast_websocket_message({
            "type": "pipeline_schedule_status",
            "data": current_pipeline_scheduler_state
        })

    if pipeline_cancellation_event is not None:
        pipeline_cancellation_event.set()

    if current_running_pipeline_task is not None and not current_running_pipeline_task.done():
        current_running_pipeline_task.cancel()
        current_running_pipeline_task = None

    current_pipeline_progress_state["is_running"] = False
    current_pipeline_progress_state["status"] = "cancelled"
    current_pipeline_progress_state["phase"] = "Cancelled"
    current_pipeline_progress_state["detail"] = "Pipeline cancellation requested."
    current_pipeline_progress_state["finished_at"] = datetime.now().isoformat()

    mark_active_runs_cancelled("Cancelled by user")
    await send_log_to_websockets("WARN", "Pipeline cancellation request processed.")
    await send_status_to_websockets("cancelled")
    return {"status": "cancelled"}

@app.get("/api/pipeline/status")
@app.get("/api/status")
def get_pipeline_status_endpoint():
    latest_run_id = None
    latest_run_finished_at = None
    latest_run_started_at = None
    latest_run_status = "idle"

    all_runs_list = get_all_pipeline_runs()
    if len(all_runs_list) > 0:
        latest_run_record = all_runs_list[0]
        latest_run_id = latest_run_record.get("id")
        latest_run_started_at = latest_run_record.get("started_at")
        latest_run_finished_at = latest_run_record.get("finished_at")
        latest_run_status = latest_run_record.get("status", "idle")

    # If the pipeline is not currently executing in memory, report the persistent run state
    reported_status = current_pipeline_progress_state["status"]
    reported_phase = current_pipeline_progress_state["phase"]
    reported_percentage = current_pipeline_progress_state["progress_percentage"]
    reported_detail = current_pipeline_progress_state["detail"]

    if not current_pipeline_progress_state["is_running"]:
        if latest_run_status in ["completed", "cancelled", "error"]:
            reported_status = latest_run_status
            if latest_run_status == "completed":
                reported_phase = "Completed"
                reported_percentage = 100
                reported_detail = "Pipeline completed successfully."
            elif latest_run_status == "cancelled":
                reported_phase = "Cancelled"
                reported_detail = "Pipeline execution was cancelled."
            elif latest_run_status == "error":
                reported_phase = "Error"

    # Determine cohesive start and finish timestamps so timestamps from different days/runs are never mixed
    if current_pipeline_progress_state["is_running"]:
        reported_started_at = current_pipeline_progress_state["started_at"]
        reported_finished_at = None
    elif current_pipeline_progress_state["started_at"] is not None and current_pipeline_progress_state["finished_at"] is not None:
        reported_started_at = current_pipeline_progress_state["started_at"]
        reported_finished_at = current_pipeline_progress_state["finished_at"]
    else:
        reported_started_at = latest_run_started_at
        reported_finished_at = latest_run_finished_at

    return {
        "is_running": current_pipeline_progress_state["is_running"],
        "status": reported_status,
        "current_phase": reported_phase,
        "current_step": current_pipeline_progress_state["current_step"],
        "total_steps": current_pipeline_progress_state["total_steps"],
        "progress_percentage": reported_percentage,
        "detail": reported_detail,
        "started_at": reported_started_at,
        "finished_at": reported_finished_at,
        "latest_run_id": latest_run_id,
        "latest_run_finished_at": latest_run_finished_at,
        "scheduler": current_pipeline_scheduler_state
    }

@app.post("/api/pipeline/start")
async def api_start_pipeline(request_payload: Optional[PipelineStartRequest] = None):
    # Starts pipeline run, honoring the is_fresh_run and category flags if specified
    target_countries = ["Worldwide"]
    is_fresh_run_requested = False
    category_requested = None
    if request_payload is not None:
        if request_payload.countries and len(request_payload.countries) > 0:
            target_countries = request_payload.countries
        if request_payload.is_fresh_run is not None:
            is_fresh_run_requested = bool(request_payload.is_fresh_run)
        if request_payload.category:
            category_requested = request_payload.category
    result = await trigger_pipeline_job(
        target_countries,
        is_fresh_run=is_fresh_run_requested,
        category_profile_name=category_requested
    )
    return result

@app.post("/api/pipeline/start/fresh")
@app.post("/api/pipeline/start-new")
async def api_start_fresh_pipeline(request_payload: Optional[PipelineStartRequest] = None):
    # Dedicated endpoint to trigger a fresh standalone pipeline execution saved alongside previous runs
    target_countries = ["Worldwide"]
    category_requested = None
    if request_payload is not None:
        if request_payload.countries and len(request_payload.countries) > 0:
            target_countries = request_payload.countries
        if request_payload.category:
            category_requested = request_payload.category
    result = await trigger_pipeline_job(
        target_countries,
        is_fresh_run=True,
        category_profile_name=category_requested
    )
    return result

@app.post("/api/pipeline/start/incremental")
async def api_start_incremental_pipeline(request_payload: Optional[PipelineStartRequest] = None):
    # Dedicated endpoint to trigger an incremental pipeline execution building on prior cached results
    target_countries = ["Worldwide"]
    category_requested = None
    if request_payload is not None:
        if request_payload.countries and len(request_payload.countries) > 0:
            target_countries = request_payload.countries
        if request_payload.category:
            category_requested = request_payload.category
    result = await trigger_pipeline_job(
        target_countries,
        is_fresh_run=False,
        category_profile_name=category_requested
    )
    return result

@app.post("/api/pipeline/cancel")
async def api_cancel_pipeline():
    result = await abort_pipeline_job()
    return result

def check_is_current_time_in_quiet_hours(start_time_string: str, end_time_string: str) -> bool:
    # Checks whether current local time falls between quiet hours start and end
    try:
        current_time_obj = datetime.now().time()
        start_time_obj = datetime.strptime(start_time_string.strip(), "%H:%M").time()
        end_time_obj = datetime.strptime(end_time_string.strip(), "%H:%M").time()

        if start_time_obj <= end_time_obj:
            return start_time_obj <= current_time_obj < end_time_obj
        else:
            # Range spans midnight (e.g. 23:00 to 06:00)
            return current_time_obj >= start_time_obj or current_time_obj < end_time_obj
    except Exception:
        return False

async def run_pipeline_scheduler_background_loop(
    interval_minutes: int,
    selected_countries: List[str],
    quiet_hours_enabled: bool = False,
    quiet_hours_start: str = "01:00",
    quiet_hours_end: str = "06:00"
):
    # Recurring background loop: runs pipeline, waits for finish, then counts down until next run
    global current_pipeline_scheduler_state, pipeline_scheduler_cancellation_event

    while not pipeline_scheduler_cancellation_event.is_set():
        # Step 1: Check quiet hours before launching a run
        is_quiet_now = False
        if quiet_hours_enabled:
            is_quiet_now = check_is_current_time_in_quiet_hours(quiet_hours_start, quiet_hours_end)

        current_pipeline_scheduler_state["is_in_quiet_hours"] = is_quiet_now

        if is_quiet_now:
            await send_log_to_websockets(
                "INFO",
                f"Scheduler: Quiet hours active ({quiet_hours_start} to {quiet_hours_end}). Pausing automated run for 15 minutes."
            )
            current_pipeline_scheduler_state["is_pipeline_running_now"] = False
            # Wait 15 minutes before re-checking quiet hours
            quiet_sleep_seconds = 15 * 60
            while quiet_sleep_seconds > 0 and not pipeline_scheduler_cancellation_event.is_set():
                await asyncio.sleep(1)
                quiet_sleep_seconds = quiet_sleep_seconds - 1
            continue

        # Step 2: Trigger the pipeline execution
        current_pipeline_scheduler_state["is_pipeline_running_now"] = True
        current_pipeline_scheduler_state["seconds_remaining"] = 0
        current_pipeline_scheduler_state["next_run_timestamp"] = None

        await broadcast_websocket_message({
            "type": "pipeline_schedule_status",
            "data": current_pipeline_scheduler_state
        })

        await send_log_to_websockets(
            "INFO",
            f"Scheduler: Triggering automated cycle #{current_pipeline_scheduler_state['total_cycles_completed'] + 1} for countries: {', '.join(selected_countries)}."
        )

        await trigger_pipeline_job(selected_countries)

        # Step 3: Wait for pipeline to finish before starting countdown timer
        await asyncio.sleep(2)
        while current_pipeline_progress_state.get("is_running", False):
            if pipeline_scheduler_cancellation_event.is_set():
                break
            await asyncio.sleep(1)

        if pipeline_scheduler_cancellation_event.is_set():
            break

        # Step 4: Record completion of cycle
        current_pipeline_scheduler_state["is_pipeline_running_now"] = False
        current_pipeline_scheduler_state["total_cycles_completed"] = current_pipeline_scheduler_state["total_cycles_completed"] + 1
        current_pipeline_scheduler_state["last_run_timestamp"] = datetime.now().isoformat()

        # Step 5: Calculate next run timestamp and countdown
        total_wait_seconds = interval_minutes * 60
        next_run_timestamp_seconds = datetime.now().timestamp() + total_wait_seconds
        next_run_iso_string = datetime.fromtimestamp(next_run_timestamp_seconds).isoformat()
        current_pipeline_scheduler_state["next_run_timestamp"] = next_run_iso_string
        current_pipeline_scheduler_state["seconds_remaining"] = total_wait_seconds

        await broadcast_websocket_message({
            "type": "pipeline_schedule_status",
            "data": current_pipeline_scheduler_state
        })

        # Step 6: Count down second-by-second
        remaining_seconds = total_wait_seconds
        while remaining_seconds > 0 and not pipeline_scheduler_cancellation_event.is_set():
            try:
                await asyncio.sleep(1)
            except asyncio.CancelledError:
                break
            remaining_seconds = remaining_seconds - 1
            current_pipeline_scheduler_state["seconds_remaining"] = remaining_seconds

            # Broadcast countdown tick to keep the UI timer synchronized
            await broadcast_websocket_message({
                "type": "pipeline_schedule_tick",
                "data": {
                    "is_active": True,
                    "interval_minutes": interval_minutes,
                    "seconds_remaining": remaining_seconds,
                    "next_run_timestamp": next_run_iso_string,
                    "total_cycles_completed": current_pipeline_scheduler_state["total_cycles_completed"],
                    "is_pipeline_running_now": False,
                    "is_in_quiet_hours": current_pipeline_scheduler_state["is_in_quiet_hours"]
                }
            })

    # Scheduler loop finished or stopped; clean up state
    current_pipeline_scheduler_state["is_active"] = False
    current_pipeline_scheduler_state["is_pipeline_running_now"] = False
    current_pipeline_scheduler_state["seconds_remaining"] = 0
    current_pipeline_scheduler_state["next_run_timestamp"] = None

    await broadcast_websocket_message({
        "type": "pipeline_schedule_status",
        "data": current_pipeline_scheduler_state
    })

@app.get("/api/pipeline/schedule/status")
def get_pipeline_schedule_status_endpoint():
    # Returns the current active recurring pipeline scheduler state
    return current_pipeline_scheduler_state

@app.post("/api/pipeline/schedule/start")
async def start_pipeline_schedule_endpoint(payload: Optional[PipelineScheduleStartRequest] = None):
    # Starts the recurring pipeline scheduler loop with specified interval and countries
    global current_running_pipeline_scheduler_task, pipeline_scheduler_cancellation_event
    global current_pipeline_scheduler_state

    if current_pipeline_scheduler_state["is_active"]:
        return {
            "status": "already_active",
            "message": "A recurring pipeline schedule is already active.",
            **current_pipeline_scheduler_state
        }

    interval_minutes = 30
    countries_to_run = ["Worldwide"]
    quiet_hours_enabled = False
    quiet_hours_start = "01:00"
    quiet_hours_end = "06:00"

    if payload is not None:
        if payload.interval_minutes and payload.interval_minutes > 0:
            interval_minutes = max(1, payload.interval_minutes)
        if payload.countries and len(payload.countries) > 0:
            countries_to_run = payload.countries
        if payload.quiet_hours_enabled is not None:
            quiet_hours_enabled = payload.quiet_hours_enabled
        if payload.quiet_hours_start:
            quiet_hours_start = payload.quiet_hours_start
        if payload.quiet_hours_end:
            quiet_hours_end = payload.quiet_hours_end

    pipeline_scheduler_cancellation_event = asyncio.Event()
    current_pipeline_scheduler_state["is_active"] = True
    current_pipeline_scheduler_state["interval_minutes"] = interval_minutes
    current_pipeline_scheduler_state["selected_countries"] = countries_to_run
    current_pipeline_scheduler_state["quiet_hours_enabled"] = quiet_hours_enabled
    current_pipeline_scheduler_state["quiet_hours_start"] = quiet_hours_start
    current_pipeline_scheduler_state["quiet_hours_end"] = quiet_hours_end
    current_pipeline_scheduler_state["seconds_remaining"] = 0
    current_pipeline_scheduler_state["next_run_timestamp"] = None
    current_pipeline_scheduler_state["total_cycles_completed"] = 0
    current_pipeline_scheduler_state["is_pipeline_running_now"] = False

    current_running_pipeline_scheduler_task = asyncio.create_task(
        run_pipeline_scheduler_background_loop(
            interval_minutes=interval_minutes,
            selected_countries=countries_to_run,
            quiet_hours_enabled=quiet_hours_enabled,
            quiet_hours_start=quiet_hours_start,
            quiet_hours_end=quiet_hours_end
        )
    )

    await broadcast_websocket_message({
        "type": "pipeline_schedule_status",
        "data": current_pipeline_scheduler_state
    })

    return {
        "status": "started",
        "message": f"Pipeline schedule started with {interval_minutes}m interval for {', '.join(countries_to_run)}.",
        **current_pipeline_scheduler_state
    }

@app.post("/api/pipeline/schedule/stop")
async def stop_pipeline_schedule_endpoint():
    # Stops the recurring pipeline schedule and resets countdown
    global current_running_pipeline_scheduler_task, pipeline_scheduler_cancellation_event
    global current_pipeline_scheduler_state

    if pipeline_scheduler_cancellation_event is not None:
        pipeline_scheduler_cancellation_event.set()

    if current_running_pipeline_scheduler_task is not None and not current_running_pipeline_scheduler_task.done():
        current_running_pipeline_scheduler_task.cancel()
        current_running_pipeline_scheduler_task = None

    current_pipeline_scheduler_state["is_active"] = False
    current_pipeline_scheduler_state["is_pipeline_running_now"] = False
    current_pipeline_scheduler_state["seconds_remaining"] = 0
    current_pipeline_scheduler_state["next_run_timestamp"] = None

    await broadcast_websocket_message({
        "type": "pipeline_schedule_status",
        "data": current_pipeline_scheduler_state
    })

    return {
        "status": "stopped",
        "message": "Pipeline recurring schedule stopped.",
        **current_pipeline_scheduler_state
    }

@app.websocket("/ws/pipeline")
async def pipeline_websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    active_websocket_connections.append(websocket)

    # Send initial welcome log
    current_time_string = datetime.now().strftime("%H:%M:%S")
    await websocket.send_text(json.dumps({
        "type": "log",
        "level": "INFO",
        "timestamp": current_time_string,
        "message": "Connected to Browser Agent live telemetry stream."
    }))

    try:
        while True:
            raw_text = await websocket.receive_text()
            try:
                command_payload = json.loads(raw_text)
                command_action = command_payload.get("action")

                if command_action == "start":
                    selected_countries = command_payload.get("countries", ["Worldwide"])
                    is_fresh_run_requested = bool(command_payload.get("is_fresh_run", False))
                    category_profile_requested = command_payload.get("category", None)
                    await trigger_pipeline_job(
                        selected_countries,
                        is_fresh_run=is_fresh_run_requested,
                        category_profile_name=category_profile_requested
                    )

                elif command_action == "cancel":
                    await abort_pipeline_job()

            except Exception as parse_error:
                await websocket.send_text(json.dumps({
                    "type": "log",
                    "level": "ERROR",
                    "timestamp": datetime.now().strftime("%H:%M:%S"),
                    "message": f"Invalid command message: {str(parse_error)}"
                }))
    except WebSocketDisconnect:
        if websocket in active_websocket_connections:
            active_websocket_connections.remove(websocket)


@app.websocket("/ws/cookies/live-login")
async def live_x_cookie_login_websocket_endpoint(
    websocket: WebSocket,
    account_name: str = Query(default="account_default")
):
    # Streams an interactive headless Chromium session pointed at https://x.com/i/flow/login
    # directly into a browser tab (works cleanly inside Firefox on Linux, Docker, or remote servers
    # with zero X11 forwarding required). Automatically captures, normalizes, and saves long-lived
    # X.com session cookies the moment the user finishes signing in.
    await websocket.accept()

    from browser_use import Browser
    from browser_use.browser.profile import ProxySettings

    safe_account_name = cookie_manager.sanitize_account_name_for_filename(account_name)
    viewport_width_px = 1080
    viewport_height_px = 760

    async def send_ws_json(payload_dict: Dict[str, Any]) -> bool:
        try:
            await websocket.send_text(json.dumps(payload_dict))
            return True
        except Exception:
            return False

    await send_ws_json({
        "type": "status",
        "status": "launching",
        "message": f"Starting interactive X.com sign-in browser for '{safe_account_name}'..."
    })

    browser_launch_args = [
        "--disable-blink-features=AutomationControlled",
        "--no-sandbox",
        "--disable-infobars",
        "--disable-dev-shm-usage",
        f"--window-size={viewport_width_px},{viewport_height_px}"
    ]
    browser_config: Dict[str, Any] = {
        "headless": True,
        "user_data_dir": None,
        "args": browser_launch_args,
        "user_agent": cookie_manager.CONSISTENT_X_BROWSER_USER_AGENT
    }

    system_chrome_path = trends.find_system_chrome_executable_path()
    if system_chrome_path and os.path.exists(system_chrome_path):
        browser_config["executable_path"] = system_chrome_path

    active_proxy_config = trends.get_configured_proxy_settings()
    if active_proxy_config.get("is_enabled"):
        browser_config["proxy"] = ProxySettings(
            server=active_proxy_config["proxy_server"],
            bypass=active_proxy_config["proxy_bypass"]
        )

    browser_instance = Browser(**browser_config)
    session_stop_event = asyncio.Event()
    interaction_activity_timestamp = {"last": time.time()}
    frame_stream_task = None
    login_watcher_task = None

    # Standard special-key virtual key code mapping for CDP Input.dispatchKeyEvent
    special_key_codes_map = {
        "Enter": (13, "Enter", "\r"),
        "Backspace": (8, "Backspace", ""),
        "Tab": (9, "Tab", ""),
        "Escape": (27, "Escape", ""),
        "ArrowLeft": (37, "ArrowLeft", ""),
        "ArrowUp": (38, "ArrowUp", ""),
        "ArrowRight": (39, "ArrowRight", ""),
        "ArrowDown": (40, "ArrowDown", ""),
        "Delete": (46, "Delete", ""),
        "Home": (36, "Home", ""),
        "End": (35, "End", ""),
        "PageUp": (33, "PageUp", ""),
        "PageDown": (34, "PageDown", ""),
        " ": (32, "Space", " ")
    }

    try:
        await browser_instance.start()
        try:
            await browser_instance._cdp_set_viewport(viewport_width_px, viewport_height_px)
        except Exception:
            pass

        await send_ws_json({
            "type": "status",
            "status": "navigating",
            "message": "Opening https://x.com/i/flow/login..."
        })

        await browser_instance.navigate_to("https://x.com/i/flow/login")
        await asyncio.sleep(1.5)

        await send_ws_json({
            "type": "status",
            "status": "ready",
            "message": "Sign in to X.com below. Your cookies will be saved automatically once logged in."
        })

        async def stream_browser_frames_loop():
            last_frame_digest = ""
            while not session_stop_event.is_set():
                try:
                    cdp_session = await browser_instance.get_or_create_cdp_session(target_id=None)
                    screenshot_resp = await asyncio.wait_for(
                        cdp_session.cdp_client.send.Page.captureScreenshot(
                            params={"format": "jpeg", "quality": 76},
                            session_id=cdp_session.session_id
                        ),
                        timeout=4.0
                    )
                    base64_frame_data = screenshot_resp.get("data", "") if isinstance(screenshot_resp, dict) else ""
                    if base64_frame_data:
                        # Lightweight dedupe check so idle screens do not saturate bandwidth
                        frame_digest = f"{len(base64_frame_data)}:{base64_frame_data[:48]}:{base64_frame_data[-48:]}"
                        if frame_digest != last_frame_digest:
                            last_frame_digest = frame_digest
                            current_url_str = ""
                            try:
                                active_page = await browser_instance.get_current_page()
                                if active_page is not None:
                                    current_url_str = str(await active_page.evaluate("() => window.location.href"))
                            except Exception:
                                current_url_str = ""

                            sent_ok = await send_ws_json({
                                "type": "frame",
                                "data": base64_frame_data,
                                "width": viewport_width_px,
                                "height": viewport_height_px,
                                "url": current_url_str
                            })
                            if not sent_ok:
                                session_stop_event.set()
                                break
                except Exception:
                    pass

                # Stream faster right after user clicks/types, slower when idle
                seconds_since_input = time.time() - interaction_activity_timestamp["last"]
                sleep_interval = 0.22 if seconds_since_input < 4.0 else 0.55
                await asyncio.sleep(sleep_interval)

        async def watch_for_x_login_completion():
            while not session_stop_event.is_set():
                await asyncio.sleep(2.0)
                if session_stop_event.is_set():
                    break
                try:
                    live_cookies = await browser_instance._cdp_get_cookies()
                    has_auth_token = False
                    has_ct0 = False
                    for single_cookie in live_cookies:
                        if not isinstance(single_cookie, dict):
                            continue
                        c_domain = str(single_cookie.get("domain", "")).lower()
                        c_name = str(single_cookie.get("name", ""))
                        c_val = str(single_cookie.get("value", "")).strip()
                        if ("x.com" in c_domain or "twitter.com" in c_domain) and len(c_val) > 0:
                            if c_name == "auth_token":
                                has_auth_token = True
                            elif c_name == "ct0":
                                has_ct0 = True

                    if not (has_auth_token and has_ct0):
                        continue

                    is_dom_authenticated = await trends.check_is_x_logged_in(browser_instance)
                    current_url_lower = ""
                    try:
                        active_page = await browser_instance.get_current_page()
                        if active_page is not None:
                            current_url_lower = str(await active_page.evaluate("() => window.location.href")).lower()
                    except Exception:
                        current_url_lower = ""

                    is_past_login_screen = (
                        is_dom_authenticated
                        or (
                            "x.com" in current_url_lower
                            and "/login" not in current_url_lower
                            and "/i/flow/login" not in current_url_lower
                            and "mode=login" not in current_url_lower
                        )
                    )
                    if not is_past_login_screen:
                        continue

                    # Allow 2 seconds for X.com to finish setting post-login cookies and profile DOM
                    await asyncio.sleep(2.0)

                    # Extract logged-in handle and display name if visible in DOM
                    detected_account_label = ""
                    try:
                        active_page = await browser_instance.get_current_page()
                        if active_page is not None:
                            account_dom_info = await active_page.evaluate("""
                                () => {
                                    const profile_link = document.querySelector('[data-testid="AppTabBar_Profile_Link"]');
                                    const href = profile_link ? profile_link.getAttribute('href') : '';
                                    const switcher = document.querySelector('[data-testid="SideNav_AccountSwitcher_Button"]');
                                    const text = switcher ? switcher.innerText : '';
                                    return { href: href, text: text };
                                }
                            """)
                            if isinstance(account_dom_info, str):
                                try:
                                    account_dom_info = json.loads(account_dom_info)
                                except Exception:
                                    account_dom_info = {}
                            if isinstance(account_dom_info, dict):
                                raw_href = str(account_dom_info.get("href", "")).strip().lstrip("/")
                                raw_text = str(account_dom_info.get("text", "")).strip().replace("\n", " ")
                                if raw_href:
                                    detected_account_label = f"@{raw_href}"
                                    if raw_text and raw_href.lower() not in raw_text.lower():
                                        detected_account_label = f"{raw_text} (@{raw_href})"
                                elif raw_text:
                                    detected_account_label = raw_text
                    except Exception:
                        pass

                    # Capture final fresh cookie set after post-login stabilization
                    final_live_cookies = await browser_instance._cdp_get_cookies()
                    save_result = cookie_manager.save_normalized_cookies_atomically(
                        raw_account_name=safe_account_name,
                        cookies_list=final_live_cookies,
                        detected_account=detected_account_label
                    )

                    # Activate the newly saved account immediately in SQLite and .env
                    new_relative_path = save_result.get("relative_path", "")
                    if new_relative_path:
                        update_setting_value("x_cookie_file_path", new_relative_path)
                        sync_settings_to_env_file({"x_cookie_file_path": new_relative_path})

                    await send_ws_json({
                        "type": "login_success",
                        "message": (
                            f"Signed in{(' as ' + detected_account_label) if detected_account_label else ''}! "
                            f"Saved {save_result.get('x_cookies_count', 0)} long-lived X.com cookies to {save_result.get('file_name', '')}."
                        ),
                        "result": save_result,
                        "settings": get_all_settings()
                    })
                    session_stop_event.set()
                    break
                except Exception:
                    pass

        frame_stream_task = asyncio.create_task(stream_browser_frames_loop())
        login_watcher_task = asyncio.create_task(watch_for_x_login_completion())

        # Receive and forward user mouse/keyboard actions from Firefox to headless Chromium via CDP
        while not session_stop_event.is_set():
            try:
                raw_ws_message = await asyncio.wait_for(websocket.receive_text(), timeout=1.0)
            except asyncio.TimeoutError:
                continue
            except WebSocketDisconnect:
                session_stop_event.set()
                break

            try:
                input_payload = json.loads(raw_ws_message)
            except Exception:
                continue

            action_type = str(input_payload.get("type", "")).strip()
            interaction_activity_timestamp["last"] = time.time()

            try:
                cdp_session = await browser_instance.get_or_create_cdp_session(target_id=None)

                if action_type == "mouse_move":
                    x_pos = float(input_payload.get("x", 0))
                    y_pos = float(input_payload.get("y", 0))
                    await cdp_session.cdp_client.send.Input.dispatchMouseEvent(
                        params={"type": "mouseMoved", "x": x_pos, "y": y_pos},
                        session_id=cdp_session.session_id
                    )

                elif action_type == "mouse_down":
                    x_pos = float(input_payload.get("x", 0))
                    y_pos = float(input_payload.get("y", 0))
                    button_name = str(input_payload.get("button", "left"))
                    click_count = int(input_payload.get("clickCount", 1))
                    await cdp_session.cdp_client.send.Input.dispatchMouseEvent(
                        params={
                            "type": "mousePressed",
                            "x": x_pos,
                            "y": y_pos,
                            "button": button_name,
                            "clickCount": click_count
                        },
                        session_id=cdp_session.session_id
                    )

                elif action_type == "mouse_up":
                    x_pos = float(input_payload.get("x", 0))
                    y_pos = float(input_payload.get("y", 0))
                    button_name = str(input_payload.get("button", "left"))
                    click_count = int(input_payload.get("clickCount", 1))
                    await cdp_session.cdp_client.send.Input.dispatchMouseEvent(
                        params={
                            "type": "mouseReleased",
                            "x": x_pos,
                            "y": y_pos,
                            "button": button_name,
                            "clickCount": click_count
                        },
                        session_id=cdp_session.session_id
                    )

                elif action_type == "wheel":
                    x_pos = float(input_payload.get("x", viewport_width_px / 2))
                    y_pos = float(input_payload.get("y", viewport_height_px / 2))
                    delta_x = float(input_payload.get("deltaX", 0))
                    delta_y = float(input_payload.get("deltaY", 0))
                    await cdp_session.cdp_client.send.Input.dispatchMouseEvent(
                        params={
                            "type": "mouseWheel",
                            "x": x_pos,
                            "y": y_pos,
                            "deltaX": delta_x,
                            "deltaY": delta_y
                        },
                        session_id=cdp_session.session_id
                    )

                elif action_type == "key_down":
                    key_name = str(input_payload.get("key", ""))
                    if key_name in special_key_codes_map:
                        vk_code, code_str, text_str = special_key_codes_map[key_name]
                        key_params: Dict[str, Any] = {
                            "type": "rawKeyDown",
                            "key": key_name,
                            "code": code_str,
                            "windowsVirtualKeyCode": vk_code,
                            "nativeVirtualKeyCode": vk_code
                        }
                        if text_str:
                            key_params["text"] = text_str
                            key_params["unmodifiedText"] = text_str
                        await cdp_session.cdp_client.send.Input.dispatchKeyEvent(
                            params=key_params,
                            session_id=cdp_session.session_id
                        )
                        if text_str:
                            await cdp_session.cdp_client.send.Input.dispatchKeyEvent(
                                params={"type": "char", "text": text_str, "unmodifiedText": text_str},
                                session_id=cdp_session.session_id
                            )
                        await cdp_session.cdp_client.send.Input.dispatchKeyEvent(
                            params={
                                "type": "keyUp",
                                "key": key_name,
                                "code": code_str,
                                "windowsVirtualKeyCode": vk_code,
                                "nativeVirtualKeyCode": vk_code
                            },
                            session_id=cdp_session.session_id
                        )
                    elif len(key_name) == 1:
                        # Using Input.insertText guarantees reliable typing of symbols, emails, and passwords
                        # across Firefox, Linux layouts, and RustDesk remote keyboards.
                        await cdp_session.cdp_client.send.Input.insertText(
                            params={"text": key_name},
                            session_id=cdp_session.session_id
                        )

                elif action_type == "insert_text":
                    text_to_insert = str(input_payload.get("text", ""))
                    if len(text_to_insert) > 0:
                        await cdp_session.cdp_client.send.Input.insertText(
                            params={"text": text_to_insert},
                            session_id=cdp_session.session_id
                        )

                elif action_type == "select_all":
                    await cdp_session.cdp_client.send.Input.dispatchKeyEvent(
                        params={
                            "type": "rawKeyDown",
                            "key": "a",
                            "code": "KeyA",
                            "modifiers": 2,
                            "windowsVirtualKeyCode": 65,
                            "nativeVirtualKeyCode": 65,
                            "commands": ["selectAll"]
                        },
                        session_id=cdp_session.session_id
                    )
                    await cdp_session.cdp_client.send.Input.dispatchKeyEvent(
                        params={
                            "type": "keyUp",
                            "key": "a",
                            "code": "KeyA",
                            "modifiers": 2,
                            "windowsVirtualKeyCode": 65,
                            "nativeVirtualKeyCode": 65
                        },
                        session_id=cdp_session.session_id
                    )

                elif action_type == "reload":
                    await browser_instance.navigate_to("https://x.com/i/flow/login")

                elif action_type == "navigate":
                    requested_url = str(input_payload.get("url", "")).strip()
                    # Restrict remote navigation strictly to X.com / Twitter.com for security
                    if requested_url.startswith("https://x.com/") or requested_url.startswith("https://twitter.com/"):
                        await browser_instance.navigate_to(requested_url)

                elif action_type == "close":
                    session_stop_event.set()
                    break

            except Exception:
                pass

    except WebSocketDisconnect:
        session_stop_event.set()
    except Exception as live_login_error:
        await send_ws_json({
            "type": "error",
            "message": f"Interactive X.com login error: {str(live_login_error)}"
        })
    finally:
        session_stop_event.set()
        for bg_task in [frame_stream_task, login_watcher_task]:
            if bg_task is not None and not bg_task.done():
                bg_task.cancel()
        try:
            await browser_instance.close()
        except Exception:
            pass
        try:
            await websocket.close()
        except Exception:
            pass
