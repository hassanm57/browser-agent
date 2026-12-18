// Type definitions for the Trendline Intelligence Dashboard

export type NavigationTabType =
  | "dashboard"
  | "pipeline"
  | "trends"
  | "headlines"
  | "clusters"
  | "tweets"
  | "keywords"
  | "twitter_handles"
  | "sources"
  | "history"
  | "settings";

export interface ExtractedEntities {
  cities?: string[];
  countries?: string[];
  persons?: string[];
  organizations?: string[];
  hardware_and_pacts?: string[];
}

export interface ClusterVisualizationArticle {
  article_id: string;
  headline: string;
  source_name: string;
  url: string;
  summary: string;
  cluster_id: number;
  representative_headline: string;
  cluster_color: string;
  multi_source: boolean;
  pca_x: number;
  pca_y: number;
  tsne_x: number;
  tsne_y: number;
  x: number;
  y: number;
  is_fresh?: boolean;
  first_seen_at?: string;
  extracted_entities?: ExtractedEntities;
}

export interface ClusterVisualizationItem {
  cluster_id: number;
  representative_headline: string;
  headline_count: number;
  multi_source: boolean;
  source_names: string[];
  color: string;
  pca_x: number;
  pca_y: number;
  tsne_x: number;
  tsne_y: number;
  x: number;
  y: number;
  articles: ClusterVisualizationArticle[];
  is_fresh?: boolean;
  fresh_headlines_count?: number;
  extracted_entities?: ExtractedEntities;
}

export interface ClusterVisualizationSourceSummary {
  source_name: string;
  count: number;
}

export interface ClusterVisualizationData {
  total_clusters: number;
  total_articles: number;
  multi_source_clusters_count: number;
  clusters: ClusterVisualizationItem[];
  articles: ClusterVisualizationArticle[];
  sources_summary: ClusterVisualizationSourceSummary[];
}

export interface TwitterHandleItem {
  id: number;
  handle: string;
  display_name: string;
  category: string;
  is_active: boolean;
  created_at: string;
  last_scraped_at: string | null;
  last_tweet_count: number;
}

export interface TwitterScrapedTweetItem {
  id: number;
  run_id: number | null;
  handle: string;
  author_display_name: string;
  tweet_text: string;
  tweet_timestamp_text: string;
  tweet_time_iso: string;
  is_within_24h: boolean;
  views_count: number;
  likes_count: number;
  reposts_count: number;
  replies_count: number;
  bookmarks_count: number;
  tweet_url: string;
  scraped_at: string;
  handle_category?: string;
}

export interface TwitterScrapeProgressItem {
  is_running: boolean;
  status: "idle" | "starting" | "running" | "completed" | "cancelled" | "error";
  total_handles: number;
  completed_handles: number;
  total_tweets_collected: number;
  concurrency_level: number;
  active_workers: Record<string, string>;
  started_at: string | null;
  finished_at: string | null;
  elapsed_seconds?: number;
  scheduler?: TwitterScheduleStatus;
}

export interface TwitterScheduleStatus {
  is_active: boolean;
  interval_minutes: number;
  concurrency_level: number;
  seconds_remaining: number;
  next_run_timestamp: string | null;
  last_run_timestamp: string | null;
  total_cycles_completed: number;
  is_scraping_now: boolean;
}

export interface PipelineScheduleStatus {
  is_active: boolean;
  interval_minutes: number;
  selected_countries: string[];
  seconds_remaining: number;
  next_run_timestamp: string | null;
  last_run_timestamp: string | null;
  total_cycles_completed: number;
  is_pipeline_running_now: boolean;
  quiet_hours_enabled: boolean;
  quiet_hours_start: string;
  quiet_hours_end: string;
  is_in_quiet_hours: boolean;
}

export interface CountryItem {
  name: string;
  slug?: string;
  trends24_slug?: string;
  tier: string;
  is_home: boolean;
}

export interface CategoryProfileTheme {
  badge: string;
  tagline: string;
  accent_color: string;
}

export interface CategoryProfileItem {
  slug: string;
  name: string;
  icon: string;
  description: string;
  is_default: boolean;
  ui_theme: CategoryProfileTheme;
  is_active?: boolean;
}

export interface CategoriesApiResponse {
  active_category: string;
  categories: CategoryProfileItem[];
}

export interface SourceItem {
  name: string;
  category: string;
  type: string; // "web" or "rss"
  url: string;
  enabled: boolean;
}

export interface TopicSourceReference {
  title: string;
  source_name: string;
  url: string;
  specific_topic?: string;
  cluster_id?: number;
  is_fresh?: boolean;
  first_seen_at?: string;
}

export interface SpecificTopicGroup {
  topic_name: string;
  sources: TopicSourceReference[];
}

export interface KeywordTopicItem {
  label: string;
  category: string;
  terms: string[];
  tier?: number;
  boolean_query?: string;
  sample_tweets?: string[];
  source_headline?: string;
  source_name?: string;
  source_url?: string;
  sources?: TopicSourceReference[];
  specific_topics?: SpecificTopicGroup[];
  is_fresh?: boolean;
  fresh_sources_count?: number;
  first_seen_at?: string;
}

export interface KeywordsData {
  category_profile?: string;
  generated_at: string;
  country: string;
  sources_consulted: string[];
  total_topics: number;
  total_keywords?: number;
  topics: KeywordTopicItem[];
}

export function countUniqueKeywordsFromTopics(topicsList?: KeywordTopicItem[] | null): number {
  // Single canonical case-insensitive unique keyword counter shared across Sidebar, Dashboard, and Keywords page
  if (!topicsList || !Array.isArray(topicsList)) {
    return 0;
  }
  const seenKeywordsLowerSet = new Set<string>();
  for (let topicIndex = 0; topicIndex < topicsList.length; topicIndex++) {
    const topicItem = topicsList[topicIndex];
    if (!topicItem || !Array.isArray(topicItem.terms)) {
      continue;
    }
    for (let termIndex = 0; termIndex < topicItem.terms.length; termIndex++) {
      const cleanedTermLower = String(topicItem.terms[termIndex] || "").trim().toLowerCase();
      if (cleanedTermLower.length > 0) {
        seenKeywordsLowerSet.add(cleanedTermLower);
      }
    }
  }
  return seenKeywordsLowerSet.size;
}

export interface RawSourcesData {
  category_profile?: string;
  country: string;
  slug: string;
  collected_at: string;
  all_trends24_topics?: string[];
  relevant_trends24_topics?: string[];
  x_trends24_topics: string[];
  news_sources_intel: Record<string, string[]>;
  headline_sources_metadata?: Record<string, {
    url?: string;
    source_name?: string;
    summary?: string;
    is_new?: boolean;
    first_seen_at?: string;
  }>;
  curated_x_sources_intel?: Record<string, string[]>;
  x_native_explore: {
    country: string;
    trends_observed: string[];
    sample_tweets_by_trend: Record<string, string[]>;
  };
  story_clusters?: any[];
}

export interface PipelineRunRecord {
  id: number;
  country_name: string;
  started_at: string;
  finished_at: string | null;
  status: "running" | "completed" | "cancelled" | "error";
  error_message?: string | null;
  run_type?: "fresh" | "incremental" | string;
  category_profile?: string;
}

export interface LogMessageItem {
  id: string;
  timestamp: string;
  level: "INFO" | "STEP" | "SUCCESS" | "WARN" | "ERROR" | "BROWSER" | "SCROLL" | "LLM";
  message: string;
}

export interface ApplicationSettings {
  vllm_base_url: string;
  vllm_api_key: string;
  llm_model_name: string;
  llm_maximum_tokens: string;
  llm_timeout_seconds: string;
  headless_mode: string;
  use_real_chrome: string;
  maximum_tweets_per_trend: string;
  maximum_scroll_rounds: string;
  number_of_trends_to_mine: string;
  x_cookie_file_path?: string;
  ask_for_login_enabled?: string;
  use_proxy?: string;
  proxy_server?: string;
  proxy_bypass?: string;
}

export interface ProxyStatusResult {
  use_proxy: boolean;
  proxy_server: string;
  proxy_bypass: string;
  vllm_base_url: string;
  vllm_bypassed: boolean;
}

export interface ProxyTestResult {
  success: boolean;
  target_url: string;
  status_code?: number;
  latency_ms?: number;
  used_proxy: boolean;
  proxy_server?: string | null;
  error?: string;
  message?: string;
}

export interface CookieAccount {
  account_name: string;
  file_name: string;
  file_path: string;
  relative_path: string;
  is_active: boolean;
  total_cookies: number;
  x_cookies_count: number;
  has_auth_token: boolean;
  has_ct0: boolean;
  file_size_bytes: number;
  last_modified: string;
  user_id?: string;
  detected_account?: string;
}

export interface CookieVerificationResult {
  success: boolean;
  is_authenticated: boolean;
  detected_account?: string;
  detected_handle?: string;
  detected_display_name?: string;
  error?: string;
  file_path?: string;
}

