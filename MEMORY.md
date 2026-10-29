# AGY Session & Project Memory (`MEMORY.md`)

> **Note for AGY**: Read this file once at the start of a session or when first entering the project to load full operational context. Do not re-read this file on every subsequent instruction unless specifically requested.

---

## 1. Project Overview

- **Name**: `browser-agent`
- **Purpose**: Autonomous web browsing tasks executed via the [`browser-use`](https://github.com/browser-use/browser-use) Python library connected to a local vLLM instance serving a vision language model (`qwen3-vl`).
- **Core Strategy**: Uses an OpenAI-compatible API endpoint provided by local vLLM. DOM text-based interaction is prioritized (`use_vision=False`) to reduce token consumption and speed up local inference.

---

## 2. Directory Structure & Key Files

```text
browser-agent/
├── main.py              # Main entry point; initializes BrowserProfile, LLM, and Agent
├── trends.py            # Multi-source hot news & 20-keyword extraction engine
├── countries.json       # Country list configuration (slugs, tiers, home country)
├── sources.json         # Centralized list of all news feeds, topics, and RSS URLs
├── raw_sources.json     # Intermediate raw intelligence digest (Dawn, Tribune, X tweets, Defense News)
├── keywords.json        # Final single keyword output matching schema
├── KEYWORDS.md          # Architecture & plan for the Hot News Keyword Engine
├── requirements.txt     # Locked Python package dependencies
├── .env                 # Environment variables (model endpoints, headless settings)
├── .venv/               # Python 3.12 virtual environment
├── README.md            # Quickstart documentation
├── AGENTS.md            # Core AGY behavioral & code style rules
└── MEMORY.md            # Persistent project context & architecture memory (this file)
```

### File Specifics
- **`main.py`**:
  - Loads environment settings via `python-dotenv`.
  - Defines `PRESET_TASKS_DICTIONARY` for quick command line shortcuts (`x`, `followers`, `news`, `linkedin`, `quotes`).
  - Automatically runs the selected preset if a shortcut name is provided as an argument (e.g. `python main.py quotes`).
  - Uses official `Browser.from_system_chrome()` to auto-detect your real Chrome installation and active logins.
  - Falls back to isolated `Browser()` when `USE_REAL_CHROME=false`.
  - Uses `browser_use.llm.ChatOpenAI` pointed at `VLLM_BASE_URL` with `VLLM_API_KEY`, `max_completion_tokens=8192`, and `timeout=180`.
  - Configures `Agent` with `llm_timeout=180`, `use_thinking=False` (to keep local generation fast), `max_history_items=6` (to keep prompt within local 16k context), `use_vision=False`, and `max_clickable_elements_length=8000`.
- **`.env`**:
  - `VLLM_BASE_URL`: Local vLLM API endpoint (e.g. `http://10.13.11.214:8000/v1`).
  - `VLLM_API_KEY`: API key token (e.g. `EMPTY`).
  - `LLM_MODEL`: Model identifier string (`qwen3-14b`, 32k context).
  - `HEADLESS`: `true` or `false` to toggle the visible browser window.
  - `USE_REAL_CHROME`: `true` (default) to use `Browser.from_system_chrome()`.
  - `ANONYMIZED_TELEMETRY`: Set to `false`.

---

## 3. Environment & Execution Workflows

### Virtual Environment
- **Path**: `.venv`
- **Python Version**: 3.12
- **Activation**:
  ```bash
  source .venv/bin/activate
  ```

### Dependency Installation
```bash
pip install -r requirements.txt
```
*(Dependencies: `browser-use==0.13.8`, `langchain-openai==1.1.9`, `python-dotenv==1.2.2`)*

### Running the Agent
- **Default fallback task**:
  ```bash
  python main.py
  ```
- **Custom task description**:
  ```bash
  python main.py "Search for weather in Tokyo on Google and extract the temperature"
  ```

---

## 4. Coding Style & Development Constraints (`AGENTS.md`)

When adding features or modifying code in this repository, strictly adhere to these rules:

1. **Junior Engineer Clarity / "Boring" Code**:
   - Write simple, explicit, procedural, step-by-step logic.
   - Avoid clever one-liners, shorthand tricks, or functional programming patterns (`map`, `filter`, `reduce`, lambdas, currying).
   - Use standard `for` and `while` loops.
   - Favor extreme readability and clarity over minimal line counts.

2. **Structure & Architecture**:
   - Keep code concrete. Avoid deep abstractions, unnecessary design patterns, or extra helper classes.
   - Keep logic linear inside standard functions.
   - Do not create extra files unless strictly necessary.
   - Solve only the immediate problem.

3. **Naming & Documentation**:
   - Use long, fully spelled out, descriptive variable and function names (e.g., `task_words_list`, `is_headless_mode_enabled`).
   - Write simple comments explaining *why* something is done, not *what* the syntax is doing.

4. **Git Commits**:
   - Always run `git commit -m` with an appropriate, descriptive message after completing every code change.

---

## 5. Technical Pitfalls & Hardware Notes

- **Retina Displays (macOS)**: Always keep `device_scale_factor=1.0` in `BrowserProfile` to avoid high-DPI screenshots inflating memory or coordinate errors.
- **Local vLLM Token Limits**:
  - When running locally, Qwen-VL or local LLMs can run out of context if massive HTML trees are passed.
  - `max_clickable_elements_length` must remain capped unless verified.
  - Vision (`use_vision=True`) requires additional GPU memory; if enabled in future tasks, monitor local VRAM closely.
- **Authentication Walls & Bot Detection (LinkedIn / Google)**:
  - Fresh automated browser instances lack cookies and trigger bot checks (LinkedIn full-screen login modals, Google CAPTCHA).
  - To bypass this on sites requiring login, run Chrome with remote debugging (`--remote-debugging-port=9222`) and set `CHROME_CDP_URL=http://localhost:9222`, or persist cookies using `CHROME_USER_DATA_DIR=./chrome_profile`.
- **Async Execution**: `browser-use` relies on `asyncio`; top-level script execution requires `asyncio.run()`.

---

## 6. Headline Similarity Grouping (TF-IDF + Cosine Similarity)

- **Library**: `scikit-learn` (TfidfVectorizer + cosine_similarity)
- **Location**: `trends.py` — functions: `group_headlines_into_story_clusters()`, `build_clustered_dossier_sections()`, `compute_similarity_score_for_correlation()`
- **When it runs**: Automatically during Phase 3 (LLM Synthesis) in `synthesize_topics_from_news_and_trends()`. Also enhances `correlate_topics_with_sources()` scoring.
- **How it works**:
  1. All headlines from all sources are flattened into a single list
  2. TF-IDF vectors are computed with unigrams + bigrams, English stop words removed
  3. Pairwise cosine similarity matrix is computed
  4. Union-Find clustering merges headlines above similarity threshold (default 0.25)
  5. Multi-source clusters (same story from 2+ sources) are prioritized in the dossier
  6. The LLM dossier shows "WIDELY REPORTED STORY" blocks for multi-source clusters
- **Post-synthesis**: `correlate_topics_with_sources()` uses embedding similarity as a 0-30 point scoring boost alongside word overlap, and allows embedding-only matches (>0.25 similarity) to bypass the word overlap minimum.
- **Graceful fallback**: If scikit-learn is not installed, the system falls back to source-by-source dossier building (old behavior).

---

## 7. Top Trends Curation Rules

- **Dashboard / API Podium Ranking**:
  1. **Rank 1**: Geo TV Front Page (`https://www.geo.tv/`) — the LIVE / breaking banner headline (biggest font on page).
  2. **Rank 2**: National Defence India (`https://nationaldefence.in/`).
  3. **Rank 3**: Geo TV World (`https://www.geo.tv/category/world`).
  4. **Ranks 4 to 10**: Diverse mix from remaining sources (Indian Defence outlets like IDRW, Indian Defence News, DefenceXP; Defense News RSS; Dawn; Tribune; The News; Reuters; etc.).
- **New Indian Defence Source**: `https://www.indiandefensenews.in/feeds/posts/default?alt=rss` added to `sources.json` and recognized as an Indian defence domain.

---

## 8. Autonomous Scheduled Monitoring (24/7 Background Auto-Runner)

- **Purpose**: Autonomous, recurring background execution of the news & intelligence pipeline at configurable intervals (e.g. 15m, 30m, 1h, 2h).
- **Compute Optimization**: Synergizes with the incremental LLM cache; repeat runs finish within 20–40 seconds because previously evaluated stories are skipped.
- **Backend Architecture**:
  - `current_pipeline_scheduler_state`: Active status dictionary with `is_active`, `interval_minutes`, `seconds_remaining`, `total_cycles_completed`, quiet hours settings, and quiet hours state.
  - `run_pipeline_scheduler_background_loop`: Background asyncio task running non-blocking countdown loops.
  - **Overlap Prevention**: Checks `current_pipeline_progress_state["is_running"]` before initiating every cycle; prevents job clashing.
  - **Quiet Hours**: `check_is_current_time_in_quiet_hours()` safely handles overnight time ranges spanning midnight (e.g., 01:00 to 06:00). Pauses execution until morning without terminating the schedule.
  - **WebSocket Feeds**: Broadcasts `pipeline_schedule_tick` (1s resolution) and `pipeline_schedule_status` events over `/ws/pipeline`.
  - **REST Endpoints**:
    - `GET /api/pipeline/schedule/status`
    - `POST /api/pipeline/schedule/start`
    - `POST /api/pipeline/schedule/stop`
  - **Manual Abort Safety**: Manually cancelling an active run automatically disarms recurring auto-runners.
- **Frontend Controller**:
  - Located on `PipelinePage.tsx`.
  - Includes interval presets (15m, 30m, 1h, 2h), custom minute input, quiet hours toggle, live pulsing countdown banner, and one-click start/stop buttons.

---

## 9. Headless Cookie Authentication & Multi-Account Session Rotation

- **Purpose**: Allows running the browser pipeline on headless cloud servers without manual browser interaction or login prompts, using pre-existing JSON cookies (`storage_state`).
- **Cookie Directory**: `cookies/`
  - Protected via `cookies/.gitignore` (`*.json` and `*.bak` are ignored to prevent credential leakage).
  - Preserves template `cookies/example_storage_state.json`.
- **Backend Architecture (`app/backend/cookie_manager.py`)**:
  - `list_all_cookie_accounts()`: Scans `cookies/*.json`, checks for critical authentication tokens (`auth_token`, `ct0`), and marks the active account based on database settings.
  - `export_cookies_from_browser_profile(account_name)`: Exports active session cookies from the local Chrome profile into a named JSON file under `cookies/`.
  - `import_cookie_json_payload(account_name, cookies_data)`: Validates and saves arbitrary JSON cookies (format: `[{"name": "...", "value": "..."}]` or Playwright storage state `{"cookies": [...]}`).
  - `verify_cookie_session_authenticity(file_path)`: Launches a headless Chromium instance using only the specified `storage_state`, navigates to `https://x.com/home`, and verifies authenticated session headers or feeds.
  - **Windows Proactor Fix**: Runs browser automation in a dedicated thread with its own `WindowsProactorEventLoop` to bypass Uvicorn's default event loop subprocess limitations on Windows.
- **Settings Integration**:
  - `x_cookie_file_path`: Path to the active cookie JSON file (default: `cookies/account_default.json`).
  - `ask_for_login_enabled`: Boolean flag (default: `false`). When `false`, the pipeline does not stop or prompt the user for interactive login when running in headless mode.
- **REST Endpoints**:
  - `GET /api/cookies/accounts`: Lists all accounts and flags the active account.
  - `POST /api/cookies/export`: Exports session cookies from local browser.
  - `POST /api/cookies/import`: Imports uploaded or pasted JSON cookies.
  - `POST /api/cookies/select`: Selects the active account to use for scraping.
  - `DELETE /api/cookies/{account_name}`: Deletes a cookie file.
  - `POST /api/cookies/verify`: Verifies authentication status of a cookie account.
- **Frontend Controller**:
  - Integrated into `SettingsPage.tsx` with dedicated cards for active cookie accounts, export modal, import modal, one-click authentication verification, and an interactive login prompt toggle.



---

## 10. Multi-Outlet Story Clustering & Precision Noise Guardrails

- **Purpose**: Ensures that every source attached to a news topic is strictly relevant to that specific news story, capturing authentic cross-outlet reporting across independent publications without introducing noise or dropping legitimate sources.
- **Unicode & Entity Sanitization**:
  - `clean_and_sanitize_raw_headline()` strips invisible zero-width unicode characters (`\u2060`, `\u200b`, `\u200c`, `\u200d`, `\u200e`, `\u200f`, `\ufeff`) and normalizes non-breaking spaces (`\xa0`) to prevent regex word-boundary failures.
- **Expanded Sovereign Country Gazetteers (`COUNTRY_ALIASES_MAP`)**:
  - Includes Myanmar (Burma), Venezuela, Nordic nations (Sweden, Finland, Norway, Denmark), Central Asian nations (Kazakhstan, Uzbekistan, Kyrgyzstan, Tajikistan, Turkmenistan), South Asian nations (Sri Lanka, Bangladesh, Nepal, Bhutan, Maldives), Latin American, African, and Middle Eastern nations, and common abbreviations (`Pak` -> Pakistan).
- **Asymmetric Sovereign Country Conflict Isolation**:
  - When one headline specifies sovereign foreign nation actors that are not mentioned in the other headline, the pair is prevented from clustering or correlating (e.g. Philippine-Indian naval talks vs Myanmar ASEAN mission).
- **Academic Essay & Think-Tank Column Filtering**:
  - `is_academic_essay_or_opinion_noise()` identifies essay-style phrasing ("have perfected the art of", "why we should", "reflections on", "look back at") and excludes them from breaking news topics.
- **Domain-Specific Tactical Conflict Checkers**:
  - `check_military_branch_and_domain_conflict`: Disjoint military branches (e.g. Marine Corps vs Army cyber).
  - `check_media_censorship_vs_privacy_conflict`: Documentary/film censorship court orders vs digital data privacy legislation.
  - `check_environmental_climate_vs_commercial_oil_conflict`: Domestic EPA methane emissions rules vs international crude oil tanker trade.
  - `check_dam_protest_vs_engineering_study_conflict`: Civil rights/indigenous dam protests vs technical engineering hydrology models.
  - `check_diplomatic_talks_vs_oil_market_conflict`: Bilateral peace negotiations vs commodity price/stock market fluctuations.
  - `check_domestic_inflation_vs_naval_security_conflict`: Domestic CPI/grocery inflation vs naval chokepoint warfare and warship escorts.
- **Pipeline Execution Duration & Timestamp Immutability**:
  - `update_pipeline_run_intelligence_data()` updates keywords and story clusters without mutating `started_at` or `finished_at`.
  - Automated repair migration heals past pipeline runs (e.g. Run #12, Run #15) by restoring authentic finish timestamps from keywords metadata.
