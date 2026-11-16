# 🌐 Trendline — Autonomous Multi-Source News & Intelligence Agent

[![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com)
[![React](https://img.shields.io/badge/React-19.0-61DAFB?logo=react&logoColor=black)](https://react.dev)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.8-3178C6?logo=typescript&logoColor=white)](https://www.typescriptlang.org)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3.4-06B6D4?logo=tailwindcss&logoColor=white)](https://tailwindcss.com)
[![SQLite](https://img.shields.io/badge/SQLite-3-003B57?logo=sqlite&logoColor=white)](https://sqlite.org)
[![browser--use](https://img.shields.io/badge/Browser--Use-0.1+-FF6F61)](https://github.com/browser-use/browser-use)
[![Local AI](https://img.shields.io/badge/Local_AI-LLM_Synthesis-8A2BE2)](https://vllm.ai)

**Trendline** is an autonomous, multi-source Open-Source Intelligence (OSINT) and news mining engine. It combines high-speed RSS/HTTP scrapers, real headful/headless Chrome browser agents, and local vision-language model synthesis (Strategic AI Model via vLLM / llama.cpp) to extract breaking national and geopolitical trends, mine genuine X.com timeline posts, and synthesize high-precision boolean search keywords.

Included is a modern **FastAPI** backend with real time **WebSocket telemetry** and a **React 19 + TypeScript + Tailwind CSS** dashboard featuring a **shadcn/ui** layout.

---

## 🔌 Core API Endpoints

Quick REST API endpoint reference to monitor pipeline status, trigger/cancel runs, retrieve curated top trends, and fetch synthesized intelligence keywords:

### 1. Top Trends
- **`GET /api/trends`** (aliases: `/api/trends/top`, `/api/pipeline/trends`)
  - **Query parameters**:
    - `limit` (integer, default: `10`, range: 1–100): Number of top trends to return.
    - `source` (string, optional): Filter top trends by news source name (e.g. `Geo TV`, `National Defence`, `IDRW`).
    - `search` / `q` (string, optional): Filter top trends matching keyword (e.g. `India`, `missile`, `Ukraine`).
    - `format` (string, default: `json`): Output format (`json` or `csv`).
  - **Description**: Returns curated breaking and podium news stories categorized across Defense & Military, National / Regional, and Global Intel.
  ```bash
  # Top 10 trends in JSON (use this one)
  curl http://localhost:8083/api/trends 

  # Filter top trends mentioning 'India'
  curl "http://localhost:8083/api/trends?search=India"

  # Filter top trends by specific news outlet
  curl "http://localhost:8083/api/trends?source=Geo%20TV"

  # Direct CSV export of trends matching search query
  curl "http://localhost:8083/api/trends/csv?search=India" -o trends_india.csv
  ```

### 2. Synthesized Keywords & Topics
- **`GET /api/keywords`** (alias: `/api/pipeline/keywords`)
  - **Query parameters**:
    - `source` (string, optional): Filter topics by publisher name or source domain (e.g. `Dawn`, `The Hindu`, `pib.gov.in`, `defensenews.com`).
    - `search` / `q` (string, optional): Search across topic labels, boolean queries, keyword terms, and source headlines (e.g. `India`, `Saudi`, `drones`).
    - `tier` (string, optional): Filter by importance tier (`tier1` or `tier2`).
    - `category` (string, optional): Filter by category tag (e.g. `defence`, `politics`, `general`).
    - `max_terms` (integer, optional): Cap the number of keyword terms returned per topic.
    - `flat` (boolean, default: `false`): If `true`, returns a flat deduplicated array of keyword strings.
    - `format` (string, default: `json`): Output format (`json` or `csv`).
  - **Description**: Returns synthesized intelligence topics with boolean queries, extracted sources, and keyword terms.
  ```bash
  # All synthesized topics in JSON
  curl http://localhost:8083/api/keywords

  # Filter topics and keywords by search term (e.g. 'India')
  curl "http://localhost:8083/api/keywords?search=India"

  # Filter topics sourced from a specific news outlet (e.g. 'Dawn')
  curl "http://localhost:8083/api/keywords?source=Dawn"

  # Combine source and search keyword
  curl "http://localhost:8083/api/keywords?source=The%20Hindu&search=defence"

  # Clean flat list of unique keyword strings matching 'India'
  curl "http://localhost:8083/api/keywords?search=India&flat=true"
  ```
- **`GET /api/keywords/csv`**
  - **Description**: Instant CSV export with columns `Topic Label,Category,Tier,Source Name,Source URL,Keyword Term` for spreadsheet analysis. Supports all filter parameters (`source`, `search`, `q`, `tier`, `category`, `max_terms`).
  ```bash
  # Download all keywords as CSV
  curl http://localhost:8083/api/keywords/csv -o keywords.csv

  # Download CSV of keywords matching search query 'India'
  curl "http://localhost:8083/api/keywords/csv?search=India" -o keywords_india.csv

  # Download CSV of keywords sourced from 'Dawn'
  curl "http://localhost:8083/api/keywords/csv?source=Dawn" -o keywords_dawn.csv
  ```

### 3. News Headlines Feed (Raw Sources)
- **`GET /api/headlines`** (alias: `/api/pipeline/headlines`)
  - **Query parameters**:
    - `source` (string, optional): Filter headlines by news outlet or publisher name (e.g. `Dawn News`, `The Hindu India`, `Reuters`, `IDRW RSS Feed`).
    - `search` / `q` (string, optional): Filter headlines containing keyword (e.g. `India`, `defense`, `missile`).
    - `fresh_only` (boolean, default: `false`): If `true`, returns only brand-new/fresh articles ingested during the latest run.
    - `limit` (integer, optional): Cap on total headlines returned.
    - `format` (string, default: `json`): Output format (`json` or `csv`).
  - **Description**: Queries all ingested news headlines across 60+ regional and defense news outlets.
  ```bash
  # Query headlines containing 'India' across all sources
  curl "http://localhost:8083/api/headlines?search=India"

  # Query headlines from a specific news outlet
  curl "http://localhost:8083/api/headlines?source=Dawn"

  # Query fresh headlines from Indian defense outlets
  curl "http://localhost:8083/api/headlines?source=India&fresh_only=true"
  ```
- **`GET /api/headlines/csv`**
  - **Description**: Direct CSV export with columns `Source Name,Headline,First Seen At,Is Fresh` for spreadsheets. Supports `source`, `search`, `q`, `fresh_only`, and `limit`.
  ```bash
  # Download CSV of all headlines mentioning 'India'
  curl "http://localhost:8083/api/headlines/csv?search=India" -o headlines_india.csv

  # Download CSV of headlines from 'Dawn'
  curl "http://localhost:8083/api/headlines/csv?source=Dawn" -o headlines_dawn.csv
  ```

### 4. Pipeline Orchestration & Status
- **`GET /api/pipeline/status`** (alias: `/api/status`)
  - **Description**: Check whether the pipeline is currently running, current phase/step, progress percentage, and latest run record:
    ```bash
    curl http://localhost:8083/api/pipeline/status
    ```
- **`POST /api/pipeline/start`**
  - **Description**: Trigger the intelligence gathering pipeline. Supports both incremental updates and fresh standalone runs:
    - **Incremental Run** (default): Synthesizes topics on top of previously fetched results to minimize compute.
    - **Fresh Run** (`is_fresh_run: true`): Starts a completely isolated run from scratch, saving both the previous and new runs in SQLite history without clearing stored records.
    ```bash
    # Incremental pipeline run
    curl -X POST http://localhost:8083/api/pipeline/start \
      -H "Content-Type: application/json" \
      -d '{"countries": ["Worldwide"], "is_fresh_run": false}'

    # Fresh standalone pipeline run
    curl -X POST http://localhost:8083/api/pipeline/start \
      -H "Content-Type: application/json" \
      -d '{"countries": ["Worldwide"], "is_fresh_run": true}'
    ```
- **`POST /api/pipeline/start/fresh`** (alias: `/api/pipeline/start-new`)
  - **Description**: Dedicated endpoint to start a brand new standalone pipeline run from scratch without modifying or overwriting previous runs in SQLite:
    ```bash
    curl -X POST http://localhost:8083/api/pipeline/start/fresh \
      -H "Content-Type: application/json" \
      -d '{"countries": ["Worldwide"]}'
    ```
- **`POST /api/pipeline/start/incremental`**
  - **Description**: Dedicated endpoint to execute an incremental update run on top of existing fetched headlines:
    ```bash
    curl -X POST http://localhost:8083/api/pipeline/start/incremental \
      -H "Content-Type: application/json" \
      -d '{"countries": ["Worldwide"]}'
    ```
- **`POST /api/pipeline/cancel`**
  - **Description**: Abort and cancel active pipeline execution:
    ```bash
    curl -X POST http://localhost:8083/api/pipeline/cancel
    ```

### 5. Twitter Scraper (Multi-Browser Parallel Engine)
- **`GET /api/twitter/scrape/status`**
  - **Description**: Inspect active multi-browser worker state, current handle assignments, progress counts, and completion status:
    ```bash
    curl http://localhost:8083/api/twitter/scrape/status
    ```
- **`POST /api/twitter/scrape/start`**
  - **Description**: Launch parallel headless Chrome instances (default: 6 browsers, max: 8) to scrape recent posts across all configured handles or an explicit list:
    ```bash
    # Start with default 6 parallel browsers across all active handles
    curl -X POST http://localhost:8083/api/twitter/scrape/start

    # Or specify custom concurrency and targeted handles
    curl -X POST http://localhost:8083/api/twitter/scrape/start \
      -H "Content-Type: application/json" \
      -d '{"concurrency_level": 6, "handles": ["CSIS", "orfonline", "ISSIslamabad"]}'
    ```
- **`POST /api/twitter/scrape/cancel`**
  - **Description**: Abort active parallel browser scraping and cleanly terminate headless Chrome instances:
    ```bash
    curl -X POST http://localhost:8083/api/twitter/scrape/cancel
    ```
- **`GET /api/twitter/schedule/status`**
  - **Description**: Check recurring scraper schedule status, remaining countdown seconds until next run, interval, and completed cycle count:
    ```bash
    curl http://localhost:8083/api/twitter/schedule/status
    ```
- **`POST /api/twitter/schedule/start`**
  - **Description**: Start an automated recurring scrape schedule. Chrome browser instances launch, scrape fresh posts, and cleanly terminate upon finishing. During the waiting interval, 0 browser processes run while an asyncio timer counts down until the next cycle:
    ```bash
    # Start recurring schedule with default 15-minute interval
    curl -X POST http://localhost:8083/api/twitter/schedule/start

    # Or specify custom interval in minutes and concurrency
    curl -X POST http://localhost:8083/api/twitter/schedule/start \
      -H "Content-Type: application/json" \
      -d '{"interval_minutes": 30, "concurrency_level": 6}'
    ```
- **`POST /api/twitter/schedule/stop`**
  - **Description**: Halt the recurring schedule immediately and cancel any active scrape or idle countdown:
    ```bash
    curl -X POST http://localhost:8083/api/twitter/schedule/stop
    ```
- **`GET /api/twitter/tweets`**
  - **Query parameters**: `handle`, `category`, `within_24h_only` (boolean, default: `true`), `sort_by` (`views` | `time` | `likes` | `reposts` | `replies`, default: `views`), `search`
  - **Description**: Retrieve harvested tweets with engagement metrics (likes, reposts, replies, views, bookmarks) and filtering (defaults to posts from the past 24 hours sorted by most views):
    ```bash
    # Get scraped tweets from the past 24 hours sorted by highest views (default)
    curl "http://localhost:8083/api/twitter/tweets"

    # Sort by newest timestamp first
    curl "http://localhost:8083/api/twitter/tweets?sort_by=time"

    # Fetch all scraped tweets regardless of 24h window
    curl "http://localhost:8083/api/twitter/tweets?within_24h_only=false"

    # Filter by category and sort by highest likes
    curl "http://localhost:8083/api/twitter/tweets?category=Pakistan&sort_by=likes"
    ```
- **`DELETE /api/twitter/tweets`**
  - **Description**: Clear all scraped tweets from the database and reset tweet counts:
    ```bash
    curl -X DELETE http://localhost:8083/api/twitter/tweets
    ```
- **`GET /api/twitter/handles`**
  - **Description**: Fetch all configured Twitter handles categorized across Pakistan, India Think Tanks, and Global Think Tanks:
    ```bash
    curl http://localhost:8083/api/twitter/handles
    ```
- **`POST /api/twitter/handles`**
  - **Description**: Dynamically register a new Twitter handle:
    ```bash
    curl -X POST http://localhost:8083/api/twitter/handles \
      -H "Content-Type: application/json" \
      -d '{"handle": "RANDCorporation", "display_name": "RAND Corporation", "category": "Global Think Tanks"}'
    ```
- **`PUT /api/twitter/handles/{id}`**
  - **Description**: Update handle metadata or toggle active status:
    ```bash
    curl -X PUT http://localhost:8083/api/twitter/handles/1 \
      -H "Content-Type: application/json" \
      -d '{"is_active": false}'
    ```
- **`DELETE /api/twitter/handles/{id}`**
  - **Description**: Remove a handle from the tracking list:
    ```bash
    curl -X DELETE http://localhost:8083/api/twitter/handles/1
    ```

### 6. X.com Cookie & Session Management (Headless Authentication)
Designed for headless production servers or automated environments where interactive graphical login prompts cannot be displayed. You can import, select, verify, and manage multiple X.com account cookie sessions:

- **`GET /api/cookies/accounts`**
  - **Description**: Returns all saved cookie account JSON files from `cookies/`, indicating which account is currently active, total cookies, X cookies count, whether `auth_token` is present, user ID, and the authenticated Twitter handle (e.g. `@target_user`):
    ```bash
    curl http://localhost:8083/api/cookies/accounts
    ```

- **`POST /api/cookies/select`**
  - **Description**: Sets the specified cookie profile as the active session for the scraping pipeline:
    ```bash
    curl -X POST http://localhost:8083/api/cookies/select \
      -H "Content-Type: application/json" \
      -d '{"account_name": "account_2"}'
    ```

- **`POST /api/cookies/interactive-login`**
  - **Description**: Launches a dedicated, isolated Chrome browser window directly to `https://x.com/login`. Once you complete login in the window, it automatically captures all session cookies, extracts your authenticated handle, and saves the session to `cookies/{account_name}.json`:
    ```bash
    curl -X POST http://localhost:8083/api/cookies/interactive-login \
      -H "Content-Type: application/json" \
      -d '{"account_name": "account_2", "timeout_seconds": 180}'
    ```

- **`POST /api/cookies/import`**
  - **Description**: Imports cookies from a JSON array or Playwright `storageState` format (e.g. exported from Chrome extensions like Cookie-Editor) and saves them as a standardized session profile:
    ```bash
    curl -X POST http://localhost:8083/api/cookies/import \
      -H "Content-Type: application/json" \
      -d '{
        "account_name": "account_2",
        "cookies_data": [
          {"name": "auth_token", "value": "your_token", "domain": ".x.com"},
          {"name": "ct0", "value": "your_csrf", "domain": ".x.com"}
        ]
      }'
    ```

- **`POST /api/cookies/export`**
  - **Description**: Programmatically exports cookies directly from your system Google Chrome profile into `cookies/{account_name}.json`. *(Note: All Google Chrome windows must be closed before invoking this endpoint so that Windows releases its exclusive SQLite file locks on Chrome profile data)*:
    ```bash
    curl -X POST http://localhost:8083/api/cookies/export \
      -H "Content-Type: application/json" \
      -d '{"account_name": "account_2"}'
    ```

- **`POST /api/cookies/verify`**
  - **Description**: Launches an isolated headless browser with the account's cookies, navigates to `https://x.com/home`, verifies whether the session is live and authenticated, and returns the confirmed user handle:
    ```bash
    # Verify the currently active account
    curl -X POST http://localhost:8083/api/cookies/verify \
      -H "Content-Type: application/json" \
      -d '{}'

    # Or verify a specific account by name
    curl -X POST http://localhost:8083/api/cookies/verify \
      -H "Content-Type: application/json" \
      -d '{"account_name": "account_2"}'
    ```

- **`GET /api/cookies/download`** (and **`GET /api/cookies/{account_name}/download`**)
  - **Description**: Downloads the existing cookie file (`{account_name}.json`) and backup file (`{account_name}.json.bak`) packaged together in a single ZIP archive (`{account_name}_cookies.zip`). If `{account_name}` is omitted, the currently active account is downloaded by default:
    ```bash
    # Download ZIP for the currently selected active account
    curl -OJ http://localhost:8083/api/cookies/download

    # Or download ZIP for a specific account
    curl -OJ http://localhost:8083/api/cookies/account_2/download
    ```

- **`DELETE /api/cookies/{account_name}`**
  - **Description**: Permanently deletes a saved cookie account JSON file from `cookies/`:
    ```bash
    curl -X DELETE http://localhost:8083/api/cookies/account_2
    ```

### 7. Automated Pipeline Scheduler
- **`GET /api/pipeline/schedule/status`**
  - **Description**: Returns status of the recurring multi-country pipeline schedule, countdown timer, target countries, and quiet hours configuration:
    ```bash
    curl http://localhost:8083/api/pipeline/schedule/status
    ```

- **`POST /api/pipeline/schedule/start`**
  - **Description**: Starts an automated recurring intelligence pipeline schedule:
    ```bash
    curl -X POST http://localhost:8083/api/pipeline/schedule/start \
      -H "Content-Type: application/json" \
      -d '{
        "interval_minutes": 30,
        "countries": ["Worldwide", "Pakistan"],
        "quiet_hours_enabled": false
      }'
    ```

- **`POST /api/pipeline/schedule/stop`**
  - **Description**: Stops the recurring pipeline scheduler and resets countdown:
    ```bash
    curl -X POST http://localhost:8083/api/pipeline/schedule/stop
    ```

### 8. Proxy & Network Geo-Unblocking
- **`GET /api/proxy/status`**
  - **Description**: Returns the current proxy configuration status, server URL, bypass rules, and verifies whether the local LLM endpoint is excluded from proxy routing:
    ```bash
    curl http://localhost:8083/api/proxy/status
    ```
- **`POST /api/proxy/test`**
  - **Description**: Sends a test HTTP request through the configured proxy to verify connectivity and measure latency:
    ```bash
    # Test connection to Google (default)
    curl -X POST http://localhost:8083/api/proxy/test \
      -H "Content-Type: application/json" \
      -d '{"target_url": "https://www.google.com"}'

    # Or test connection to an Indian news outlet
    curl -X POST http://localhost:8083/api/proxy/test \
      -H "Content-Type: application/json" \
      -d '{"target_url": "https://indianexpress.com"}'
    ```

### 9. Category Profiles Management (Multi-Domain Intel)
- **`GET /api/categories`**
  - **Description**: Returns all registered intelligence category profiles (`defence`, `research`, `sports`, `health`, `finance`, `technology`, `entertainment`) with metadata, source counts, badge themes, and active profile flag:
    ```bash
    curl http://localhost:8083/api/categories
    ```
- **`GET /api/categories/active`**
  - **Description**: Retrieves the currently active category profile:
    ```bash
    curl http://localhost:8083/api/categories/active
    ```
- **`POST /api/categories/active`**
  - **Description**: Switches the active category profile system-wide for the dashboard, pipeline runs, and feeds:
    ```bash
    # Switch active category to Finance & Markets
    curl -X POST http://localhost:8083/api/categories/active \
      -H "Content-Type: application/json" \
      -d '{"category": "finance"}'

    # Switch active category to Technology & Computing
    curl -X POST http://localhost:8083/api/categories/active \
      -H "Content-Type: application/json" \
      -d '{"category": "technology"}'

    # Switch active category to Entertainment & Culture
    curl -X POST http://localhost:8083/api/categories/active \
      -H "Content-Type: application/json" \
      -d '{"category": "entertainment"}'

    # Switch active category to Sports & Athletics
    curl -X POST http://localhost:8083/api/categories/active \
      -H "Content-Type: application/json" \
      -d '{"category": "sports"}'

    # Switch active category to Health & Medicine
    curl -X POST http://localhost:8083/api/categories/active \
      -H "Content-Type: application/json" \
      -d '{"category": "health"}'

    # Switch active category to Science & Research
    curl -X POST http://localhost:8083/api/categories/active \
      -H "Content-Type: application/json" \
      -d '{"category": "research"}'

    # Switch back to Defence & Geopolitics
    curl -X POST http://localhost:8083/api/categories/active \
      -H "Content-Type: application/json" \
      -d '{"category": "defence"}'
    ```
- **`GET /api/categories/{category_slug}`**
  - **Description**: Returns detailed metadata, configuration, source counts, and historical run metrics for a specific category profile:
    ```bash
    curl http://localhost:8083/api/categories/finance
    curl http://localhost:8083/api/categories/technology
    curl http://localhost:8083/api/categories/entertainment
    curl http://localhost:8083/api/categories/sports
    curl http://localhost:8083/api/categories/health
    curl http://localhost:8083/api/categories/research
    ```
- **`GET /api/categories/{category_slug}/sources`**
  - **Description**: Directly retrieve the curated source publications for any category:
    ```bash
    curl http://localhost:8083/api/categories/finance/sources
    curl http://localhost:8083/api/categories/technology/sources
    curl http://localhost:8083/api/categories/entertainment/sources
    curl http://localhost:8083/api/categories/sports/sources
    curl http://localhost:8083/api/categories/health/sources
    ```
- **`GET /api/categories/{category_slug}/config`**
  - **Description**: Returns the full profile configuration (relevance keywords, noise filters, LLM personas, editorial rules) for a specific category:
    ```bash
    curl http://localhost:8083/api/categories/finance/config
    curl http://localhost:8083/api/categories/technology/config
    ```
- **`GET /api/categories/{category_slug}/runs`**
  - **Description**: Returns all historical pipeline runs executed under this specific category profile:
    ```bash
    curl "http://localhost:8083/api/categories/sports/runs?limit=10"
    ```
- **`GET /api/categories/{category_slug}/latest`**
  - **Description**: Returns the latest execution dataset and synthesized intelligence for this category:
    ```bash
    curl http://localhost:8083/api/categories/health/latest
    ```
- **`GET /api/categories/{category_slug}/trends`**
  - **Description**: Returns curated top trends and category podiums specifically for this domain:
    ```bash
    curl "http://localhost:8083/api/categories/technology/trends?limit=10"
    ```
- **`GET /api/categories/{category_slug}/keywords`**
  - **Description**: Returns synthesized topics and boolean search terms specifically generated for this category:
    ```bash
    curl "http://localhost:8083/api/categories/finance/keywords?format=json"
    ```
- **`POST /api/categories/{category_slug}/activate`**
  - **Description**: Directly activates the specified category profile:
    ```bash
    curl -X POST http://localhost:8083/api/categories/sports/activate
    ```
- **Direct Category Domain Shortcuts**
  - **Description**: For developer convenience, dedicated domain routes are available for every category (`/api/sports/*`, `/api/finance/*`, `/api/technology/*`, `/api/entertainment/*`, `/api/research/*`, `/api/defence/*`, and `/api/health-intel/*`):
    ```bash
    # Direct sources shortcut
    curl http://localhost:8083/api/sports/sources
    curl http://localhost:8083/api/finance/sources
    curl http://localhost:8083/api/technology/sources

    # Direct trends shortcut
    curl http://localhost:8083/api/sports/trends
    curl http://localhost:8083/api/finance/trends

    # Direct keywords shortcut
    curl http://localhost:8083/api/technology/keywords
    curl http://localhost:8083/api/entertainment/keywords

    # Health & Medicine shortcut (avoids collision with /api/health)
    curl http://localhost:8083/api/health-intel/sources
    curl http://localhost:8083/api/health-intel/trends
    ```
- **`GET /api/sources?category={slug}`**
  - **Description**: Retrieve source publications filtered by category profile:
    ```bash
    # Get top Finance & Markets sources
    curl "http://localhost:8083/api/sources?category=finance"

    # Get top Technology & Computing sources
    curl "http://localhost:8083/api/sources?category=technology"

    # Get top Entertainment & Culture sources
    curl "http://localhost:8083/api/sources?category=entertainment"

    # Get 31 top Sports & Athletics sources
    curl "http://localhost:8083/api/sources?category=sports"

    # Get 29 top Health & Medicine sources
    curl "http://localhost:8083/api/sources?category=health"

    # Get 41 top Science & Research sources
    curl "http://localhost:8083/api/sources?category=research"

    # Get 101 Defence & Geopolitics sources
    curl "http://localhost:8083/api/sources?category=defence"
    ```
- **`POST /api/pipeline/start` (with category profile)**
  - **Description**: Trigger a pipeline run targeting a specific category profile:
    ```bash
    curl -X POST http://localhost:8083/api/pipeline/start \
      -H "Content-Type: application/json" \
      -d '{"countries": ["Worldwide"], "category": "sports"}'
    ```

---

## 📑 Table of Contents

- [Core API Endpoints](#-core-api-endpoints)
- [Key Capabilities](#-key-capabilities)
- [Category Profiles Architecture (Plug-and-Play Domains)](#-category-profiles-architecture-plug-and-play-domains)
- [System Architecture](#-system-architecture)
- [Repository Structure](#-repository-structure)
- [Prerequisites](#-prerequisites)
- [Quick Start (Automated Setup)](#-quick-start-automated-setup)
- [Docker Deployment & Offline Sharing](#-docker-deployment--offline-sharing)
- [Manual Installation & Setup](#️-manual-installation--setup)
- [Running the CLI Pipeline](#-running-the-cli-pipeline)
- [Running the Full-Stack Web Application](#-running-the-full-stack-web-application)
- [Scraping Engine & Fallback Logic](#-scraping-engine--fallback-logic)
- [Proxy Configuration & Geo-Unblocking](#-proxy-configuration--geo-unblocking-indian-websites--local-llm-protection)
- [API & WebSocket Protocol](#-api--websocket-protocol)
- [Configuration Reference](#-configuration-reference)
- [Codebase Guidelines](#-codebase-guidelines)

---

## ⚡ Key Capabilities

### 1. Multi-Source Intelligence Gathering
- **Regional & Global Trends**: Mines real-time trending topics and breaking stories directly from verified news outlets and native X.com explore feeds.
- **Configurable News Outlets**: Pulls headlines dynamically from web publications and RSS feeds (Dawn, Express Tribune, The News International, Defense News, Breaking Defense, Foreign Affairs, BBC World).
- **Hybrid Scraper with Browser Fallback**: Queries feeds in parallel via sub-second HTTP/RSS. If an outlet returns 0 headlines (due to bot-protection, 403, or broken RSS XML), it automatically spawns a headless Chrome browser agent to render the dynamic DOM and extract live headlines.

### 2. Autonomous X.com Deep Timeline Mining
- **Headful or Headless Chrome Automation**: Connects directly to real Chrome profiles via `browser-use` and Chrome DevTools Protocol (CDP), retaining logged-in sessions and bypassing aggressive bot checkpoints.
- **Progressive Scrolling**: Automatically navigates to X.com search timelines and scrolls iteratively until at least 20 genuine tweets per trending topic are harvested.
- **Noise-Free Tweet Extraction**: Splits DOM state specifically by `<article role=article />` containers, completely isolating genuine user tweets from sidebars, search suggestions, and promoted ad cards.

### 3. Local AI Keyword Synthesis (vLLM / llama.cpp)
- Consolidates all raw data into `raw_sources.json`.
- Feeds news articles, trending topics, and timeline tweets into a local **Strategic AI Model**.
- Generates 20+ comprehensive, multi-lingual (English, Urdu, Arabic) boolean-ready search keywords per topic categorized by domain (National Security, Diplomacy, Domestic Politics, Defense, Technology).

### 4. Interactive Full-Stack Control Center
- **shadcn/ui Dashboard Layout**: Fluid, responsive workspace with permanent or collapsible navigation and dark-mode styling.
- **Live WebSocket Telemetry**: Streaming log console with color-coded filters (`[INFO]`, `[STEP]`, `[SUCCESS]`, `[WARN]`, `[ERROR]`, `[BROWSER]`, `[SCROLL]`, `[LLM]`), auto-scroll lock, and copy buttons.
- **Interactive Keywords Editor**: Click-to-edit topic chips, remove noise terms with `✕`, add custom terms, or export directly to JSON and CSV.
- **Global Command Palette (`⌘K`)**: Quick-jump search modal to navigate across any page with keyboard shortcuts.
- **Sources Management**: Live toggle switches, delete actions, and auto-detecting URL submission (RSS vs. Web).
- **Local Persistence**: Complete run history with status, country, timestamps, raw data payloads, and full execution transcripts.

### 5. Multi-Domain Category Profiles (Plug-and-Play Architecture)
- **One-Click Category Switcher**: Seamlessly toggle between completely different intelligence categories (e.g. Defence & Geopolitics vs. Science & Research) directly from the dashboard header above the Run buttons.
- **Isolated Domain Configurations**: Each category maintains its own dedicated `sources.json` feed catalog, domain-tailored keyword rules, noise rejection filters, and specialized LLM prompt templates.
- **Adaptive Scraping & Synthesis**: Automatically skips category-incompatible phases (such as general defense correspondent scraping for research) while preserving topic tweet extraction and tailored AI topic synthesis.
- **Plug-and-Play Extensibility**: Add new categories (e.g., Sports, Finance, Crypto, Health) without touching core scraper or pipeline code—simply define a folder under `categories/` and register it in `registry.json`.

---

## 🗂️ Category Profiles Architecture (Plug-and-Play Domains)

Trendline features a modular, domain-agnostic **Category Profiles Architecture**. Instead of hardcoding the pipeline to a single subject, intelligence categories are treated as plug-and-play profile packages containing their own sources, relevance rules, noise filters, and LLM prompt instructions.

```text
categories/
├── registry.json                    # Master list of all registered category profiles & UI themes
├── defence/                         # Defence & Geopolitics Profile (101 sources)
│   ├── config.json                  # 296 keywords, 210 noise terms, trusted domains, LLM prompts
│   └── sources.json                 # 101 defense news publications and RSS feeds
├── research/                        # Science & Academic Research Profile (41 sources)
│   ├── config.json                  # Science keywords, academic noise terms, trusted journals, LLM prompts
│   └── sources.json                 # 41 top science, physics, space, and academic publications
├── sports/                          # Sports & Athletics Profile (28 sources)
│   ├── config.json                  # Sports keywords, match terms, tournament rules, LLM prompts
│   └── sources.json                 # 28 standalone sports outlets and mainstream media sports feeds
├── health/                          # Health & Medicine Profile (28 sources)
│   ├── config.json                  # Medical keywords, clinical noise terms, health agency rules, LLM prompts
│   └── sources.json                 # 28 medical journals, global health agencies, and health feeds
├── finance/                         # Finance & Markets Profile (28 sources)
│   ├── config.json                  # Market indices, inflation, interest rates, earnings terms, LLM prompts
│   └── sources.json                 # 28 financial news wires, stock market feeds, and economic journals
├── technology/                      # Technology & Computing Profile (28 sources)
│   ├── config.json                  # Enterprise cloud, chips, cybersecurity, hardware terms, LLM prompts
│   └── sources.json                 # 28 tech blogs, chip intelligence feeds, and computing publications
└── entertainment/                   # Entertainment & Culture Profile (28 sources)
    ├── config.json                  # Cinema, streaming, gaming, music terms, LLM prompts
    └── sources.json                 # 28 entertainment wires, gaming publications, and culture feeds
```

### Dual-Layer Source Model
Every category is built with a two-tier source structure:
1. **Dedicated Standalone Specialists**: Authoritative outlets devoted exclusively to the subject (e.g. Bloomberg, CNBC, FT, MarketWatch for Finance; TechCrunch, The Verge, BleepingComputer for Technology; Variety, Hollywood Reporter, IGN for Entertainment; ESPN, Sky Sports, Cricinfo for Sports; WHO, CDC, The Lancet for Health; Nature, Science, CERN for Research).
2. **Mainstream Media Category Sections**: Tailored RSS and category feeds extracted from major news organizations in our original sources list (e.g. Business Recorder, Dawn Business/Tech/Images/Sport, The Express Tribune Business/Tech/Entertainment/Sports, BBC Business/Tech/Entertainment/Sport, Reuters Business/Tech/Lifestyle/Sports, The News International, Geo TV, Al Jazeera, etc.).

---

### 1. Built-in Category Profiles

#### 🛡️ Defence & Geopolitics (`defence`) — Default
- **Target Domain**: Military contracts, weapons procurement, geopolitical strategy, regional security, conflicts.
- **Sources**: 101 curated international, regional, and national defense outlets (IDRW, Defense News, Breaking Defense, Janes, PIB Defence, MoD, Dawn, The Hindu, etc.).
- **Execution Pipeline**:
  - **Phase 1**: News headlines ingestion from 101 defense publications and Google News defense queries.
  - **Phase 2**: Regional X explore and defense think-tank correspondent timeline scraping.
  - **Phase 3**: Podium-style regional sorting (Pakistan Defense, India Defense, Global Military Intel) with Geo TV Front Page locked at Position 2.
  - **Phase 4**: Chrome deep timeline mining for harvested trending topics.

#### 🔬 Science & Research (`research`)
- **Target Domain**: Peer-reviewed discoveries, breakthroughs in quantum computing, space exploration, biomedical sciences, AI/ML, and physics.
- **Sources**: 41 premier scientific institutions, academic journals, and science news desks (Nature, Science Magazine, Phys.org, Quanta, MIT Technology Review, CERN, SpaceNews, NASA, ESA, The Lancet, BioRxiv, ArXiv, BBC Science, Reuters Tech, AP Science).
- **Execution Pipeline**:
  - **Phase 1**: High-speed extraction across 41 science RSS feeds and specialized academic Google News queries.
  - **Phase 2**: Irrelevant defense explore/correspondent scraping is automatically bypassed.
  - **Phase 3**: Specialized **Research LLM Directives** prioritizing breakthrough discoveries, experimental methodology, institutional citations, and peer-reviewed journals.
  - **Phase 4**: Fast timeline scoop extracting 5–6 top tweets across the 10 hottest research topics on X.com.

#### 🏆 Sports & Athletics (`sports`)
- **Target Domain**: Global football (Premier League, Champions League, FIFA, UEFA, LaLiga), international cricket (ICC, IPL, PSL, Test series), Formula 1, tennis (Grand Slams), basketball (NBA), athletics, and high-profile transfers.
- **Sources**: 28 comprehensive sports feeds (ESPN, ESPNcricinfo, Sky Sports, BBC Sport, The Athletic, Goal.com, Marca, Formula 1, Dawn Sports, The Express Tribune Sports, Reuters Sports, etc.).
- **Execution Pipeline**:
  - **Phase 1**: Sub-second extraction across 28 sports feeds and tournament Google News queries.
  - **Phase 2**: Regional defense scraping is cleanly bypassed.
  - **Phase 3**: Specialized **Sports LLM Directives** prioritizing tournament standings, match winners, scorelines, and player transfers while discarding non-sports noise.
  - **Phase 4**: Fast timeline scoop extracting 5–6 top tweets across the 10 hottest sports topics on X.com.

#### 🩺 Health & Medicine (`health`)
- **Target Domain**: Clinical trials, FDA drug/device approvals, epidemiology, disease prevention, oncology, cardiology, neurology, and global public health alerts.
- **Sources**: 28 authoritative health feeds (WHO, CDC, NIH, The Lancet, New England Journal of Medicine [NEJM], BMJ, Medical News Today, Stat News, Medscape, Mayo Clinic, FDA Releases, JAMA, BBC Health, Reuters Healthcare, Dawn Health, etc.).
- **Execution Pipeline**:
  - **Phase 1**: Sub-second extraction across 28 medical feeds and clinical trial Google News queries.
  - **Phase 2**: Regional defense scraping is cleanly bypassed.
  - **Phase 3**: Specialized **Medical LLM Directives** prioritizing clinical trial results, therapeutic efficacy, and public health alerts while discarding non-health noise.
  - **Phase 4**: Fast timeline scoop extracting 5–6 top tweets across the 10 hottest health topics on X.com.

#### 📈 Finance & Markets (`finance`)
- **Target Domain**: Global stock markets, central banking (Federal Reserve, ECB, SBP), interest rate policies, CPI inflation, corporate quarterly earnings, treasury yields, forex currencies, commodities (crude oil, gold), and macroeconomic debt.
- **Sources**: 28 premier financial publications and market news desks (Bloomberg Markets, CNBC Business, Financial Times, MarketWatch, Wall Street Journal Markets, Yahoo Finance, Fortune, Forbes, Seeking Alpha, Barron's, CoinDesk, Business Recorder Latest/Markets, Dawn Business, Express Tribune Business, Reuters Business, BBC Business, The Hindu BusinessLine, Economic Times, etc.).
- **Execution Pipeline**:
  - **Phase 1**: High-speed extraction across 28 financial feeds and market Google News queries.
  - **Phase 2**: Regional defense scraping is cleanly bypassed.
  - **Phase 3**: Specialized **Financial LLM Directives** prioritizing market indices, central bank decisions, earnings surprises, and macro policies while discarding non-financial noise.
  - **Phase 4**: Fast timeline scoop extracting 5–6 top tweets across the 10 hottest financial topics on X.com.

#### 💻 Technology & Computing (`technology`)
- **Target Domain**: Enterprise cloud architecture, semiconductors (Nvidia, TSMC, Intel, AMD), cybersecurity incidents/breaches, consumer hardware gadgets, software developer platforms, and AI product innovation.
- **Sources**: 28 leading tech publications and security feeds (TechCrunch, The Verge, Ars Technica, Wired, Engadget, BleepingComputer, The Hacker News, VentureBeat, ZDNet, Tom's Hardware, Tom's Guide, SiliconANGLE, 9to5Mac, The Register, CNET, BBC Technology, Reuters Technology, AP News Tech, Dawn Tech, Express Tribune Technology, NDTV Gadgets 360, etc.).
- **Execution Pipeline**:
  - **Phase 1**: Sub-second extraction across 28 technology feeds and computing Google News queries.
  - **Phase 2**: Regional defense scraping is cleanly bypassed.
  - **Phase 3**: Specialized **Technology LLM Directives** prioritizing microarchitecture releases, cloud developments, zero-day CVE disclosures, and gadget launches while discarding non-tech noise.
  - **Phase 4**: Fast timeline scoop extracting 5–6 top tweets across the 10 hottest tech topics on X.com.

#### 🎬 Entertainment & Culture (`entertainment`)
- **Target Domain**: Cinema box office rankings, studio film premieres, streaming television series (Netflix, Disney+, HBO/Max), video gaming launches (PlayStation, Xbox, Nintendo, PC), music chart debuts (Billboard, Grammys), and pop culture trends.
- **Sources**: 28 premier entertainment wires and culture publications (Variety, The Hollywood Reporter, Deadline Hollywood, IGN, Billboard, Rolling Stone, GameSpot, Polygon, ScreenRant, Collider, IndieWire, PC Gamer, NME, Pitchfork, Empire Online, BBC Entertainment & Arts, Reuters Lifestyle, AP Entertainment, Dawn Images, Express Tribune Entertainment, NDTV Movies, etc.).
- **Execution Pipeline**:
  - **Phase 1**: Sub-second extraction across 28 entertainment feeds and cinema/gaming Google News queries.
  - **Phase 2**: Regional defense scraping is cleanly bypassed.
  - **Phase 3**: Specialized **Entertainment LLM Directives** prioritizing box office records, streaming premieres, game releases, and music milestones while discarding non-entertainment noise.
  - **Phase 4**: Fast timeline scoop extracting 5–6 top tweets across the 10 hottest entertainment topics on X.com.

---

### 2. User Interface Experience

- **Category Switcher Pill Bar**: Located on the Dashboard directly above the "Run Pipeline" buttons. Click any category (🛡️ Defence, 🔬 Research, 🏆 Sports, 🩺 Health, 📈 Finance, 💻 Tech, 🎬 Entertainment) to switch active profiles with instantaneous state reset (clearing prior numbers to 0).
- **Dynamic Theming & Branding**: The Dashboard banner header dynamically adapts its branding:
  - `DEFENCE INTEL` (Blue accent)
  - `RESEARCH INTEL` (Purple accent)
  - `SPORTS INTEL` (Emerald accent)
  - `HEALTH INTEL` (Rose accent)
  - `FINANCE INTEL` (Amber accent)
  - `TECH INTEL` (Cyan accent)
  - `ENTERTAINMENT INTEL` (Fuchsia accent)
- **Domain-Tailored Hot Topics**: Quick-reference topic chips automatically adjust to show domain-relevant subjects (e.g. *S&P 500, Federal Reserve, Interest Rates* for Finance; *Blackwell AI, Cloud Computing, Zero-Day* for Tech; *Box Office, Netflix Series, GTA VI* for Entertainment).
- **Sources Management Tabs**: In the Sources page, filter tabs let you review, toggle, and add feeds across all 7 categories independently.

---

### 3. How to Add a New Category (Plug & Play Guide)

Adding an entirely new category (e.g., `sports`, `finance`, `crypto`) requires **zero changes to core pipeline logic**:

1. **Create the Category Directory**:
   ```bash
   mkdir categories/sports
   ```

2. **Add `categories/sports/sources.json`**:
   Populate it with RSS and web publication URLs:
   ```json
   [
     {
       "name": "ESPN Top News",
       "url": "https://www.espn.com/espn/rss/news",
       "type": "rss",
       "country": "Worldwide",
       "is_active": true
     }
   ]
   ```

3. **Add `categories/sports/config.json`**:
   Define domain keywords, noise rejection rules, and LLM synthesis prompts:
   ```json
   {
     "category_slug": "sports",
     "category_name": "Sports & Athletics",
     "category_description": "Global sports tournaments, athlete transfers, and match results.",
     "keywords": ["football", "champions league", "cricket", "nba", "formula 1", "olympics"],
     "noise_terms": ["cookie policy", "terms of service", "newsletter", "advertisement"],
     "trusted_domains": ["espn.com", "bbc.com/sport", "skysports.com", "theathletic.com"],
     "llm_system_prompt": "You are a professional Sports Intelligence Analyst...",
     "llm_user_prompt_template": "Analyze the following sports headlines and extract key tournaments..."
   }
   ```

4. **Register in `categories/registry.json`**:
   Add an entry with its UI icon and theme styling:
   ```json
   {
     "slug": "sports",
     "name": "Sports & Athletics",
     "description": "Global tournaments, matches, transfers, and athlete updates",
     "icon": "Trophy",
     "theme": {
       "badge_color": "bg-yellow-500/10 text-yellow-400 border-yellow-500/20",
       "accent_color": "yellow",
       "brand_tag": "SPORTS INTEL"
     },
     "sources_file": "categories/sports/sources.json",
     "config_file": "categories/sports/config.json"
   }
   ```

The new category will immediately appear in the UI switcher, API endpoints, and pipeline runner!

---

## 🏗️ System Architecture

```mermaid
flowchart TB
    subgraph UI ["Frontend (React 19 + TypeScript + Tailwind CSS)"]
        A[Dashboard / Control Center]
        B[Interactive Keyword Chips Editor]
        C[Live Log Telemetry Drawer]
        D[Sources & Settings Manager]
    end

    subgraph Backend ["Backend Server (FastAPI + Storage)"]
        E[REST API Endpoints]
        F[WebSocket Stream /ws/pipeline]
        G[(Local Storage: intelligence_records.db)]
        H[Pipeline Runner Orchestrator]
    end

    subgraph Harvesters ["Data Harvesting Layer"]
        I[X.com Trending Topics]
        J[News & RSS Feeds Parser]
        K[browser-use Chrome Agent]
    end

    subgraph LLM ["Local AI Engine"]
        L[vLLM / llama.cpp]
        M[Strategic AI Model]
    end

    UI <-->|REST & WebSockets| Backend
    H --> I
    H --> J
    H -->|Fallback on 0 items| K
    H -->|X.com Explore & Search| K
    H -->|Raw Intelligence| L
    L --> M
    H --> G
    H -->|Live Telemetry Events| F
```

---

## 📁 Repository Structure

```text
browser-agent/
├── app/
│   ├── backend/
│   │   ├── database.py              # SQLite schema, settings, and run history helpers
│   │   ├── main.py                  # FastAPI server (REST routes + WebSocket pipeline orchestrator)
│   │   ├── pipeline_runner.py       # Async procedural pipeline runner with granular live callbacks
│   │   └── requirements.txt         # FastAPI, uvicorn, and backend dependencies
│   └── frontend/
│       ├── components.json          # Official shadcn UI configuration
│       ├── package.json             # React 19, Tailwind, Lucide, clsx, tailwind-merge
│       ├── tailwind.config.js       # HSL design tokens and Nanami Medium font configuration
│       ├── vite.config.ts           # Vite bundler with @/ path alias
│       └── src/
│           ├── App.tsx              # Root component, routing, ⌘K command modal, WebSocket listener
│           ├── types.ts             # TypeScript interfaces (Sources, Runs, Keywords, Settings)
│           ├── index.css            # shadcn dark-mode CSS variables & typography rules
│           ├── components/
│           │   ├── LogPanel.tsx     # Resizable, collapsible live telemetry drawer
│           │   ├── Sidebar.tsx      # Grouped Linear/Vercel-style navigation
│           │   └── ui/
│           │       └── dashboard-sidebar.tsx # shadcn sidebar primitive with brand header
│           ├── lib/
│           │   └── utils.ts         # Standard cn() tailwind-merge utility
│           └── pages/
│               ├── DashboardPage.tsx# High-level statistics and recent execution table
│               ├── PipelinePage.tsx # Multi-country selector grid and run controller
│               ├── TrendsPage.tsx   # Ranked trending topics from trends24 and X.com
│               ├── HeadlinesPage.tsx# News headlines grouped into collapsible source cards
│               ├── TweetsPage.tsx   # Twitter-style cards with avatars, handles, and Urdu support
│               ├── KeywordsPage.tsx # Interactive keyword chips with click-to-edit and CSV export
│               ├── SourcesPage.tsx  # Source management with toggle switches & auto-detect URL form
│               ├── HistoryPage.tsx  # Historical SQLite runs with single-click inspection
│               └── SettingsPage.tsx # Live settings form for LLM and Chrome parameters
├── countries.json                   # Supported countries with tier flags & trends24 slugs
├── categories/                      # Modular category profiles (plug-and-play architecture)
│   ├── registry.json                # Master category registry and UI theme styling
│   ├── defence/                     # Defence & Geopolitics configuration and 101 sources
│   │   ├── config.json              # Domain keywords, noise terms, and LLM synthesis prompts
│   │   └── sources.json             # 101 defense RSS feeds and publications
│   ├── research/                    # Science & Research configuration and 41 sources
│   ├── sports/                      # Sports & Athletics configuration and 28 sources
│   ├── health/                      # Health & Medicine configuration and 28 sources
│   ├── finance/                     # Finance & Markets configuration and 28 sources
│   ├── technology/                  # Technology & Computing configuration and 28 sources
│   └── entertainment/               # Entertainment & Culture configuration and 28 sources
├── category_manager.py              # Procedural category profiles management helper
├── sources.json                     # Active intelligence news & RSS feed sources
├── raw_sources.json                 # Consolidated raw intelligence snapshot from latest run
├── keywords.json                    # Final synthesized keyword sets generated by LLM
├── trends.py                        # Standalone CLI pipeline runner
├── main.py                          # Starter script for ad-hoc browser-use tasks
├── requirements.txt                 # Core Python dependencies (browser-use, requests, bs4, etc.)
└── README.md                        # Documentation
```
log in on X (windows): Start-Process "chrome.exe" -ArgumentList '--user-data-dir="C:\Users\dell\.browser-agent\browser-use-user-data-dir-  
  agent_profile"', '--new-window', 'https://x.com/login'
---

## 📦 Prerequisites

1. **Python 3.11 or 3.12**
2. **Node.js 18+ & npm**
3. **Google Chrome** installed on your operating system
4. **Local LLM Endpoint**: vLLM or `llama.cpp` server running an OpenAI-compatible API (tested with local Strategic AI Models).

---

## 🚀 Quick Start (Automated Setup)

Set up and launch the complete application (Python virtual environment, backend/frontend dependencies, database, and Chrome profiles) on any machine using a single command:

### Quick Reference

| Operating System | One-Time Setup | Launch Application |
| :--- | :--- | :--- |
| **macOS** | `./setup.sh` *(or `./scripts/setup_mac.sh`)* | `./run.sh` *(or `./scripts/run_mac.sh`)* |
| **Linux (Ubuntu, Debian, Fedora, Arch)** | `./setup.sh` *(or `./scripts/setup_ubuntu.sh`)* | `./run.sh` *(or `./scripts/run_ubuntu.sh`)* |
| **Windows (Command Prompt / Explorer)** | `setup.bat` *(or double-click `setup.bat`)* | `run.bat` *(or double-click `run.bat`)* |
| **Windows (PowerShell)** | `.\scripts\setup_windows.ps1` | `.\scripts\run_windows.ps1` |

---
---

### Step-by-Step Instructions To Run

#### 🍎 macOS & 🐧 Linux

```bash
# 1. Clone the repository
git clone https://github.com/hassanm57/browser-agent.git
cd browser-agent

# 2. Run automated setup (auto-detects macOS vs Linux, creates .venv, installs dependencies, initializes database)
./setup.sh

# 3. Launch both backend & frontend together
./run.sh
```

#### 🪟 Windows (Command Prompt / Double-Click)

```cmd
:: 1. Clone the repository
git clone https://github.com/hassanm57/browser-agent.git
cd browser-agent

:: 2. Run automated setup
setup.bat

:: 3. Launch both backend & frontend together
run.bat
```
*(You can also simply double-click `setup.bat` and `run.bat` directly from Windows File Explorer).*

*Or if using Windows PowerShell:*
```powershell
.\scripts\setup_windows.ps1
.\scripts\run_windows.ps1
```

---

### 🌐 Access the Application

Once launched, open your web browser:
- **Web Dashboard**: [`http://localhost:5173`](http://localhost:5173) (or `http://<your-ip>:5173` from any device on your local network)
- **FastAPI Backend**: [`http://localhost:8083`](http://localhost:8083)
- **Interactive API Documentation**: [`http://localhost:8083/docs`](http://localhost:8083/docs)

To stop all running services:
- On **macOS / Linux**: Press `Ctrl+C` in your terminal window.
- On **Windows**: Close the two terminal windows.

---

### 🔑 First-Time Setup on New PCs (X.com Login)

When deploying to a fresh PC or system where X.com is not yet logged in:
1. When you trigger a pipeline (either the Keywords pipeline or Twitter Scraper), the agent checks if X.com is logged in.
2. If signed out, it automatically opens `https://x.com/login` in the Chrome window and prompts you in the live log console.
3. Log into your X.com account manually in that Chrome window.
4. The agent automatically detects your successful login within seconds, confirms it, and resumes scraping seamlessly.
5. **Session Saved Permanently**: Your login session is saved in `~/.browser-agent/agent_profile` on that machine, so you will **never** need to log in again on future runs.
6. **No Browser Lock Collisions**: The agent uses an independent browser profile, meaning you can keep Chrome open viewing the frontend dashboard simultaneously without encountering file-locking crashes.

---

## 🐳 Docker Deployment & Offline Sharing

The entire Trendline platform can be packaged and deployed to any PC using Docker. No need to install Python, Node.js, C++ compilers, or browser binaries on the target machine.

### Option A: Offline Zero-Setup Deployment (`.tar` Package — Recommended)
This option allows you to build the images once on any machine with Docker and internet, export them into a single `browser-agent.tar` file, and deploy it onto any target PC without requiring internet access or compilation!

#### Step 1: Package on Master PC
Run the export automation script:
* **Windows**: Double-click or run `docker-export.bat`
* **Linux / macOS**: Run `./docker-export.sh`

This builds both the backend (with Playwright Chromium and pre-cached SentenceTransformer AI models) and frontend (Nginx SPA), and exports them into `browser-agent.tar`.

#### Step 2: Transfer to Target PC
The export script automatically bundles everything into a single folder: **`browser-agent-deploy/`**.
Simply copy this folder to the target PC (via USB drive, network share, or external drive):
* **No need to copy `cookies/`**: The import script automatically creates it.
* **No need to copy JSON files** (`sources.json`, `countries.json`, etc.): They are baked inside the Docker image and auto-extracted upon launch.

#### Step 3: Run on Target PC
On the target PC, open the `browser-agent-deploy/` folder and run:
* **Windows**: Double-click or run `docker-import.bat`
* **Linux / macOS**: Run `./docker-import.sh`

The script automatically loads the images, auto-extracts default datasets, creates the cookies folder, initializes `.env`, and starts all containers in the background!

* **Web Dashboard**: [`http://localhost:5173`](http://localhost:5173)
* **FastAPI Backend**: [`http://localhost:8083`](http://localhost:8083)

---

### Option B: Standard Docker Compose (Build from Source)
If the target PC has Docker and internet connectivity, you can build and launch directly:

```bash
# 1. Clone repository
git clone https://github.com/hassanm57/browser-agent.git
cd browser-agent

# 2. Configure environment
cp .env.example .env
# Edit .env to set your VLLM_BASE_URL (e.g., http://host.docker.internal:8000/v1 or LAN IP)

# 3. Build and launch services
docker compose up -d --build
```

---

### ⚙️ Docker Architecture & Features
* **Playwright Pre-installed**: Uses `mcr.microsoft.com/playwright/python:v1.49.0-noble` with all Linux graphical and font libraries pre-configured.
* **Pre-Baked AI Embeddings**: `all-MiniLM-L6-v2` is baked directly into the Docker image during build so it never attempts to connect to HuggingFace at runtime.
* **2GB Shared Memory**: Configured with `shm_size: '2gb'` to prevent modern Chromium DOM rendering crashes.
* **Persistent Volumes**: Databases (`trends.db`, `intelligence.db`, `pipeline_database.db`), datasets (`keywords.json`, `raw_sources.json`), and X.com login cookies (`cookies/`) are mounted directly from the host filesystem.
* **Host Connectivity**: `extra_hosts: ["host.docker.internal:host-gateway"]` allows the container to seamlessly reach vLLM or proxies running on the host OS.

To view container logs or stop services:
```bash
# View live logs
docker compose logs -f

# Stop services
docker compose down
```

---

## 🛠️ Manual Installation & Setup

If you prefer manual setup:

### 1. Python Environment

```bash
# Create and activate virtual environment
python3 -m venv .venv
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Install all dependencies
pip install -r requirements.txt
```

### 2. Configure Environment Variables (`.env`)

Copy the example configuration:
```bash
cp .env.example .env
```

Review the `.env` settings:
```env
# Local Model Endpoint (OpenAI-compatible vLLM / llama.cpp)
VLLM_BASE_URL=http://10.13.12.121:8000/v1
VLLM_API_KEY=EMPTY
LLM_MODEL=qwen3-14b

# Browser Configuration
HEADLESS=false          # Set to true to run Chrome silently in the background
USE_REAL_CHROME=true    # Attach to system Chrome profile to reuse existing sessions

# Proxy & Geo-Unblocking (Cloudflare WARP proxy mode)
USE_PROXY=false                                      # Set to true to route browser scraping through proxy
PROXY_SERVER=socks5://127.0.0.1:40000                # Local SOCKS5 or HTTP proxy URL
PROXY_BYPASS=localhost,127.0.0.1,10.*,192.168.*      # Bypass rules to preserve local LLM access

# Telemetry
ANONYMIZED_TELEMETRY=false
```

### 3. Install Frontend Dependencies

```bash
cd app/frontend
npm install
cd ../..
```

---

## 💻 Running the CLI Pipeline

You can run the multi-source pipeline directly from your terminal:

```bash
source .venv/bin/activate

# Run for default country (Pakistan)
python trends.py

# Run for any specific country
python trends.py "United States"
python trends.py "India"
```

### CLI Execution Workflow:
1. Ingests all active news sources in **`sources.json`** via fast HTTP/RSS (with automatic headless browser fallback if a source returns 0 headlines).
2. Mines verified defense correspondent and OSINT timeline feeds.
3. Opens Chrome via **`browser-use`**, explores X.com trending tabs, and mines search timelines with progressive scrolling (target: 20+ tweets per trend).
4. Saves all raw harvested data to **`raw_sources.json`**.
5. Prompts local **Strategic AI Model** to synthesize 20+ keywords per topic.
6. Writes structured output to **`keywords.json`** and logs a formatted summary in the terminal.

---

## 🖥️ Running the Full-Stack Web Application

The easiest way to launch the full-stack dashboard is using the automated launch script:

- **macOS / Linux**: `./run.sh`
- **Windows**: `run.bat` *(or `.\scripts\run_windows.ps1`)*

### Manual Multi-Terminal Startup (Optional)

If you prefer to run the backend and frontend in separate terminals manually:

#### Terminal 1 — FastAPI Backend:
```bash
# Activate virtual environment
source .venv/bin/activate  # On Windows: .venv\Scripts\activate

# Launch uvicorn server
python -m uvicorn app.backend.main:app --host 0.0.0.0 --port 8083 --reload
```
*Backend runs on `http://localhost:8083` (API Docs at `http://localhost:8083/docs`).*

#### Terminal 2 — Vite Frontend:
```bash
cd app/frontend
npm run dev
```
*Frontend runs on `http://localhost:5173`.*

Open **`http://localhost:5173`** in your browser.

---

## 🔄 Scraping Engine & Fallback Logic

Empirical benchmarks comparing headless browser automation against HTTP/RSS parsing revealed:
- **HTTP / RSS**: Sub-second execution (~8.8s across 9 outlets) and zero memory overhead, but prone to Cloudflare bot-checks or broken RSS endpoints (e.g. Breaking Defense RSS).
- **Headless Chrome**: Fully renders client-side JavaScript and rescues broken feeds, but incurs higher resource and latency costs (~150s for 9 outlets).

### The Hybrid Solution:
The engine executes a **fail-safe hybrid workflow**:
1. All news sources in `sources.json` are queried concurrently via fast HTTP/RSS.
2. If any source returns **`0` headlines**, the engine automatically derives the website's homepage and triggers a **headless browser agent** to load the dynamic DOM and extract live article titles.
3. This guarantees that no intelligence outlet is missed due to feed format errors or bot challenges.

---

## 🌐 Proxy Configuration & Geo-Unblocking (Indian Websites & Local LLM Protection)

### The Challenge: Regional Geo-Blocking vs. Local LLM Connectivity
Several prominent Indian news publications block traffic originating from specific geographic regions, cloud providers, or data centers:
- **Indian Express** (`https://indianexpress.com/`)
- **Hindustan Times** (`https://www.hindustantimes.com/`)
- **The Times of India** (`https://timesofindia.indiatimes.com/`)
- **The Telegraph India** (`https://www.telegraphindia.com/`)
- **Firstpost** (`https://www.firstpost.com/`)

When scraping from restricted regions, turning on a **system-wide VPN** (OpenVPN, WireGuard, or commercial VPN clients) usually routes *all* network interfaces through the VPN tunnel. This immediately severs communication with your local LLM server (`http://10.13.11.x:8000` or `http://localhost:8000`) because local LAN subnets become unreachable.

### The Dual-Mode Solution:
Trendline provides two native operating modes:

#### 1. Local PC / Workstation: Cloudflare WARP in Proxy Mode (Recommended)
- Cloudflare WARP offers free, high-speed, unrestricted global routing.
- Instead of running WARP in full-tunnel VPN mode, switch WARP into **Local SOCKS5 Proxy Mode**:
  ```bash
  # Switch WARP to proxy mode (listens on localhost:40000)
  warp-cli mode proxy
  warp-cli connect
  ```
  *(Or in the Cloudflare WARP GUI desktop app: Settings > Preferences > Advanced > Connection > Mode > Proxy).*
- In Trendline (via the UI Settings Page or `.env`), enable Proxy Routing:
  ```env
  USE_PROXY=true
  PROXY_SERVER=socks5://127.0.0.1:40000
  PROXY_BYPASS=localhost,127.0.0.1,10.*,192.168.*
  ```
- **How it works**: Only the news scraper and `browser-use` Chromium sessions route through `socks5://127.0.0.1:40000` to unblock Indian publications. All requests to your local LLM server (`10.*`, `127.0.0.1`, `localhost`) match the bypass rule and connect directly with zero interference!

#### 2. Headless Cloud Servers with System-Wide VPN
- If deploying Trendline to a headless Linux cloud server where you prefer running an OS-level VPN (e.g. OpenVPN/WireGuard), or if your server is already located in an unrestricted region:
- Simply keep `USE_PROXY=false` (default).
- In this mode, no local proxy is required; all requests connect directly through the server's default network routing table.

### Live Testing in the Dashboard:
- Go to **System & AI Settings** in the web dashboard.
- Find the **Proxy Routing & Geo-Unblocking** card.
- Enter a target URL (e.g. `https://indianexpress.com` or `https://www.google.com`) and click **Test Connection** to measure round-trip latency and confirm proxy connectivity in real-time.

---

## 📡 API & WebSocket Protocol

### REST Endpoints

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Service health status |
| `GET` | `/api/pipeline/status` | Live pipeline progress, phase, and latest run record |
| `POST` | `/api/pipeline/start` | Trigger pipeline execution via REST (`is_fresh_run: false/true`) |
| `POST` | `/api/pipeline/start/fresh` | Start a brand new standalone pipeline run (alias: `/api/pipeline/start-new`) |
| `POST` | `/api/pipeline/start/incremental` | Start an incremental pipeline run building on prior results |
| `POST` | `/api/pipeline/cancel` | Abort a running pipeline job |
| `GET` | `/api/trends` | Curated top headlines (Defense, International, Global) |
| `GET` | `/api/keywords` | Synthesized intelligence keywords & boolean queries |
| `GET` | `/api/keywords/csv` | Download keywords directly as standard CSV format |
| `GET` | `/api/countries` | List of target countries and tier rankings |
| `GET` | `/api/categories` | List all registered intelligence category profiles & source counts |
| `GET` | `/api/categories/active` | Retrieve the currently active category profile metadata |
| `POST` | `/api/categories/active` | Switch the active intelligence category profile system-wide |
| `GET` | `/api/categories/{slug}` | Retrieve metadata and stats for a specific category |
| `GET` | `/api/categories/{slug}/config` | Retrieve configuration and keywords for a specific category |
| `GET` | `/api/categories/{slug}/sources` | Curated source feeds for a specific category |
| `GET` | `/api/categories/{slug}/runs` | Historical runs filtered by category profile |
| `GET` | `/api/categories/{slug}/latest` | Latest intelligence dataset for a category |
| `GET` | `/api/categories/{slug}/trends` | Top trends curated specifically for a category |
| `GET` | `/api/categories/{slug}/keywords` | Synthesized topics and search terms for a category |
| `POST` | `/api/categories/{slug}/activate` | Directly activate a specific category profile |
| `GET` | `/api/{domain}/sources` | Domain shortcut for sources (`sports`, `finance`, `technology`, `entertainment`, `research`, `defence`, `health-intel`) |
| `GET` | `/api/{domain}/trends` | Domain shortcut for trends podium and items |
| `GET` | `/api/{domain}/keywords` | Domain shortcut for synthesized topics and boolean queries |
| `GET` | `/api/sources` | Configured intelligence news and RSS sources (supports `?category=slug`) |
| `POST` | `/api/sources` | Add a new news outlet or RSS feed to category (supports `?category=slug`) |
| `PUT` | `/api/sources/{index}` | Toggle or edit a source (supports `?category=slug`) |
| `DELETE` | `/api/sources/{index}` | Remove a source from category (supports `?category=slug`) |
| `GET` | `/api/runs` | Retrieve historical pipeline runs from SQLite (optional filter: `?run_type=fresh`) |
| `GET` | `/api/runs/fresh` | Retrieve only fresh standalone pipeline runs |
| `GET` | `/api/runs/incremental` | Retrieve only incremental pipeline runs |
| `GET` | `/api/runs/latest` | Get the most recent execution dataset |
| `GET` | `/api/runs/{id}` | Inspect a specific run with complete raw and synthesized data |
| `GET` | `/api/runs/{id}/topics` | Retrieve synthesized topics array for a specific historical run |
| `GET` | `/api/runs/{id}/raw-sources` | Retrieve raw ingested news and X intel for a specific historical run |
| `DELETE` | `/api/runs/{id}` | Delete a run record from SQLite |
| `PUT` | `/api/runs/{id}/keywords`| Save user-edited keywords back to disk and SQLite |
| `GET` | `/api/runs/{id}/export` | Export keywords as `json` or `csv` |
| `GET` | `/api/settings` | Read application settings from SQLite |
| `PUT` | `/api/settings` | Update settings (LLM URL, model, browser flags) |
| `GET` | `/api/twitter/handles` | List all configured Twitter handles & categories |
| `POST` | `/api/twitter/handles` | Add a new Twitter handle to track |
| `PUT` | `/api/twitter/handles/{id}` | Update or toggle active state for a Twitter handle |
| `DELETE` | `/api/twitter/handles/{id}` | Delete a Twitter handle from the list |
| `GET` | `/api/twitter/tweets` | Retrieve scraped tweets with engagement metrics and filters |
| `DELETE` | `/api/twitter/tweets` | Clear all scraped tweets from SQLite |
| `GET` | `/api/twitter/scrape/status` | Current parallel scraping status, worker activity, and metrics |
| `POST` | `/api/twitter/scrape/start` | Launch multi-browser parallel scrape (default 6 browsers) |
| `POST` | `/api/twitter/scrape/cancel` | Abort active Twitter scraper job and close browsers |
| `GET` | `/api/twitter/schedule/status`| Live recurring scheduler state, countdown seconds, and cycles |
| `POST` | `/api/twitter/schedule/start` | Start recurring scrape schedule with custom interval in minutes |
| `POST` | `/api/twitter/schedule/stop` | Stop recurring schedule and cancel active or waiting tasks |
| `GET` | `/api/pipeline/schedule/status` | Current recurring multi-country pipeline scheduler state |
| `POST` | `/api/pipeline/schedule/start` | Start recurring multi-country intelligence pipeline schedule |
| `POST` | `/api/pipeline/schedule/stop` | Stop recurring multi-country pipeline schedule |
| `GET` | `/api/cookies/accounts` | List saved cookie session profiles, handles, and active session |
| `POST` | `/api/cookies/select` | Set active cookie session profile for the scraping pipeline |
| `POST` | `/api/cookies/interactive-login` | Launch isolated browser for interactive X.com login & cookie capture |
| `POST` | `/api/cookies/import` | Import cookies from JSON payload or browser extension export |
| `POST` | `/api/cookies/export` | Programmatic cookie export from system Chrome via API |
| `POST` | `/api/cookies/verify` | Headless verification of cookie authentication on X.com |
| `GET` | `/api/cookies/download` | Download selected account cookie & backup files as a ZIP |
| `GET` | `/api/cookies/{account_name}/download` | Download specific account cookie & backup files as a ZIP |
| `DELETE` | `/api/cookies/{account_name}` | Delete a cookie profile from `cookies/` |
| `GET` | `/api/proxy/status` | Current proxy routing configuration and LLM bypass status |
| `POST` | `/api/proxy/test` | Test HTTP request connectivity and measure latency through proxy |

### WebSocket Protocol (`ws://localhost:8083/ws/pipeline`)

Connect to `ws://localhost:8083/ws/pipeline` for live bidirectional orchestration:

#### Client-to-Server Commands:
```json
// Start pipeline for specific countries
{ "action": "start", "countries": ["Pakistan", "United States"] }

// Cancel active execution
{ "action": "cancel" }
```

#### Server-to-Client Telemetry Stream:
```json
// Log message
{
  "type": "log",
  "level": "INFO" | "STEP" | "SUCCESS" | "WARN" | "ERROR" | "BROWSER" | "SCROLL" | "LLM",
  "timestamp": "14:32:05",
  "message": "Extracted 20 genuine tweets for #VisionaryFieldMarshal"
}

// Progress update
{
  "type": "progress",
  "phase": "x_mining",
  "current_step": 4,
  "total_steps": 6,
  "detail": "Mining X.com timeline tweets with Chrome..."
}

// Status change
{ "type": "status", "status": "running" | "completed" | "cancelled" | "error" }

// Completion payload
{ "type": "result", "data": { "raw_sources": { ... }, "keywords": { ... } } }
```

---

## ⚙️ Configuration Reference

Settings can be modified either via `.env` or in real-time from the **Settings Page** in the UI (persisted in SQLite):

| Parameter | Default Value | Description |
| :--- | :--- | :--- |
| `VLLM_BASE_URL` | `http://10.13.12.121:8000/v1` | OpenAI-compatible endpoint of your local LLM |
| `VLLM_API_KEY` | `EMPTY` | API key for local LLM authentication |
| `LLM_MODEL` | `strategic-ai-model` | Model name to target on model server |
| `LLM_MAX_TOKENS` | `8192` | Maximum token ceiling for keyword synthesis |
| `LLM_TIMEOUT` | `180` | Request timeout in seconds for heavy LLM prompts |
| `HEADLESS` | `false` | When `false`, Chrome window is visible on your desktop |
| `USE_REAL_CHROME` | `true` | Connects to system Chrome profile to preserve logins |
| `MAX_TWEETS_PER_TREND` | `20` | Minimum genuine tweets to extract before moving to next topic |
| `MAX_SCROLL_ROUNDS` | `12` | Maximum progressive scroll rounds per search timeline |
| `TRENDS_TO_MINE` | `5` | Number of top trending topics to mine tweets for |
| `USE_PROXY` | `false` | Enable SOCKS5/HTTP proxy routing for browser scraper & requests |
| `PROXY_SERVER` | `socks5://127.0.0.1:40000` | Address of local SOCKS5 or HTTP proxy server (e.g. WARP) |
| `PROXY_BYPASS` | `localhost,127.0.0.1,10.*,192.168.*` | Comma-separated hosts/wildcards to bypass proxy (preserves LLM) |

---

## 📐 Codebase Guidelines

This repository follows strict code readability and junior-engineer maintainability rules:
- **Explicit Procedural Logic**: Step-by-step control flow avoiding unnecessary abstractions, magic methods, or deep inheritance hierarchies.
- **Traditional Iteration**: Prefers traditional `for` and `while` loops over complex functional chains (`map`, `reduce`, `filter`).
- **Descriptive Naming**: Long, fully spelled-out identifiers (`target_country_name`, `collected_tweets_for_trend`, `cancellation_event`) without cryptic abbreviations.
- **Explanatory Comments**: Code comments focus on *why* a step is necessary (e.g. why DOM containers are split by `<article role=article />`), rather than restating what the syntax does.

---

## 📄 License

This project is licensed under the MIT License.
