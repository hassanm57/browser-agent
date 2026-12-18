import { useEffect } from "react";
import {
  countUniqueKeywordsFromTopics,
  type RawSourcesData,
  type KeywordsData,
  type PipelineRunRecord,
  type NavigationTabType,
  type CountryItem,
  type SourceItem,
  type CategoryProfileItem
} from "../types";
import {
  Globe,
  Flame,
  MessageSquare,
  Tags,
  Play,
  ArrowRight,
  Calendar,
  Trash2,
  ExternalLink,
  Newspaper,
  Zap,
  Sparkles
} from "lucide-react";
import { Banner } from "@/components/ui/banner";

interface DashboardPageProps {
  rawSourcesData: RawSourcesData | null;
  keywordsData: KeywordsData | null;
  recentRunsList: PipelineRunRecord[];
  activeSourcesCount: number;
  availableCountries?: CountryItem[];
  selectedCountries?: string[];
  sourcesList?: SourceItem[];
  onSelectCountryOnly?: (countryName: string) => void;
  onStartPipeline: () => void;
  onStartNewPipeline?: () => void;
  onClearDatabase: () => void;
  isPipelineActive: boolean;
  onNavigateTab: (targetTab: NavigationTabType) => void;
  availableCategories?: CategoryProfileItem[];
  activeCategory?: string;
  onSelectCategory?: (categorySlug: string) => void;
}

function formatDashboardDate(dateString?: string | null): string {
  if (!dateString) return "No runs executed yet";
  const dateObj = new Date(dateString);
  if (isNaN(dateObj.getTime())) return dateString;

  const monthNames = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sept", "Oct", "Nov", "Dec"
  ];
  const day = dateObj.getDate();
  const month = monthNames[dateObj.getMonth()];
  const year = dateObj.getFullYear();

  let hours = dateObj.getHours();
  const minutes = dateObj.getMinutes().toString().padStart(2, "0");
  const ampm = hours >= 12 ? "PM" : "AM";
  hours = hours % 12;
  hours = hours ? hours : 12;

  return `${day}-${month}-${year}, ${hours}:${minutes}${ampm}`;
}

function getExactNewsSourceWebsiteUrl(sourceNameString: string, sourcesList?: SourceItem[]): string {
  // If configured sources list is available, look for an exact source entry first
  if (sourcesList && sourcesList.length > 0) {
    for (let sourceIndex = 0; sourceIndex < sourcesList.length; sourceIndex++) {
      const configuredSource = sourcesList[sourceIndex];
      if (configuredSource.name.toLowerCase() === sourceNameString.toLowerCase()) {
        const configuredUrl = configuredSource.url;
        if (configuredUrl.includes("nature.com")) return "https://www.nature.com";
        if (configuredUrl.includes("science.org")) return "https://www.science.org";
        if (configuredUrl.includes("phys.org")) return "https://phys.org";
        if (configuredUrl.includes("technologyreview.com")) return "https://www.technologyreview.com";
        if (configuredUrl.includes("quantamagazine.org")) return "https://www.quantamagazine.org";
        if (configuredUrl.includes("sciencedaily.com")) return "https://www.sciencedaily.com";
        if (configuredUrl.includes("eurekalert.org")) return "https://www.eurekalert.org";
        if (configuredUrl.includes("spacenews.com")) return "https://spacenews.com";
        if (configuredUrl.includes("home.cern")) return "https://home.cern";
        if (configuredUrl.includes("thelancet.com")) return "https://www.thelancet.com";
        if (configuredUrl.includes("cell.com")) return "https://www.cell.com";
        if (configuredUrl.includes("pnas.org")) return "https://pnas.org";
        // Check if the URL is an RSS XML feed, and if so redirect to the main publication website
        if (configuredUrl.includes("defensenews.com")) {
          return "https://www.defensenews.com";
        }
        if (configuredUrl.includes("dawn.com")) {
          return "https://www.dawn.com";
        }
        if (configuredUrl.includes("breakingdefense.com")) {
          return "https://breakingdefense.com";
        }
        if (configuredUrl.includes("defenseone.com")) {
          return "https://www.defenseone.com";
        }
        if (
          configuredUrl.includes("feeds.bbci.co.uk") ||
          configuredUrl.includes("bbc.co.uk") ||
          configuredUrl.includes("bbc.com")
        ) {
          return "https://www.bbc.com/news/world";
        }
        return configuredUrl;
      }
    }
  }

  // Fallback pattern matching for all known intelligence news outlets
  const lowercasedSource = sourceNameString.toLowerCase();
  if (lowercasedSource.includes("geo tv world") || lowercasedSource.includes("geo news world") || lowercasedSource.includes("geo world")) {
    return "https://www.geo.tv/category/world";
  }
  if (lowercasedSource.includes("geo tv") || lowercasedSource.includes("geo news") || lowercasedSource.includes("geo.tv")) {
    return "https://www.geo.tv";
  }
  if (lowercasedSource.includes("indiandefensenews") || lowercasedSource.includes("indian defence news")) {
    return "https://www.indiandefensenews.in";
  }
  if (lowercasedSource.includes("defense news")) {
    return "https://www.defensenews.com";
  }
  if (lowercasedSource.includes("the news") || lowercasedSource.includes("thenews")) {
    return "https://www.thenews.com.pk/latest/category/world";
  }
  if (lowercasedSource.includes("dawn")) {
    return "https://www.dawn.com";
  }
  if (lowercasedSource.includes("tribune")) {
    return "https://tribune.com.pk";
  }
  if (lowercasedSource.includes("breaking defense")) {
    return "https://breakingdefense.com";
  }
  if (lowercasedSource.includes("bbc")) {
    return "https://www.bbc.com/news/world";
  }
  if (lowercasedSource.includes("reuters")) {
    return "https://www.reuters.com/world";
  }
  if (lowercasedSource.includes("defense one")) {
    return "https://www.defenseone.com";
  }
  if (lowercasedSource.includes("janes")) {
    return "https://www.janes.com/defence-intelligence-insights/all-defence-news";
  }
  if (lowercasedSource.includes("scmp")) {
    return "https://www.scmp.com/news/china/military";
  }
  if (lowercasedSource.includes("idrw")) {
    if (lowercasedSource.includes("category") || lowercasedSource.includes("india")) {
      return "https://idrw.org/category/india";
    }
    return "https://idrw.org";
  }
  if (lowercasedSource.includes("defencexp") || lowercasedSource.includes("defence xp")) {
    return "https://www.defencexp.com";
  }
  if (lowercasedSource.includes("defence.in")) {
    return "https://defence.in";
  }
  if (lowercasedSource.includes("defenceupdate")) {
    return "https://defenceupdate.in";
  }
  if (lowercasedSource.includes("livefist")) {
    return "https://www.livefistdefence.com";
  }
  if (lowercasedSource.includes("nationaldefence") || lowercasedSource.includes("national defence")) {
    return "https://nationaldefence.in";
  }
  if (lowercasedSource.includes("alphadefense") || lowercasedSource.includes("alpha defense")) {
    return "https://alphadefense.in";
  }
  if (lowercasedSource.includes("iadnews")) {
    return "https://iadnews.in";
  }
  if (lowercasedSource.includes("indian defence review") || lowercasedSource.includes("indiandefencereview")) {
    return "https://indiandefencereview.com";
  }
  if (lowercasedSource.includes("indian express") || lowercasedSource.includes("newindianexpress")) {
    return "https://www.newindianexpress.com/india";
  }
  if (lowercasedSource.includes("foreign affairs")) {
    if (lowercasedSource.includes("nuclear")) {
      return "https://www.foreignaffairs.com/topics/nuclear-weapons-proliferation";
    }
    if (lowercasedSource.includes("war")) {
      return "https://www.foreignaffairs.com/topics/war-military-strategy";
    }
    return "https://www.foreignaffairs.com/topics/defense-military";
  }
  if (lowercasedSource.includes("iiss")) {
    if (lowercasedSource.includes("nuclear")) {
      return "https://www.iiss.org/research/nuclear-arms-control-non-proliferation-and-disarmament";
    }
    return "https://www.iiss.org/research/defence-and-military-analysis";
  }
  if (lowercasedSource.includes("csis")) {
    return "https://www.csis.org";
  }
  if (lowercasedSource.includes("atlantic council")) {
    return "https://www.atlanticcouncil.org";
  }
  if (lowercasedSource.includes("diplomat")) {
    return "https://thediplomat.com/category/security";
  }

  // Generic fallback if unknown
  return "https://news.google.com";
}

export function DashboardPage(props: DashboardPageProps) {
  // Always clear any old dismissed state from localStorage to ensure rainbow banner is permanently active
  useEffect(function () {
    try {
      localStorage.removeItem("banner-dashboard-intelligence-status");
      document.documentElement.classList.remove("banner-dashboard-intelligence-status");
    } catch {
      // Ignore
    }
  }, []);

  // Count trends discovered
  let totalTrendsCount = 0;
  if (props.rawSourcesData) {
    if (
      props.rawSourcesData.x_native_explore &&
      props.rawSourcesData.x_native_explore.trends_observed &&
      props.rawSourcesData.x_native_explore.trends_observed.length > 0
    ) {
      totalTrendsCount = props.rawSourcesData.x_native_explore.trends_observed.length;
    } else if (
      props.rawSourcesData.x_native_explore &&
      props.rawSourcesData.x_native_explore.sample_tweets_by_trend &&
      Object.keys(props.rawSourcesData.x_native_explore.sample_tweets_by_trend).length > 0
    ) {
      totalTrendsCount = Object.keys(props.rawSourcesData.x_native_explore.sample_tweets_by_trend).length;
    } else if (props.rawSourcesData.x_trends24_topics && props.rawSourcesData.x_trends24_topics.length > 0) {
      totalTrendsCount = props.rawSourcesData.x_trends24_topics.length;
    } else if (props.keywordsData && props.keywordsData.topics) {
      totalTrendsCount = props.keywordsData.topics.length;
    }
  }

  // Count tweets extracted across all trends
  let totalTweetsCount = 0;
  if (
    props.rawSourcesData &&
    props.rawSourcesData.x_native_explore &&
    props.rawSourcesData.x_native_explore.sample_tweets_by_trend
  ) {
    const sampleTweetsMap = props.rawSourcesData.x_native_explore.sample_tweets_by_trend;
    for (const trendKey in sampleTweetsMap) {
      if (Object.prototype.hasOwnProperty.call(sampleTweetsMap, trendKey)) {
        const tweetsForThisTrend = sampleTweetsMap[trendKey];
        totalTweetsCount = totalTweetsCount + tweetsForThisTrend.length;
      }
    }
  }

  // Count unique keywords consistently with Sidebar badge, Keywords page, and backend API
  const totalKeywordsCount = countUniqueKeywordsFromTopics(
    props.keywordsData ? props.keywordsData.topics : null
  );
  const sampleKeywordTerms: string[] = [];
  if (props.keywordsData && props.keywordsData.topics) {
    for (let i = 0; i < props.keywordsData.topics.length; i++) {
      const topic = props.keywordsData.topics[i];
      if (topic.terms && topic.terms.length > 0) {
        for (let j = 0; j < topic.terms.length; j++) {
          if (sampleKeywordTerms.length < 10 && !sampleKeywordTerms.includes(topic.terms[j])) {
            sampleKeywordTerms.push(topic.terms[j]);
          }
        }
      }
    }
  }

  // ---------------------------------------------------------------------------
  // Top 10 Trending Hot Topics Curation:
  // Requirements:
  // - Take top 2 from Defense News RSS
  // - Take 1 from The News International World
  // - Take 1-2 from others to fill exactly 10 total
  // ---------------------------------------------------------------------------
  interface CuratedHotTopicItem {
    headline_text: string;
    source_name: string;
    category_label: string;
    source_url: string;
    is_fresh?: boolean;
    first_seen_at?: string;
  }

  const curatedHotTopicsList: CuratedHotTopicItem[] = [];
  const registeredHeadlinesSet = new Set<string>();

  const newsIntelMap =
    props.rawSourcesData && props.rawSourcesData.news_sources_intel
      ? props.rawSourcesData.news_sources_intel
      : {};

  const headlineMetadataMap =
    props.rawSourcesData && props.rawSourcesData.headline_sources_metadata
      ? props.rawSourcesData.headline_sources_metadata
      : {};

  // Filter out non-news site navigation lines
  const webNavigationJunkWordsList = [
    "subscription", "sign in", "login", "cookie", "privacy policy",
    "terms of service", "about us", "contact us"
  ];

  function isGenuineNewsHeadline(candidateText: string): boolean {
    const trimmedText = candidateText.trim();
    if (trimmedText.length < 18) {
      return false;
    }
    const lowerText = trimmedText.toLowerCase();
    for (let wordIndex = 0; wordIndex < webNavigationJunkWordsList.length; wordIndex++) {
      const junkWord = webNavigationJunkWordsList[wordIndex];
      if (lowerText.includes(junkWord)) {
        return false;
      }
    }
    return true;
  }

  // Detect homepage or bare section URLs so we always prefer real specific article URLs
  const genericSectionUrlSegmentsSet = new Set<string>([
    "news", "world", "latest", "rss", "feed", "feeds", "home", "index.html", "index.php",
    "category", "categories", "section", "sections", "topic", "topics", "tag", "tags",
    "pakistan", "india", "international", "national", "regional", "global", "asia",
    "defence", "defense", "military", "security", "geopolitics", "diplomacy", "politics",
    "sports", "sport", "cricket", "football", "business", "finance", "markets", "economy",
    "tech", "technology", "science", "research", "health", "medicine", "entertainment",
    "culture", "lifestyle", "opinion", "editorial", "analysis", "articles", "stories",
    "breaking", "live", "top-stories", "all", "en", "us", "uk", "middle-east", "europe"
  ]);

  function isHomepageOrSectionUrl(candidateUrl?: string): boolean {
    if (!candidateUrl) {
      return true;
    }
    const cleanUrl = String(candidateUrl).trim();
    if (!cleanUrl.startsWith("http://") && !cleanUrl.startsWith("https://")) {
      return true;
    }
    try {
      const parsed = new URL(cleanUrl);
      const rawPath = (parsed.pathname || "").replace(/^\/+|\/+$/g, "");
      if (rawPath.length === 0 && parsed.search.length === 0) {
        return true;
      }
      if (parsed.hostname.includes("news.google.com") && parsed.pathname.includes("/articles/")) {
        return false;
      }
      const segments = rawPath.toLowerCase().split("/");
      const nonEmptySegments: string[] = [];
      for (let segIdx = 0; segIdx < segments.length; segIdx++) {
        if (segments[segIdx].length > 0) {
          nonEmptySegments.push(segments[segIdx]);
        }
      }
      if (nonEmptySegments.length === 0) {
        return true;
      }
      const lastSeg = nonEmptySegments[nonEmptySegments.length - 1];
      if (lastSeg.endsWith(".xml") || lastSeg === "rss" || lastSeg === "feed") {
        return true;
      }
      let allGeneric = true;
      for (let segIdx = 0; segIdx < nonEmptySegments.length; segIdx++) {
        if (!genericSectionUrlSegmentsSet.has(nonEmptySegments[segIdx])) {
          allGeneric = false;
          break;
        }
      }
      if (allGeneric) {
        return true;
      }
      if (nonEmptySegments.length === 1 && !/\d/.test(lastSeg) && lastSeg.split("-").length < 3 && lastSeg.length < 20) {
        return true;
      }
      return false;
    } catch {
      return true;
    }
  }

  // Build lookup map of headline -> canonical direct article URL from enriched story clusters
  const clusterDirectArticleUrlMap: Record<string, string> = {};
  if (props.rawSourcesData && Array.isArray(props.rawSourcesData.story_clusters)) {
    for (let cIdx = 0; cIdx < props.rawSourcesData.story_clusters.length; cIdx++) {
      const clusterObj: any = props.rawSourcesData.story_clusters[cIdx];
      if (!clusterObj || !Array.isArray(clusterObj.articles)) {
        continue;
      }
      for (let aIdx = 0; aIdx < clusterObj.articles.length; aIdx++) {
        const artObj: any = clusterObj.articles[aIdx];
        if (!artObj || !artObj.headline || !artObj.url) {
          continue;
        }
        const artKey = String(artObj.headline).trim();
        const artUrl = String(artObj.url).trim();
        if (!artUrl.startsWith("http")) {
          continue;
        }
        const existingMappedUrl = clusterDirectArticleUrlMap[artKey];
        if (!existingMappedUrl) {
          clusterDirectArticleUrlMap[artKey] = artUrl;
        } else {
          const existingIsWeak = isHomepageOrSectionUrl(existingMappedUrl) || existingMappedUrl.includes("news.google.com");
          const candidateIsStrong = !isHomepageOrSectionUrl(artUrl) && !artUrl.includes("news.google.com");
          if (existingIsWeak && candidateIsStrong) {
            clusterDirectArticleUrlMap[artKey] = artUrl;
          }
        }
      }
    }
  }

  function resolveBestArticleUrlForHeadline(
    headlineText: string,
    sourceName: string,
    explicitDirectUrl?: string
  ): string {
    const cleanKey = headlineText.trim();
    const metaRecord = headlineMetadataMap[cleanKey];
    const metaUrl = metaRecord && metaRecord.url ? String(metaRecord.url).trim() : "";
    const clusterUrl = clusterDirectArticleUrlMap[cleanKey] || "";
    const directUrl = explicitDirectUrl ? String(explicitDirectUrl).trim() : "";

    // Pass 1: Prefer a specific, non-homepage, direct publisher URL
    const candidateUrlsList = [directUrl, clusterUrl, metaUrl];
    for (let uIdx = 0; uIdx < candidateUrlsList.length; uIdx++) {
      const candidate = candidateUrlsList[uIdx];
      if (candidate && !isHomepageOrSectionUrl(candidate) && !candidate.includes("news.google.com")) {
        return candidate;
      }
    }

    // Pass 2: Accept Google News article redirect links (still opens the exact article)
    for (let uIdx = 0; uIdx < candidateUrlsList.length; uIdx++) {
      const candidate = candidateUrlsList[uIdx];
      if (candidate && !isHomepageOrSectionUrl(candidate)) {
        return candidate;
      }
    }

    // Pass 3: Last-resort fallback to source website URL
    return getExactNewsSourceWebsiteUrl(sourceName, props.sourcesList);
  }

  function attemptAddHotTopic(
    sourceName: string,
    candidateHeadline: string,
    categoryLabel: string,
    directArticleUrl?: string,
    explicitIsFresh?: boolean,
    explicitFirstSeenAt?: string
  ) {
    if (curatedHotTopicsList.length >= 10) {
      return;
    }
    const cleanText = candidateHeadline.trim();
    if (!isGenuineNewsHeadline(cleanText)) {
      return;
    }
    if (registeredHeadlinesSet.has(cleanText)) {
      return;
    }
    registeredHeadlinesSet.add(cleanText);

    const metaItem = headlineMetadataMap[cleanText];
    const finalTargetUrl = resolveBestArticleUrlForHeadline(cleanText, sourceName, directArticleUrl);

    const isArticleFresh =
      typeof explicitIsFresh === "boolean"
        ? explicitIsFresh
        : metaItem
        ? Boolean(metaItem.is_new)
        : false;
    const firstSeenTime =
      explicitFirstSeenAt || (metaItem ? metaItem.first_seen_at : undefined);

    curatedHotTopicsList.push({
      headline_text: cleanText,
      source_name: sourceName,
      category_label: categoryLabel,
      source_url: finalTargetUrl,
      is_fresh: isArticleFresh,
      first_seen_at: firstSeenTime
    });
  }

  // ---------------------------------------------------------------------------
  // Top 10 Trending Hot Topics Curation:
  // User Requirements:
  // - Rank 1: Top headline from geo.tv (the LIVE/breaking banner headline)
  // - Rank 2: Headline from https://nationaldefence.in/
  // - Rank 3: Headline from https://www.geo.tv/category/world
  // - Ranks 4 to 10: Additional trending stories from other sources
  // ---------------------------------------------------------------------------

  // Helper function to find matching source key in newsIntelMap
  function findMatchingSourceKey(preferredSubstrings: string[], excludedSubstrings: string[] = []): string {
    for (const candidateKey in newsIntelMap) {
      if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
        const lowerKey = candidateKey.toLowerCase();
        let hasExcluded = false;
        for (let eIndex = 0; eIndex < excludedSubstrings.length; eIndex++) {
          if (lowerKey.includes(excludedSubstrings[eIndex])) {
            hasExcluded = true;
            break;
          }
        }
        if (hasExcluded) {
          continue;
        }
        for (let pIndex = 0; pIndex < preferredSubstrings.length; pIndex++) {
          if (lowerKey.includes(preferredSubstrings[pIndex])) {
            return candidateKey;
          }
        }
      }
    }
    return "";
  }

  const activeCategorySlug = props.activeCategory || "defence";
  const isResearchCategory = activeCategorySlug === "research";
  const isSportsCategory = activeCategorySlug === "sports";
  const isHealthCategory = activeCategorySlug === "health";
  const isFinanceCategory = activeCategorySlug === "finance";
  const isTechCategory = activeCategorySlug === "technology";
  const isEntertainmentCategory = activeCategorySlug === "entertainment";

  if (isResearchCategory) {
    // ---------------------------------------------------------------------------
    // Science & Research Top 10 Discovery Stories
    // ---------------------------------------------------------------------------
    // 1. Podium Rank 1: Nature or Science
    const natureKey = findMatchingSourceKey(["nature"]);
    if (natureKey.length > 0) {
      const natureHeadlines = newsIntelMap[natureKey] || [];
      if (natureHeadlines.length > 0) {
        attemptAddHotTopic(natureKey, natureHeadlines[0], "Breakthrough Study");
      }
    }

    // 2. Podium Rank 2: Science Magazine or Phys.org
    const scienceKey = findMatchingSourceKey(["science", "phys.org"]);
    if (scienceKey.length > 0) {
      const scienceHeadlines = newsIntelMap[scienceKey] || [];
      if (scienceHeadlines.length > 0) {
        attemptAddHotTopic(scienceKey, scienceHeadlines[0], "Peer-Reviewed Paper");
      }
    }

    // 3. Podium Rank 3: MIT Tech Review or Quanta Magazine
    const mitKey = findMatchingSourceKey(["mit technology review", "quanta magazine", "eurekalert"]);
    if (mitKey.length > 0) {
      const mitHeadlines = newsIntelMap[mitKey] || [];
      if (mitHeadlines.length > 0) {
        attemptAddHotTopic(mitKey, mitHeadlines[0], "Scientific Innovation");
      }
    }

    // Fallback: If any podium position was missed, backfill from any available research feed
    if (curatedHotTopicsList.length < 3) {
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          const fallbackHeadlines = newsIntelMap[candidateKey] || [];
          for (let index = 0; index < fallbackHeadlines.length && curatedHotTopicsList.length < 3; index++) {
            attemptAddHotTopic(candidateKey, fallbackHeadlines[index], "Research Discovery");
          }
        }
      }
    }

    // 4. Fill Ranks 4 to 10 from other prominent scientific journals and laboratories
    const prioritySourcesList = [
      "mit technology review",
      "quanta magazine",
      "eurekalert",
      "sciencedaily",
      "spacenews",
      "cern",
      "the lancet",
      "cell",
      "pnas",
      "arxiv",
      "biorxiv",
      "new scientist",
      "scientific american"
    ];

    for (let pIndex = 0; pIndex < prioritySourcesList.length; pIndex++) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      const targetSubstring = prioritySourcesList[pIndex];
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          if (candidateKey.toLowerCase().includes(targetSubstring)) {
            const sourceHeadlines = newsIntelMap[candidateKey] || [];
            for (let hIndex = 0; hIndex < sourceHeadlines.length; hIndex++) {
              const beforeCount = curatedHotTopicsList.length;
              attemptAddHotTopic(candidateKey, sourceHeadlines[hIndex], "Research Discovery");
              if (curatedHotTopicsList.length > beforeCount || curatedHotTopicsList.length >= 10) {
                break;
              }
            }
          }
        }
        if (curatedHotTopicsList.length >= 10) {
          break;
        }
      }
    }
  } else if (isSportsCategory) {
    // ---------------------------------------------------------------------------
    // Sports & Athletics Top 10 Stories
    // ---------------------------------------------------------------------------
    // 1. Podium Rank 1: ESPN or ESPNcricinfo
    const espnKey = findMatchingSourceKey(["espn", "cricinfo"]);
    if (espnKey.length > 0) {
      const espnHeadlines = newsIntelMap[espnKey] || [];
      if (espnHeadlines.length > 0) {
        attemptAddHotTopic(espnKey, espnHeadlines[0], "Tournament Headline");
      }
    }

    // 2. Podium Rank 2: Sky Sports or BBC Sport
    const skyKey = findMatchingSourceKey(["sky sports", "bbc sport"]);
    if (skyKey.length > 0) {
      const skyHeadlines = newsIntelMap[skyKey] || [];
      if (skyHeadlines.length > 0) {
        attemptAddHotTopic(skyKey, skyHeadlines[0], "Match Result");
      }
    }

    // 3. Podium Rank 3: Goal.com or The Athletic or Marca
    const goalKey = findMatchingSourceKey(["goal.com", "the athletic", "marca"]);
    if (goalKey.length > 0) {
      const goalHeadlines = newsIntelMap[goalKey] || [];
      if (goalHeadlines.length > 0) {
        attemptAddHotTopic(goalKey, goalHeadlines[0], "League Standing");
      }
    }

    // Fallback: If any podium position was missed, backfill from available sports feeds
    if (curatedHotTopicsList.length < 3) {
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          const fallbackHeadlines = newsIntelMap[candidateKey] || [];
          for (let index = 0; index < fallbackHeadlines.length && curatedHotTopicsList.length < 3; index++) {
            attemptAddHotTopic(candidateKey, fallbackHeadlines[index], "Sports Highlight");
          }
        }
      }
    }

    // 4. Fill Ranks 4 to 10 from other prominent sports publications
    const prioritySportsList = [
      "formula 1",
      "atp tour",
      "wta",
      "nba",
      "cricbuzz",
      "dawn sport",
      "the express tribune sports",
      "reuters sports",
      "ap news sports",
      "bleacher report"
    ];

    for (let pIndex = 0; pIndex < prioritySportsList.length; pIndex++) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      const targetSubstring = prioritySportsList[pIndex];
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          if (candidateKey.toLowerCase().includes(targetSubstring)) {
            const sourceHeadlines = newsIntelMap[candidateKey] || [];
            for (let hIndex = 0; hIndex < sourceHeadlines.length; hIndex++) {
              const beforeCount = curatedHotTopicsList.length;
              attemptAddHotTopic(candidateKey, sourceHeadlines[hIndex], "Sports Highlight");
              if (curatedHotTopicsList.length > beforeCount || curatedHotTopicsList.length >= 10) {
                break;
              }
            }
          }
        }
        if (curatedHotTopicsList.length >= 10) {
          break;
        }
      }
    }
  } else if (isHealthCategory) {
    // ---------------------------------------------------------------------------
    // Health & Medicine Top 10 Stories
    // ---------------------------------------------------------------------------
    // 1. Podium Rank 1: WHO or CDC
    const whoKey = findMatchingSourceKey(["who", "cdc"]);
    if (whoKey.length > 0) {
      const whoHeadlines = newsIntelMap[whoKey] || [];
      if (whoHeadlines.length > 0) {
        attemptAddHotTopic(whoKey, whoHeadlines[0], "Public Health Alert");
      }
    }

    // 2. Podium Rank 2: The Lancet or NEJM
    const lancetKey = findMatchingSourceKey(["the lancet", "nejm"]);
    if (lancetKey.length > 0) {
      const lancetHeadlines = newsIntelMap[lancetKey] || [];
      if (lancetHeadlines.length > 0) {
        attemptAddHotTopic(lancetKey, lancetHeadlines[0], "Clinical Trial");
      }
    }

    // 3. Podium Rank 3: NIH or BMJ or Medical News Today
    const nihKey = findMatchingSourceKey(["nih", "bmj", "medical news today"]);
    if (nihKey.length > 0) {
      const nihHeadlines = newsIntelMap[nihKey] || [];
      if (nihHeadlines.length > 0) {
        attemptAddHotTopic(nihKey, nihHeadlines[0], "Therapeutic Study");
      }
    }

    // Fallback: If any podium position was missed, backfill from available health feeds
    if (curatedHotTopicsList.length < 3) {
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          const fallbackHeadlines = newsIntelMap[candidateKey] || [];
          for (let index = 0; index < fallbackHeadlines.length && curatedHotTopicsList.length < 3; index++) {
            attemptAddHotTopic(candidateKey, fallbackHeadlines[index], "Medical Intelligence");
          }
        }
      }
    }

    // 4. Fill Ranks 4 to 10 from other prominent health & medical publications
    const priorityHealthList = [
      "stat news",
      "medscape",
      "mayo clinic",
      "fda",
      "jama",
      "nature medicine",
      "bbc news health",
      "medical xpress",
      "fierce pharma",
      "reuters healthcare"
    ];

    for (let pIndex = 0; pIndex < priorityHealthList.length; pIndex++) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      const targetSubstring = priorityHealthList[pIndex];
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          if (candidateKey.toLowerCase().includes(targetSubstring)) {
            const sourceHeadlines = newsIntelMap[candidateKey] || [];
            for (let hIndex = 0; hIndex < sourceHeadlines.length; hIndex++) {
              const beforeCount = curatedHotTopicsList.length;
              attemptAddHotTopic(candidateKey, sourceHeadlines[hIndex], "Medical Intelligence");
              if (curatedHotTopicsList.length > beforeCount || curatedHotTopicsList.length >= 10) {
                break;
              }
            }
          }
        }
        if (curatedHotTopicsList.length >= 10) {
          break;
        }
      }
    }
  } else if (isFinanceCategory) {
    // ---------------------------------------------------------------------------
    // Finance & Markets Top 10 Stories
    // ---------------------------------------------------------------------------
    // 1. Podium Rank 1: Bloomberg or CNBC
    const bloombergKey = findMatchingSourceKey(["bloomberg", "cnbc"]);
    if (bloombergKey.length > 0) {
      const bloombergHeadlines = newsIntelMap[bloombergKey] || [];
      if (bloombergHeadlines.length > 0) {
        attemptAddHotTopic(bloombergKey, bloombergHeadlines[0], "Market Alert");
      }
    }

    // 2. Podium Rank 2: Financial Times or Wall Street Journal
    const ftKey = findMatchingSourceKey(["financial times", "wall street journal", "wsj"]);
    if (ftKey.length > 0) {
      const ftHeadlines = newsIntelMap[ftKey] || [];
      if (ftHeadlines.length > 0) {
        attemptAddHotTopic(ftKey, ftHeadlines[0], "Financial Intelligence");
      }
    }

    // 3. Podium Rank 3: MarketWatch or Business Recorder
    const mwKey = findMatchingSourceKey(["marketwatch", "business recorder", "brecorder"]);
    if (mwKey.length > 0) {
      const mwHeadlines = newsIntelMap[mwKey] || [];
      if (mwHeadlines.length > 0) {
        attemptAddHotTopic(mwKey, mwHeadlines[0], "Economic Movement");
      }
    }

    // Fallback: If any podium position was missed, backfill from available finance feeds
    if (curatedHotTopicsList.length < 3) {
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          const fallbackHeadlines = newsIntelMap[candidateKey] || [];
          for (let index = 0; index < fallbackHeadlines.length && curatedHotTopicsList.length < 3; index++) {
            attemptAddHotTopic(candidateKey, fallbackHeadlines[index], "Market Development");
          }
        }
      }
    }

    // 4. Fill Ranks 4 to 10 from other prominent financial publications
    const priorityFinanceList = [
      "investing.com",
      "yahoo finance",
      "fortune",
      "forbes",
      "seeking alpha",
      "barron",
      "coindesk",
      "reuters business",
      "bbc business",
      "the hindu businessline",
      "economic times"
    ];

    for (let pIndex = 0; pIndex < priorityFinanceList.length; pIndex++) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      const targetSubstring = priorityFinanceList[pIndex];
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          if (candidateKey.toLowerCase().includes(targetSubstring)) {
            const sourceHeadlines = newsIntelMap[candidateKey] || [];
            for (let hIndex = 0; hIndex < sourceHeadlines.length; hIndex++) {
              const beforeCount = curatedHotTopicsList.length;
              attemptAddHotTopic(candidateKey, sourceHeadlines[hIndex], "Market Development");
              if (curatedHotTopicsList.length > beforeCount || curatedHotTopicsList.length >= 10) {
                break;
              }
            }
          }
        }
        if (curatedHotTopicsList.length >= 10) {
          break;
        }
      }
    }
  } else if (isTechCategory) {
    // ---------------------------------------------------------------------------
    // Technology & Computing Top 10 Stories
    // ---------------------------------------------------------------------------
    // 1. Podium Rank 1: TechCrunch or The Verge
    const tcKey = findMatchingSourceKey(["techcrunch", "the verge"]);
    if (tcKey.length > 0) {
      const tcHeadlines = newsIntelMap[tcKey] || [];
      if (tcHeadlines.length > 0) {
        attemptAddHotTopic(tcKey, tcHeadlines[0], "Tech Innovation");
      }
    }

    // 2. Podium Rank 2: Ars Technica or Wired
    const arsKey = findMatchingSourceKey(["ars technica", "wired"]);
    if (arsKey.length > 0) {
      const arsHeadlines = newsIntelMap[arsKey] || [];
      if (arsHeadlines.length > 0) {
        attemptAddHotTopic(arsKey, arsHeadlines[0], "Computing Breakthrough");
      }
    }

    // 3. Podium Rank 3: BleepingComputer or The Hacker News
    const secKey = findMatchingSourceKey(["bleepingcomputer", "the hacker news"]);
    if (secKey.length > 0) {
      const secHeadlines = newsIntelMap[secKey] || [];
      if (secHeadlines.length > 0) {
        attemptAddHotTopic(secKey, secHeadlines[0], "Cyber Defense Alert");
      }
    }

    // Fallback: If any podium position was missed, backfill from available tech feeds
    if (curatedHotTopicsList.length < 3) {
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          const fallbackHeadlines = newsIntelMap[candidateKey] || [];
          for (let index = 0; index < fallbackHeadlines.length && curatedHotTopicsList.length < 3; index++) {
            attemptAddHotTopic(candidateKey, fallbackHeadlines[index], "Tech Development");
          }
        }
      }
    }

    // 4. Fill Ranks 4 to 10 from other prominent tech publications
    const priorityTechList = [
      "venturebeat",
      "zdnet",
      "tom's hardware",
      "siliconangle",
      "9to5mac",
      "the register",
      "cnet",
      "bbc technology",
      "reuters technology",
      "ndtv gadgets",
      "dawn tech"
    ];

    for (let pIndex = 0; pIndex < priorityTechList.length; pIndex++) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      const targetSubstring = priorityTechList[pIndex];
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          if (candidateKey.toLowerCase().includes(targetSubstring)) {
            const sourceHeadlines = newsIntelMap[candidateKey] || [];
            for (let hIndex = 0; hIndex < sourceHeadlines.length; hIndex++) {
              const beforeCount = curatedHotTopicsList.length;
              attemptAddHotTopic(candidateKey, sourceHeadlines[hIndex], "Tech Development");
              if (curatedHotTopicsList.length > beforeCount || curatedHotTopicsList.length >= 10) {
                break;
              }
            }
          }
        }
        if (curatedHotTopicsList.length >= 10) {
          break;
        }
      }
    }
  } else if (isEntertainmentCategory) {
    // ---------------------------------------------------------------------------
    // Entertainment & Culture Top 10 Stories
    // ---------------------------------------------------------------------------
    // 1. Podium Rank 1: Variety or The Hollywood Reporter
    const varietyKey = findMatchingSourceKey(["variety", "hollywood reporter"]);
    if (varietyKey.length > 0) {
      const varietyHeadlines = newsIntelMap[varietyKey] || [];
      if (varietyHeadlines.length > 0) {
        attemptAddHotTopic(varietyKey, varietyHeadlines[0], "Cinema Lead");
      }
    }

    // 2. Podium Rank 2: Deadline Hollywood or IGN
    const deadlineKey = findMatchingSourceKey(["deadline", "ign"]);
    if (deadlineKey.length > 0) {
      const deadlineHeadlines = newsIntelMap[deadlineKey] || [];
      if (deadlineHeadlines.length > 0) {
        attemptAddHotTopic(deadlineKey, deadlineHeadlines[0], "Entertainment Headline");
      }
    }

    // 3. Podium Rank 3: Billboard or Rolling Stone or GameSpot
    const billboardKey = findMatchingSourceKey(["billboard", "rolling stone", "gamespot"]);
    if (billboardKey.length > 0) {
      const billboardHeadlines = newsIntelMap[billboardKey] || [];
      if (billboardHeadlines.length > 0) {
        attemptAddHotTopic(billboardKey, billboardHeadlines[0], "Culture Feature");
      }
    }

    // Fallback: If any podium position was missed, backfill from available entertainment feeds
    if (curatedHotTopicsList.length < 3) {
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          const fallbackHeadlines = newsIntelMap[candidateKey] || [];
          for (let index = 0; index < fallbackHeadlines.length && curatedHotTopicsList.length < 3; index++) {
            attemptAddHotTopic(candidateKey, fallbackHeadlines[index], "Showbiz Development");
          }
        }
      }
    }

    // 4. Fill Ranks 4 to 10 from other prominent entertainment publications
    const priorityEntertainmentList = [
      "polygon",
      "screenrant",
      "collider",
      "indiewire",
      "pc gamer",
      "nme",
      "pitchfork",
      "bbc entertainment",
      "dawn images",
      "express tribune entertainment",
      "ndtv movies"
    ];

    for (let pIndex = 0; pIndex < priorityEntertainmentList.length; pIndex++) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      const targetSubstring = priorityEntertainmentList[pIndex];
      for (const candidateKey in newsIntelMap) {
        if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
          if (candidateKey.toLowerCase().includes(targetSubstring)) {
            const sourceHeadlines = newsIntelMap[candidateKey] || [];
            for (let hIndex = 0; hIndex < sourceHeadlines.length; hIndex++) {
              const beforeCount = curatedHotTopicsList.length;
              attemptAddHotTopic(candidateKey, sourceHeadlines[hIndex], "Showbiz Development");
              if (curatedHotTopicsList.length > beforeCount || curatedHotTopicsList.length >= 10) {
                break;
              }
            }
          }
        }
        if (curatedHotTopicsList.length >= 10) {
          break;
        }
      }
    }
  } else {
    // ---------------------------------------------------------------------------
    // Defence & Geopolitics Top 10 Trending Stories (Dynamic, Latest, Non-Hardcoded)
    // Strictly filters out sports/cricket, lifestyle/vape bans, fact-check trivia,
    // portal headers, and stale archives, then ranks live defence stories by
    // multi-source trending volume, freshness, and military/security urgency.
    // ---------------------------------------------------------------------------
    const defenceNoiseKeywordsList = [
      "cricket", "cricketer", "cricketers", "ipl", "psl", "bcci", "pcb", "t20", "odi",
      "wicket", "wickets", "bowler", "batsman", "batter", "innings", "scorecard",
      "world cup", "worldcup", "fifa", "uefa", "olympics", "football", "soccer",
      "tennis", "wimbledon", "premier league", "champions league", "nba", "nfl",
      "formula 1", "f1", "badminton", "hockey", "golf", "champions trophy", "asia cup",
      "vape", "vapes", "vaping", "nicotine", "e-cigarette", "e-cigarettes", "tobacco",
      "smoking ban", "fact-check", "fact check", "ai-manipulated", "college days",
      "dinosaur", "dinosaurs", "paleontologist", "paleontologists", "fossil", "fossils",
      "coral reef", "nobel medicine", "recipe", "recipes", "cooking", "biryani",
      "bollywood", "hollywood", "lollywood", "celebrity", "celebrities", "movie",
      "trailer", "album", "concert", "wedding", "divorce", "horoscope", "tiktok",
      "viral video", "virus cases", "subway attack", "press secretary",
      "communications adviser", "department of defence -", "ministry of defence -",
      "sry gene", "job vacancy", "admit card", "exam result"
    ];

    const staleArchiveMarkersList = [
      "joe biden", "70 million years", "1973 arab-israeli", "1967 war",
      "1982 falklands", "world war i", "world war ii", "cold war",
      "in the 1970s", "in the 1980s", "in the 1990s"
    ];

    const defenceRequiredSignalsList = [
      "defence", "defense", "military", "army", "navy", "air force", "airforce",
      "armed forces", "missile", "ballistic", "hypersonic", "drone", "uav",
      "airstrike", "airstrikes", "strike", "strikes", "attack", "attacks",
      "warship", "submarine", "aircraft carrier", "destroyer", "frigate", "corvette",
      "fighter jet", "stealth", "rafale", "f-16", "f-35", "jf-17", "j-10", "s-400",
      "thaad", "patriot", "iron dome", "nuclear", "warhead", "uranium", "enrichment",
      "troops", "soldier", "soldiers", "martyred", "terrorist", "terrorists",
      "terrorism", "counterterrorism", "militant", "militants", "insurgent",
      "ttp", "bla", "taliban", "houthi", "hamas", "hezbollah", "idf", "irgc",
      "nato", "aukus", "unsc", "security council", "sanctions", "ceasefire",
      "border", "incursion", "diplomat", "diplomacy", "foreign minister",
      "foreign ministry", "summit", "brics", "treaty", "pact", "war", "warfare",
      "conflict", "ispr", "pentagon", "drdo", "ins ", "kashmir", "gaza", "rafah",
      "ukraine", "kyiv", "moscow", "taiwan", "hormuz", "red sea", "reko diq",
      "radar", "artillery", "weapons", "arms deal", "combat", "escalation",
      "retaliation", "deterrence", "corps", "general", "admiral", "commander",
      "operation", "neutralised", "neutralized", "geopolitics", "national security",
      "border security", "airspace", "naval", "regiment", "battalion", "brigade"
    ];

    const highUrgencyDefenceSignalsList = [
      "airstrike", "airstrikes", "missile", "ballistic", "hypersonic", "drone",
      "attack", "strike", "killed", "martyred", "neutralised", "neutralized",
      "warship", "submarine", "nuclear", "incursion", "intercepted", "ceasefire",
      "terrorist", "terrorists", "operation", "troops", "sanctions", "houthi",
      "escalation", "retaliation", "summons", "deployed"
    ];

    const premierDefenceOutletsList = [
      "reuters", "bbc", "ap news", "associated press", "dawn", "express tribune",
      "tribune", "geo tv", "geo news", "defense news", "breaking defense",
      "defense one", "war zone", "usni", "janes", "csis", "al jazeera",
      "national defence", "livefist", "the diplomat", "the news", "idrw",
      "indiandefensenews", "defencexp", "quwa", "firstpost", "ndtv"
    ];

    const genericStopWordsSet = new Set<string>([
      "the", "and", "for", "with", "from", "that", "this", "over", "into",
      "after", "amid", "says", "said", "will", "have", "has", "are", "was",
      "were", "its", "their", "about", "more", "than", "near", "under", "latest"
    ]);

    function isValidLatestDefenceHeadline(candidateHeadlineText: string): boolean {
      if (!isGenuineNewsHeadline(candidateHeadlineText)) {
        return false;
      }
      const lowerHeadline = candidateHeadlineText.trim().toLowerCase();

      // Reject generic portal/landing page titles rather than real news stories
      if (lowerHeadline.includes(" - india ministry of defence") || lowerHeadline.includes("latest news, breaking news")) {
        return false;
      }

      // 1. Strictly block sports/cricket, vapes/nicotine, fact-checks, and lifestyle noise
      for (let noiseIndex = 0; noiseIndex < defenceNoiseKeywordsList.length; noiseIndex++) {
        const noiseWord = defenceNoiseKeywordsList[noiseIndex];
        if (noiseWord.length <= 3) {
          const shortWordRegex = new RegExp("\\b" + noiseWord.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b");
          if (shortWordRegex.test(lowerHeadline)) {
            return false;
          }
        } else if (lowerHeadline.includes(noiseWord)) {
          return false;
        }
      }

      // 2. Reject stale archival or historical retrospective articles
      for (let staleIndex = 0; staleIndex < staleArchiveMarkersList.length; staleIndex++) {
        if (lowerHeadline.includes(staleArchiveMarkersList[staleIndex])) {
          return false;
        }
      }

      // 3. Require at least one positive defence, military, security, or geopolitical signal
      let hasDefenceSignal = false;
      for (let signalIndex = 0; signalIndex < defenceRequiredSignalsList.length; signalIndex++) {
        const signalWord = defenceRequiredSignalsList[signalIndex];
        if (signalWord.length <= 4 && !signalWord.includes(" ")) {
          const signalRegex = new RegExp("\\b" + signalWord.replace(/[.*+?^${}()|[\]\\]/g, "\\$&") + "\\b");
          if (signalRegex.test(lowerHeadline)) {
            hasDefenceSignal = true;
            break;
          }
        } else if (lowerHeadline.includes(signalWord)) {
          hasDefenceSignal = true;
          break;
        }
      }

      return hasDefenceSignal;
    }

    function extractSignificantHeadlineWords(headlineText: string): string[] {
      const cleanedAlpha = headlineText.toLowerCase().replace(/[^a-z0-9\s]/g, " ");
      const rawWords = cleanedAlpha.split(/\s+/);
      const significantWords: string[] = [];
      for (let wordIndex = 0; wordIndex < rawWords.length; wordIndex++) {
        const currentWord = rawWords[wordIndex];
        if (currentWord.length >= 3 && !genericStopWordsSet.has(currentWord)) {
          if (significantWords.indexOf(currentWord) === -1) {
            significantWords.push(currentWord);
          }
        }
      }
      return significantWords;
    }

    function areDefenceHeadlinesNearDuplicate(headlineA: string, headlineB: string): boolean {
      const wordsA = extractSignificantHeadlineWords(headlineA);
      const wordsB = extractSignificantHeadlineWords(headlineB);
      if (wordsA.length === 0 || wordsB.length === 0) {
        return false;
      }
      let sharedWordsCount = 0;
      for (let indexA = 0; indexA < wordsA.length; indexA++) {
        if (wordsB.indexOf(wordsA[indexA]) !== -1) {
          sharedWordsCount = sharedWordsCount + 1;
        }
      }
      const smallerSetLength = Math.min(wordsA.length, wordsB.length);
      const overlapRatio = sharedWordsCount / smallerSetLength;
      return overlapRatio >= 0.5 || sharedWordsCount >= 4;
    }

    function parseTimestampMilliseconds(isoDateString?: string): number {
      if (!isoDateString) {
        return 0;
      }
      const parsedMs = Date.parse(isoDateString);
      return isNaN(parsedMs) ? 0 : parsedMs;
    }

    interface DefenceTrendingCandidate {
      headline_text: string;
      source_name: string;
      source_url: string;
      category_label: string;
      is_fresh: boolean;
      first_seen_at?: string;
      latest_timestamp_ms: number;
      distinct_sources_count: number;
      trending_score: number;
    }

    // Reference time is the run's collected_at timestamp (or current time) so staleness is evaluated accurately
    const runReferenceTimeMs =
      props.rawSourcesData && props.rawSourcesData.collected_at
        ? parseTimestampMilliseconds(props.rawSourcesData.collected_at) || Date.now()
        : Date.now();
    const seventyTwoHoursMs = 72 * 60 * 60 * 1000;
    const twentyFourHoursMs = 24 * 60 * 60 * 1000;
    const twelveHoursMs = 12 * 60 * 60 * 1000;

    function computeDefenceTrendingScore(
      headlineText: string,
      sourceNameText: string,
      distinctSourcesCount: number,
      isFreshStory: boolean,
      freshArticlesCount: number,
      latestTimestampMs: number,
      isTierOneTopic: boolean
    ): number {
      let totalScore = 0;

      // Multi-source confirmation is the strongest signal that a defence story is trending right now
      totalScore = totalScore + distinctSourcesCount * 220;

      // Strongly reward fresh stories discovered in the latest run
      if (isFreshStory) {
        totalScore = totalScore + 400;
      }
      totalScore = totalScore + freshArticlesCount * 40;

      // Reward recency and penalize stale/out-of-date items
      if (latestTimestampMs > 0) {
        const ageMilliseconds = runReferenceTimeMs - latestTimestampMs;
        if (ageMilliseconds <= twelveHoursMs) {
          totalScore = totalScore + 200;
        } else if (ageMilliseconds <= twentyFourHoursMs) {
          totalScore = totalScore + 100;
        } else if (ageMilliseconds > seventyTwoHoursMs) {
          totalScore = totalScore - 600;
        }
      }

      // Boost urgent military/breaking developments
      const lowerHeadline = headlineText.toLowerCase();
      for (let urgentIndex = 0; urgentIndex < highUrgencyDefenceSignalsList.length; urgentIndex++) {
        if (lowerHeadline.includes(highUrgencyDefenceSignalsList[urgentIndex])) {
          totalScore = totalScore + 180;
          break;
        }
      }

      // Boost reputable global wire and specialist defence publishers
      const lowerSource = sourceNameText.toLowerCase();
      for (let outletIndex = 0; outletIndex < premierDefenceOutletsList.length; outletIndex++) {
        if (lowerSource.includes(premierDefenceOutletsList[outletIndex])) {
          totalScore = totalScore + 120;
          break;
        }
      }

      if (isTierOneTopic) {
        totalScore = totalScore + 100;
      }

      return totalScore;
    }

    const defenceCandidatesPool: DefenceTrendingCandidate[] = [];

    // 1. Gather candidates from live Story Clusters (best real-time multi-source trending measure)
    const liveStoryClusters =
      props.rawSourcesData && Array.isArray(props.rawSourcesData.story_clusters)
        ? props.rawSourcesData.story_clusters
        : [];

    for (let clusterIndex = 0; clusterIndex < liveStoryClusters.length; clusterIndex++) {
      const clusterEntry = liveStoryClusters[clusterIndex];
      if (!clusterEntry || typeof clusterEntry !== "object") {
        continue;
      }

      const clusterArticles = Array.isArray(clusterEntry.articles) ? clusterEntry.articles : [];
      let chosenHeadline = String(clusterEntry.representative_headline || "").trim();
      let chosenSourceName = "";
      let chosenArticleUrl = "";
      let newestArticleTimestampMs = 0;
      let newestArticleIsoString: string | undefined = undefined;
      let clusterHasFreshArticle = Boolean(clusterEntry.is_fresh);
      const distinctSourceNamesSet = new Set<string>();

      for (let artIndex = 0; artIndex < clusterArticles.length; artIndex++) {
        const singleArticle = clusterArticles[artIndex];
        if (!singleArticle) {
          continue;
        }
        const artSourceName = String(singleArticle.source_name || "").trim();
        if (artSourceName.length > 0) {
          distinctSourceNamesSet.add(artSourceName.toLowerCase());
        }
        if (singleArticle.is_fresh) {
          clusterHasFreshArticle = true;
        }
        const artTimeMs = parseTimestampMilliseconds(singleArticle.first_seen_at);
        if (artTimeMs > newestArticleTimestampMs) {
          newestArticleTimestampMs = artTimeMs;
          newestArticleIsoString = singleArticle.first_seen_at;
        }
        const artHeadline = String(singleArticle.headline || "").trim();
        const artUrlString = singleArticle.url ? String(singleArticle.url).trim() : "";
        const artHasSpecificUrl = artUrlString.startsWith("http") && !isHomepageOrSectionUrl(artUrlString);
        const chosenHasSpecificUrl = chosenArticleUrl.startsWith("http") && !isHomepageOrSectionUrl(chosenArticleUrl);

        if (artHeadline.length > 0 && isValidLatestDefenceHeadline(artHeadline)) {
          // Prefer an article in this cluster that links directly to the specific article page
          if (chosenSourceName.length === 0 || (!chosenHasSpecificUrl && artHasSpecificUrl)) {
            if (!isValidLatestDefenceHeadline(chosenHeadline) || (!chosenHasSpecificUrl && artHasSpecificUrl)) {
              chosenHeadline = artHeadline;
            }
            chosenSourceName = artSourceName;
            if (artUrlString.startsWith("http")) {
              chosenArticleUrl = artUrlString;
            }
          }
        }
      }

      if (!isValidLatestDefenceHeadline(chosenHeadline)) {
        continue;
      }

      if (chosenSourceName.length === 0) {
        const rawSourceNames = Array.isArray(clusterEntry.source_names) ? clusterEntry.source_names : [];
        if (rawSourceNames.length > 0) {
          chosenSourceName = String(rawSourceNames[0]);
        } else {
          chosenSourceName = "Defence Intelligence";
        }
      }

      const distinctCount = Math.max(
        distinctSourceNamesSet.size,
        Array.isArray(clusterEntry.source_names) ? clusterEntry.source_names.length : 1,
        1
      );
      const freshCount = Number(clusterEntry.fresh_headlines_count || (clusterHasFreshArticle ? 1 : 0));

      const displaySourceLabel =
        distinctCount >= 2
          ? `${chosenSourceName} (+${distinctCount - 1} sources)`
          : chosenSourceName;

      const candidateScore = computeDefenceTrendingScore(
        chosenHeadline,
        chosenSourceName,
        distinctCount,
        clusterHasFreshArticle,
        freshCount,
        newestArticleTimestampMs,
        false
      );

      defenceCandidatesPool.push({
        headline_text: chosenHeadline,
        source_name: displaySourceLabel,
        source_url: chosenArticleUrl || getExactNewsSourceWebsiteUrl(chosenSourceName, props.sourcesList),
        category_label: distinctCount >= 2 ? "Trending Defence" : "Breaking Defence",
        is_fresh: clusterHasFreshArticle,
        first_seen_at: newestArticleIsoString,
        latest_timestamp_ms: newestArticleTimestampMs,
        distinct_sources_count: distinctCount,
        trending_score: candidateScore
      });
    }

    // 2. Gather candidates from synthesized Keywords Topics (Tier 1 & Tier 2)
    const synthesizedTopics =
      props.keywordsData && Array.isArray(props.keywordsData.topics)
        ? props.keywordsData.topics
        : [];

    for (let topicIdx = 0; topicIdx < synthesizedTopics.length; topicIdx++) {
      const topicItem = synthesizedTopics[topicIdx];
      if (!topicItem || !topicItem.label) {
        continue;
      }
      const topicHeadline = String(topicItem.label).trim();
      if (!isValidLatestDefenceHeadline(topicHeadline)) {
        continue;
      }

      const topicSources = Array.isArray(topicItem.sources) ? topicItem.sources : [];
      const distinctTopicSources = new Set<string>();
      let primarySourceName = String(topicItem.source_name || "").trim();
      let primarySourceUrl = String(topicItem.source_url || "").trim();
      let latestTopicTimeMs = parseTimestampMilliseconds(topicItem.first_seen_at);
      let latestTopicIso = topicItem.first_seen_at;

      for (let sIdx = 0; sIdx < topicSources.length; sIdx++) {
        const srcRef = topicSources[sIdx];
        if (!srcRef) {
          continue;
        }
        const sName = String(srcRef.source_name || "").trim();
        if (sName.length > 0) {
          distinctTopicSources.add(sName.toLowerCase());
          if (primarySourceName.length === 0) {
            primarySourceName = sName;
          }
        }
        const refUrlString = srcRef.url ? String(srcRef.url).trim() : "";
        if (refUrlString.startsWith("http")) {
          const primaryIsWeak = primarySourceUrl.length === 0 || isHomepageOrSectionUrl(primarySourceUrl);
          const refIsStrong = !isHomepageOrSectionUrl(refUrlString);
          if (primarySourceUrl.length === 0 || (primaryIsWeak && refIsStrong)) {
            primarySourceUrl = refUrlString;
            if (sName.length > 0) {
              primarySourceName = sName;
            }
          }
        }
        const refMs = parseTimestampMilliseconds(srcRef.first_seen_at);
        if (refMs > latestTopicTimeMs) {
          latestTopicTimeMs = refMs;
          latestTopicIso = srcRef.first_seen_at;
        }
      }

      if (primarySourceName.length === 0) {
        primarySourceName = "Defence Intelligence";
      }

      const distinctCount = Math.max(distinctTopicSources.size, 1);
      const topicIsFresh = Boolean(topicItem.is_fresh);
      const freshSourcesCount = Number(topicItem.fresh_sources_count || (topicIsFresh ? 1 : 0));
      const isTierOne = topicItem.tier === 1;

      const displaySourceLabel =
        distinctCount >= 2
          ? `${primarySourceName} (+${distinctCount - 1} sources)`
          : primarySourceName;

      const candidateScore = computeDefenceTrendingScore(
        topicHeadline,
        primarySourceName,
        distinctCount,
        topicIsFresh,
        freshSourcesCount,
        latestTopicTimeMs,
        isTierOne
      );

      defenceCandidatesPool.push({
        headline_text: topicHeadline,
        source_name: displaySourceLabel,
        source_url: primarySourceUrl || getExactNewsSourceWebsiteUrl(primarySourceName, props.sourcesList),
        category_label: isTierOne ? "Top Defence Story" : "Trending Defence",
        is_fresh: topicIsFresh,
        first_seen_at: latestTopicIso,
        latest_timestamp_ms: latestTopicTimeMs,
        distinct_sources_count: distinctCount,
        trending_score: candidateScore
      });
    }

    // 3. Supplement with individual fresh defence headlines from newsIntelMap if pool is sparse
    for (const sourceKeyName in newsIntelMap) {
      if (Object.prototype.hasOwnProperty.call(newsIntelMap, sourceKeyName)) {
        const headlinesForSource = newsIntelMap[sourceKeyName] || [];
        for (let hlIdx = 0; hlIdx < headlinesForSource.length; hlIdx++) {
          const singleHeadline = String(headlinesForSource[hlIdx] || "").trim();
          if (!isValidLatestDefenceHeadline(singleHeadline)) {
            continue;
          }
          const metaRecord = headlineMetadataMap[singleHeadline];
          const isHeadlineFresh = metaRecord ? Boolean(metaRecord.is_new) : false;
          const headlineFirstSeenAt = metaRecord ? metaRecord.first_seen_at : undefined;
          const headlineTimeMs = parseTimestampMilliseconds(headlineFirstSeenAt);
          const headlineDirectUrl =
            metaRecord && metaRecord.url && metaRecord.url.startsWith("http")
              ? metaRecord.url
              : getExactNewsSourceWebsiteUrl(sourceKeyName, props.sourcesList);

          const candidateScore = computeDefenceTrendingScore(
            singleHeadline,
            sourceKeyName,
            1,
            isHeadlineFresh,
            isHeadlineFresh ? 1 : 0,
            headlineTimeMs,
            false
          );

          defenceCandidatesPool.push({
            headline_text: singleHeadline,
            source_name: sourceKeyName,
            source_url: headlineDirectUrl,
            category_label: "Latest Defence",
            is_fresh: isHeadlineFresh,
            first_seen_at: headlineFirstSeenAt,
            latest_timestamp_ms: headlineTimeMs,
            distinct_sources_count: 1,
            trending_score: candidateScore
          });
        }
      }
    }

    // Procedural sort descending by trending_score, then newest timestamp
    for (let outerIndex = 0; outerIndex < defenceCandidatesPool.length; outerIndex++) {
      for (let innerIndex = outerIndex + 1; innerIndex < defenceCandidatesPool.length; innerIndex++) {
        const outerCandidate = defenceCandidatesPool[outerIndex];
        const innerCandidate = defenceCandidatesPool[innerIndex];
        const shouldSwap =
          innerCandidate.trending_score > outerCandidate.trending_score ||
          (innerCandidate.trending_score === outerCandidate.trending_score &&
            innerCandidate.latest_timestamp_ms > outerCandidate.latest_timestamp_ms);
        if (shouldSwap) {
          defenceCandidatesPool[outerIndex] = innerCandidate;
          defenceCandidatesPool[innerIndex] = outerCandidate;
        }
      }
    }

    // Select top 10 unique, non-overlapping latest trending defence stories
    for (let candidateIndex = 0; candidateIndex < defenceCandidatesPool.length; candidateIndex++) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      const rankedCandidate = defenceCandidatesPool[candidateIndex];

      // Skip near-duplicate stories covering the exact same event
      let isNearDuplicateOfSelected = false;
      for (let selectedIndex = 0; selectedIndex < curatedHotTopicsList.length; selectedIndex++) {
        if (
          areDefenceHeadlinesNearDuplicate(
            rankedCandidate.headline_text,
            curatedHotTopicsList[selectedIndex].headline_text
          )
        ) {
          isNearDuplicateOfSelected = true;
          break;
        }
      }
      if (isNearDuplicateOfSelected) {
        continue;
      }

      attemptAddHotTopic(
        rankedCandidate.source_name,
        rankedCandidate.headline_text,
        rankedCandidate.category_label,
        rankedCandidate.source_url,
        rankedCandidate.is_fresh,
        rankedCandidate.first_seen_at
      );
    }
  } // End of category branch

  // Final fallback pass for non-defence categories only (defence is strictly filtered above)
  if (activeCategorySlug !== "defence") {
    for (const candidateKey in newsIntelMap) {
      if (curatedHotTopicsList.length >= 10) {
        break;
      }
      if (Object.prototype.hasOwnProperty.call(newsIntelMap, candidateKey)) {
        const sourceHeadlines = newsIntelMap[candidateKey] || [];
        for (let hIndex = 0; hIndex < sourceHeadlines.length; hIndex++) {
          if (curatedHotTopicsList.length >= 10) {
            break;
          }
          attemptAddHotTopic(candidateKey, sourceHeadlines[hIndex], "Global Intel");
        }
      }
    }
  }

  // Render the Top 3 Podium Hot Topics items using a traditional for loop
  const renderedPodiumCards = [];
  const podiumItemCount = Math.min(curatedHotTopicsList.length, 3);
  for (let podiumIndex = 0; podiumIndex < podiumItemCount; podiumIndex++) {
    const item = curatedHotTopicsList[podiumIndex];
    const rankNumber = podiumIndex + 1;

    if (rankNumber === 1) {
      // 1st Place Podium (Most orange / deep amber-orange gold) - Entire card is clickable
      renderedPodiumCards.push(
        <a
          key={item.source_name + "_podium_" + rankNumber}
          href={item.source_url}
          target="_blank"
          rel="noreferrer"
          title={"Visit " + item.source_name}
          className="group relative flex flex-col justify-between p-5 rounded-3xl bg-gradient-to-b from-orange-500/15 via-orange-50/70 to-card border border-orange-500/30 hover:from-orange-500/25 dark:from-orange-500/25 dark:via-amber-950/40 dark:to-zinc-950/90 dark:hover:from-orange-500/35 dark:border-orange-500/20 shadow-md shadow-orange-500/5 hover:shadow-[0_0_35px_rgba(249,115,22,0.2)] transition-all duration-300 gap-4 cursor-pointer select-none"
        >
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-9 h-9 rounded-2xl bg-gradient-to-br from-amber-500 via-orange-500 to-amber-600 text-zinc-950 font-black text-sm flex items-center justify-center shadow-[0_0_18px_rgba(249,115,22,0.6)] shrink-0">
                  1
                </span>
                <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-orange-700 dark:text-orange-300 bg-orange-500/20 px-2.5 py-0.5 rounded-full">
                  <Flame className="w-3.5 h-3.5 fill-orange-500 text-orange-500" />
                  Hot
                </span>
                {item.is_fresh ? (
                  <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/20 border border-emerald-500/30 px-2 py-0.5 rounded-full shadow-[0_0_10px_rgba(16,185,129,0.25)]">
                    <Sparkles className="w-3 h-3 text-emerald-400" />
                    NEW
                  </span>
                ) : null}
              </div>
              <div
                className="p-2 rounded-xl text-orange-600 dark:text-orange-400/80 group-hover:text-orange-800 dark:group-hover:text-orange-200 group-hover:bg-orange-500/20 transition-all shrink-0"
              >
                <ExternalLink className="w-4 h-4" />
              </div>
            </div>
            <p className="text-sm font-bold text-foreground group-hover:text-orange-600 dark:group-hover:text-orange-300 transition-colors leading-relaxed line-clamp-3">
              {item.headline_text}
            </p>
          </div>
          <div className="pt-2.5 border-t border-orange-500/20 flex items-center justify-between gap-2 text-[11px]">
            <div
              className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-orange-600 dark:text-orange-300 dark:drop-shadow-[0_0_8px_rgba(249,115,22,0.7)] group-hover:text-orange-700 dark:group-hover:text-orange-100 group-hover:underline transition-all min-w-0"
            >
              <Globe className="w-3.5 h-3.5 text-orange-500 dark:text-orange-400 shrink-0" />
              <span className="truncate">{item.source_name}</span>
              <ExternalLink className="w-2.5 h-2.5 opacity-70 group-hover:opacity-100 shrink-0" />
            </div>
          </div>
        </a>
      );
    } else if (rankNumber === 2) {
      // 2nd Place Podium (Less orange, more yellow / pure warm gold) - Entire card is clickable
      renderedPodiumCards.push(
        <a
          key={item.source_name + "_podium_" + rankNumber}
          href={item.source_url}
          target="_blank"
          rel="noreferrer"
          title={"Visit " + item.source_name}
          className="group relative flex flex-col justify-between p-5 rounded-3xl bg-gradient-to-b from-amber-500/15 via-amber-50/70 to-card border border-amber-500/30 hover:from-amber-500/25 dark:from-amber-500/20 dark:via-yellow-950/30 dark:to-zinc-950/90 dark:hover:from-amber-500/30 dark:border-amber-500/20 shadow-md shadow-amber-500/5 hover:shadow-[0_0_30px_rgba(245,158,11,0.2)] transition-all duration-300 gap-4 cursor-pointer select-none"
        >
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-9 h-9 rounded-2xl bg-gradient-to-br from-yellow-400 via-amber-400 to-amber-500 text-zinc-950 font-black text-sm flex items-center justify-center shadow-[0_0_16px_rgba(245,158,11,0.5)] shrink-0">
                  2
                </span>
                <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-amber-700 dark:text-amber-300 bg-amber-500/20 px-2.5 py-0.5 rounded-full">
                  <Flame className="w-3.5 h-3.5 fill-amber-500 text-amber-500" />
                  Hot
                </span>
                {item.is_fresh ? (
                  <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/20 border border-emerald-500/30 px-2 py-0.5 rounded-full shadow-[0_0_10px_rgba(16,185,129,0.25)]">
                    <Sparkles className="w-3 h-3 text-emerald-400" />
                    NEW
                  </span>
                ) : null}
              </div>
              <div
                className="p-2 rounded-xl text-amber-600 dark:text-amber-400/80 group-hover:text-amber-800 dark:group-hover:text-amber-200 group-hover:bg-amber-500/20 transition-all shrink-0"
              >
                <ExternalLink className="w-4 h-4" />
              </div>
            </div>
            <p className="text-sm font-semibold text-foreground group-hover:text-amber-600 dark:group-hover:text-amber-300 transition-colors leading-relaxed line-clamp-3">
              {item.headline_text}
            </p>
          </div>
          <div className="pt-2.5 border-t border-amber-500/20 flex items-center justify-between gap-2 text-[11px]">
            <div
              className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-amber-600 dark:text-amber-300 dark:drop-shadow-[0_0_8px_rgba(245,158,11,0.7)] group-hover:text-amber-700 dark:group-hover:text-amber-100 group-hover:underline transition-all min-w-0"
            >
              <Globe className="w-3.5 h-3.5 text-amber-500 dark:text-amber-400 shrink-0" />
              <span className="truncate">{item.source_name}</span>
              <ExternalLink className="w-2.5 h-2.5 opacity-70 group-hover:opacity-100 shrink-0" />
            </div>
          </div>
        </a>
      );
    } else {
      // 3rd Place Podium (Lighter yellow hue) - Entire card is clickable
      renderedPodiumCards.push(
        <a
          key={item.source_name + "_podium_" + rankNumber}
          href={item.source_url}
          target="_blank"
          rel="noreferrer"
          title={"Visit " + item.source_name}
          className="group relative flex flex-col justify-between p-5 rounded-3xl bg-gradient-to-b from-yellow-400/15 via-yellow-50/70 to-card border border-yellow-500/30 hover:from-yellow-400/25 dark:from-yellow-300/15 dark:via-zinc-900/80 dark:to-zinc-950/90 dark:hover:from-yellow-300/25 dark:border-yellow-400/20 shadow-md shadow-yellow-500/5 hover:shadow-[0_0_25px_rgba(250,204,21,0.2)] transition-all duration-300 gap-4 cursor-pointer select-none"
        >
          <div className="space-y-3">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className="w-9 h-9 rounded-2xl bg-gradient-to-br from-yellow-200 via-yellow-300 to-amber-300 text-zinc-950 font-black text-sm flex items-center justify-center shadow-[0_0_15px_rgba(250,204,21,0.4)] shrink-0">
                  3
                </span>
                <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-yellow-800 dark:text-yellow-200 bg-yellow-400/20 dark:bg-yellow-300/15 px-2.5 py-0.5 rounded-full">
                  <Flame className="w-3.5 h-3.5 fill-yellow-500 text-yellow-500 dark:fill-yellow-300 dark:text-yellow-300" />
                  Hot
                </span>
                {item.is_fresh ? (
                  <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/20 border border-emerald-500/30 px-2 py-0.5 rounded-full shadow-[0_0_10px_rgba(16,185,129,0.25)]">
                    <Sparkles className="w-3 h-3 text-emerald-400" />
                    NEW
                  </span>
                ) : null}
              </div>
              <div
                className="p-2 rounded-xl text-yellow-600 dark:text-yellow-300/80 group-hover:text-yellow-800 dark:group-hover:text-yellow-100 group-hover:bg-yellow-300/20 transition-all shrink-0"
              >
                <ExternalLink className="w-4 h-4" />
              </div>
            </div>
            <p className="text-sm font-semibold text-foreground group-hover:text-yellow-700 dark:group-hover:text-yellow-200 transition-colors leading-relaxed line-clamp-3">
              {item.headline_text}
            </p>
          </div>
          <div className="pt-2.5 border-t border-yellow-500/20 flex items-center justify-between gap-2 text-[11px]">
            <div
              className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-yellow-700 dark:text-yellow-200 dark:drop-shadow-[0_0_8px_rgba(250,204,21,0.7)] group-hover:text-yellow-800 dark:group-hover:text-yellow-100 group-hover:underline transition-all min-w-0"
            >
              <Globe className="w-3.5 h-3.5 text-yellow-600 dark:text-yellow-300 shrink-0" />
              <span className="truncate">{item.source_name}</span>
              <ExternalLink className="w-2.5 h-2.5 opacity-70 group-hover:opacity-100 shrink-0" />
            </div>
          </div>
        </a>
      );
    }
  }

  // Render Ranks 4 to 10 in a clean, compact 2-column grid using traditional for loop - Entire card is clickable
  const renderedRemainingHotTopicCards = [];
  for (let topicIndex = 3; topicIndex < curatedHotTopicsList.length; topicIndex++) {
    const item = curatedHotTopicsList[topicIndex];
    const rankNumber = topicIndex + 1;

    renderedRemainingHotTopicCards.push(
      <a
        key={item.source_name + "_" + rankNumber}
        href={item.source_url}
        target="_blank"
        rel="noreferrer"
        title={"Visit " + item.source_name}
        className="group relative flex items-center justify-between gap-3.5 p-4 rounded-2xl bg-card hover:bg-muted/60 border border-border/70 dark:bg-zinc-900/40 dark:hover:bg-zinc-850/70 dark:border-border/30 shadow-xs hover:shadow-md transition-all duration-300 cursor-pointer select-none"
      >
        <div className="flex items-start gap-3 flex-1 min-w-0">
          <span className="w-7 h-7 rounded-xl bg-muted text-muted-foreground dark:bg-zinc-800/90 dark:text-zinc-400 font-mono font-bold text-xs flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform mt-0.5">
            {rankNumber}
          </span>
          <div className="space-y-1.5 flex-1 min-w-0">
            <div className="flex items-start justify-between gap-2">
              <p className="text-xs font-medium text-foreground group-hover:text-primary dark:text-zinc-200 dark:group-hover:text-zinc-100 transition-colors leading-relaxed line-clamp-2">
                {item.headline_text}
              </p>
              {item.is_fresh ? (
                <span className="inline-flex items-center gap-1 text-[9px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/20 border border-emerald-500/30 px-1.5 py-0.5 rounded-full shrink-0 shadow-[0_0_8px_rgba(16,185,129,0.2)]">
                  <Sparkles className="w-2.5 h-2.5 text-emerald-400" />
                  NEW
                </span>
              ) : null}
            </div>
            <div>
              <div
                className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-sky-600 dark:text-sky-400 dark:drop-shadow-[0_0_6px_rgba(56,189,248,0.6)] group-hover:text-sky-700 dark:group-hover:text-sky-200 group-hover:underline transition-all"
              >
                <Globe className="w-3 h-3 text-sky-600 dark:text-sky-400 shrink-0" />
                <span className="truncate">{item.source_name}</span>
                <ExternalLink className="w-2.5 h-2.5 opacity-70 group-hover:opacity-100 shrink-0" />
              </div>
            </div>
          </div>
        </div>

        <div
          className="p-2 rounded-xl text-muted-foreground group-hover:text-sky-600 dark:group-hover:text-sky-300 group-hover:bg-sky-500/15 transition-all shrink-0 self-center"
        >
          <ExternalLink className="w-4 h-4" />
        </div>
      </a>
    );
  }

  // Render top 10 keywords as non-interactable, compact colored boxes fitting just around the text
  const renderedProminentKeywordCards = [];
  for (let keywordIndex = 0; keywordIndex < sampleKeywordTerms.length; keywordIndex++) {
    const termString = sampleKeywordTerms[keywordIndex];

    renderedProminentKeywordCards.push(
      <div
        key={"keyword_box_" + keywordIndex}
        className="inline-flex items-center px-3.5 py-1.5 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-xs font-semibold shadow-[0_0_12px_rgba(16,185,129,0.18)] select-none tracking-wide"
      >
        <span>{termString}</span>
      </div>
    );
  }

  const latestRun = props.recentRunsList.length > 0 ? props.recentRunsList[0] : null;
  let activeThemeBadge = "DEFENCE INTEL";
  let activeThemeTagline = "Autonomous Agent Active — Curating real-time defense & breaking global intelligence via Strategic AI Model";

  if (props.availableCategories && props.availableCategories.length > 0) {
    for (let cIdx = 0; cIdx < props.availableCategories.length; cIdx++) {
      const cItem = props.availableCategories[cIdx];
      if (cItem.slug === (props.activeCategory || "defence")) {
        if (cItem.ui_theme) {
          activeThemeBadge = cItem.ui_theme.badge || activeThemeBadge;
          activeThemeTagline = "Autonomous Agent Active — " + (cItem.ui_theme.tagline || activeThemeTagline);
        }
        break;
      }
    }
  }

  return (
    <div className="space-y-6 max-w-6xl py-1 animate-in fade-in-50 duration-300 select-none">
      {/* 1. Sleek Rainbow Banner (Dynamic Category Branding) */}
      <Banner
        variant="rainbow"
        height="2.85rem"
        className="rounded-2xl border border-border/40 dark:border-white/10 shadow-[0_0_30px_rgba(59,130,246,0.15)] overflow-hidden"
      >
        <div className="flex items-center gap-2.5 text-xs font-medium text-foreground">
          <span
            className={
              "inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-semibold " +
              (activeCategorySlug === "sports"
                ? "bg-emerald-500/20 text-emerald-400 border border-emerald-500/30 shadow-[0_0_10px_rgba(16,185,129,0.3)]"
                : activeCategorySlug === "health"
                ? "bg-rose-500/20 text-rose-400 border border-rose-500/30 shadow-[0_0_10px_rgba(244,63,94,0.3)]"
                : activeCategorySlug === "research"
                ? "bg-purple-500/20 text-purple-400 border border-purple-500/30 shadow-[0_0_10px_rgba(168,85,247,0.3)]"
                : activeCategorySlug === "finance"
                ? "bg-amber-500/20 text-amber-400 border border-amber-500/30 shadow-[0_0_10px_rgba(245,158,11,0.3)]"
                : activeCategorySlug === "technology"
                ? "bg-cyan-500/20 text-cyan-400 border border-cyan-500/30 shadow-[0_0_10px_rgba(6,182,212,0.3)]"
                : activeCategorySlug === "entertainment"
                ? "bg-fuchsia-500/20 text-fuchsia-400 border border-fuchsia-500/30 shadow-[0_0_10px_rgba(217,70,239,0.3)]"
                : "bg-primary/20 text-primary border border-primary/30 shadow-[0_0_10px_rgba(59,130,246,0.3)]")
            }
          >
            <Zap className="w-3 h-3" />
            {activeThemeBadge}
          </span>
          <span className="font-semibold text-foreground dark:text-zinc-100">
            {activeThemeTagline}
          </span>
        </div>
      </Banner>

      {/* Category Selection Bar (Positioned directly above Run Pipeline) */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 p-3 rounded-2xl bg-card border border-border/70 shadow-xs">
        <div className="flex items-center gap-3 flex-wrap">
          <span className="text-xs font-bold uppercase tracking-wider text-muted-foreground">
            Category Focus:
          </span>
          <div className="inline-flex p-1 rounded-xl bg-muted/70 dark:bg-zinc-900/80 border border-border/40 gap-1.5 flex-wrap">
            {props.availableCategories && props.availableCategories.length > 0 ? (
              props.availableCategories.map(function (cat) {
                const isSelected = activeCategorySlug === cat.slug;
                return (
                  <button
                    key={cat.slug}
                    type="button"
                    disabled={props.isPipelineActive}
                    onClick={function () {
                      if (props.onSelectCategory) {
                        props.onSelectCategory(cat.slug);
                      }
                    }}
                    className={
                      "inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-bold transition-all duration-200 cursor-pointer disabled:opacity-50 " +
                      (isSelected
                        ? cat.slug === "sports"
                          ? "bg-emerald-600 text-white shadow-md shadow-emerald-500/30 border-2 border-emerald-400 dark:border-emerald-300"
                          : cat.slug === "health"
                          ? "bg-rose-600 text-white shadow-md shadow-rose-500/30 border-2 border-rose-400 dark:border-rose-300"
                          : cat.slug === "research"
                          ? "bg-purple-600 text-white shadow-md shadow-purple-500/30 border-2 border-purple-400 dark:border-purple-300"
                          : cat.slug === "finance"
                          ? "bg-amber-600 text-white shadow-md shadow-amber-500/30 border-2 border-amber-400 dark:border-amber-300"
                          : cat.slug === "technology"
                          ? "bg-cyan-600 text-white shadow-md shadow-cyan-500/30 border-2 border-cyan-400 dark:border-cyan-300"
                          : cat.slug === "entertainment"
                          ? "bg-fuchsia-600 text-white shadow-md shadow-fuchsia-500/30 border-2 border-fuchsia-400 dark:border-fuchsia-300"
                          : "bg-blue-600 text-white shadow-md shadow-blue-500/30 border-2 border-blue-400 dark:border-blue-300"
                        : "text-muted-foreground hover:text-foreground bg-background/60 hover:bg-background border border-border/80 dark:border-zinc-700 hover:border-foreground/30 shadow-xs")
                    }
                  >
                    <span>
                      {cat.slug === "sports"
                        ? "🏆"
                        : cat.slug === "health"
                        ? "🩺"
                        : cat.slug === "research"
                        ? "🔬"
                        : cat.slug === "finance"
                        ? "📈"
                        : cat.slug === "technology"
                        ? "💻"
                        : cat.slug === "entertainment"
                        ? "🎬"
                        : "🛡️"}
                    </span>
                    <span>{cat.name}</span>
                    {cat.is_default ? (
                      <span className="text-[10px] opacity-75 font-normal">(Default)</span>
                    ) : null}
                  </button>
                );
              })
            ) : (
              <span className="text-xs text-muted-foreground px-2">Defence & Geopolitics</span>
            )}
          </div>
        </div>
      </div>

      {/* Top Header Execution Timestamp (Prominent Text Size) */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 px-1">
        <div className="flex items-center gap-2.5 text-sm sm:text-base font-medium text-muted-foreground">
          <Calendar className="w-5 h-5 text-primary shrink-0" />
          <span>
            Last executed on:{" "}
            <strong className="text-foreground font-bold">
              {latestRun
                ? formatDashboardDate(latestRun.finished_at || latestRun.started_at)
                : "No runs executed yet"}
            </strong>
          </span>
        </div>

        <div className="flex items-center gap-3">
          {latestRun && (
            <span
              className={
                "text-xs font-mono px-3.5 py-1 rounded-full font-semibold " +
                (latestRun.status === "completed"
                  ? "bg-emerald-500/15 text-emerald-500 dark:text-emerald-400 shadow-[0_0_12px_rgba(16,185,129,0.2)]"
                  : "bg-amber-500/15 text-amber-500 dark:text-amber-400 shadow-[0_0_12px_rgba(245,158,11,0.2)]")
              }
            >
              {latestRun.status.toUpperCase()}
            </span>
          )}

          <button
            onClick={function () {
              if (window.confirm("Are you sure you want to clear all stored intelligence records? This will reset all counts and start completely fresh.")) {
                props.onClearDatabase();
              }
            }}
            disabled={props.isPipelineActive}
            className="group inline-flex items-center gap-2 px-3.5 py-2 rounded-2xl bg-red-500/10 hover:bg-red-500/20 text-red-500 dark:text-red-400 hover:text-red-600 dark:hover:text-red-300 border border-red-500/20 font-medium text-xs shadow-md hover:shadow-[0_0_15px_rgba(239,68,68,0.2)] hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200 cursor-pointer disabled:opacity-40"
            title="Clear all stored intelligence runs and reset dashboard stats"
          >
            <Trash2 className="w-3.5 h-3.5 transition-transform group-hover:scale-110" />
            <span>Clear Stored Records</span>
          </button>

          <button
            onClick={function () {
              props.onStartPipeline();
            }}
            disabled={props.isPipelineActive}
            className="group relative inline-flex items-center gap-2 px-4 py-2 rounded-2xl bg-gradient-to-r from-blue-600 via-indigo-600 to-blue-500 hover:from-blue-500 hover:to-indigo-500 text-white font-bold text-xs shadow-lg shadow-blue-500/30 hover:shadow-blue-500/50 hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200 cursor-pointer disabled:opacity-50"
            title="Incremental run: synthesizes topics on top of already fetched results"
          >
            <Play className="w-3.5 h-3.5 fill-current transition-transform group-hover:scale-110" />
            <span>
              {props.isPipelineActive ? "Pipeline Running..." : "Run Pipeline"}
            </span>
          </button>

          {props.onStartNewPipeline && (
            <button
              onClick={function () {
                props.onStartNewPipeline!();
              }}
              disabled={props.isPipelineActive}
              className="group relative inline-flex items-center gap-2 px-4 py-2 rounded-2xl bg-gradient-to-r from-emerald-600 via-teal-600 to-emerald-500 hover:from-emerald-500 hover:to-teal-500 text-white font-bold text-xs shadow-lg shadow-emerald-500/30 hover:shadow-emerald-500/50 hover:-translate-y-0.5 active:translate-y-0 transition-all duration-200 cursor-pointer disabled:opacity-50"
              title="Fresh run: starts a new standalone run from scratch and saves it in DB alongside previous runs"
            >
              <Sparkles className="w-3.5 h-3.5 transition-transform group-hover:scale-110" />
              <span>
                {props.isPipelineActive ? "Running..." : "Run New Pipeline"}
              </span>
            </button>
          )}
        </div>
      </div>

      {/* 2. Main Stat Boxes */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-5">
        {/* Active Sources */}
        <div className="p-5 rounded-3xl bg-gradient-to-b from-blue-500/10 via-card to-card border border-border/70 hover:from-blue-500/15 dark:from-blue-500/10 dark:via-zinc-900/60 dark:to-zinc-900/40 dark:border-transparent shadow-xs hover:shadow-md dark:shadow-xl dark:shadow-black/20 hover:shadow-[0_0_30px_rgba(59,130,246,0.18)] transition-all duration-300 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="w-8 h-8 rounded-xl flex items-center justify-center bg-blue-500/20 text-blue-500 dark:text-blue-400 shadow-[0_0_12px_rgba(59,130,246,0.25)]">
                <Globe className="w-4 h-4" />
              </span>
              <p className="text-xs font-semibold text-muted-foreground">Active Sources</p>
            </div>
          </div>
          <div className="space-y-2">
            <p className="text-3xl font-extrabold text-foreground font-mono tracking-tight">{props.activeSourcesCount}</p>
            <div className="w-full h-1.5 rounded-full bg-muted dark:bg-zinc-800/80 overflow-hidden">
              <div className="h-full rounded-full bg-blue-500 shadow-[0_0_10px_rgba(59,130,246,0.8)]" style={{ width: "85%" }}></div>
            </div>
          </div>
        </div>

        {/* Trends Ingested */}
        <div className="p-5 rounded-3xl bg-gradient-to-b from-amber-500/10 via-card to-card border border-border/70 hover:from-amber-500/15 dark:from-amber-500/10 dark:via-zinc-900/60 dark:to-zinc-900/40 dark:border-transparent shadow-xs hover:shadow-md dark:shadow-xl dark:shadow-black/20 hover:shadow-[0_0_30px_rgba(245,158,11,0.18)] transition-all duration-300 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="w-8 h-8 rounded-xl flex items-center justify-center bg-amber-500/20 text-amber-500 dark:text-amber-400 shadow-[0_0_12px_rgba(245,158,11,0.25)]">
                <Flame className="w-4 h-4" />
              </span>
              <p className="text-xs font-semibold text-muted-foreground">Trends Ingested</p>
            </div>
          </div>
          <div className="space-y-2">
            <p className="text-3xl font-extrabold text-foreground font-mono tracking-tight">{totalTrendsCount}</p>
            <div className="w-full h-1.5 rounded-full bg-muted dark:bg-zinc-800/80 overflow-hidden">
              <div className="h-full rounded-full bg-amber-500 shadow-[0_0_10px_rgba(245,158,11,0.8)]" style={{ width: "70%" }}></div>
            </div>
          </div>
        </div>

        {/* Tweets Mined */}
        <div className="p-5 rounded-3xl bg-gradient-to-b from-purple-500/10 via-card to-card border border-border/70 hover:from-purple-500/15 dark:from-purple-500/10 dark:via-zinc-900/60 dark:to-zinc-900/40 dark:border-transparent shadow-xs hover:shadow-md dark:shadow-xl dark:shadow-black/20 hover:shadow-[0_0_30px_rgba(139,92,246,0.18)] transition-all duration-300 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="w-8 h-8 rounded-xl flex items-center justify-center bg-purple-500/20 text-purple-500 dark:text-purple-400 shadow-[0_0_12px_rgba(139,92,246,0.25)]">
                <MessageSquare className="w-4 h-4" />
              </span>
              <p className="text-xs font-semibold text-muted-foreground">Tweets Mined</p>
            </div>
          </div>
          <div className="space-y-2">
            <p className="text-3xl font-extrabold text-foreground font-mono tracking-tight">{totalTweetsCount}</p>
            <div className="w-full h-1.5 rounded-full bg-muted dark:bg-zinc-800/80 overflow-hidden">
              <div className="h-full rounded-full bg-purple-500 shadow-[0_0_10px_rgba(139,92,246,0.8)]" style={{ width: "90%" }}></div>
            </div>
          </div>
        </div>

        {/* Synthesized Keywords */}
        <div className="p-5 rounded-3xl bg-gradient-to-b from-emerald-500/10 via-card to-card border border-border/70 hover:from-emerald-500/15 dark:from-emerald-500/10 dark:via-zinc-900/60 dark:to-zinc-900/40 dark:border-transparent shadow-xs hover:shadow-md dark:shadow-xl dark:shadow-black/20 hover:shadow-[0_0_30px_rgba(16,185,129,0.18)] transition-all duration-300 space-y-3">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2.5">
              <span className="w-8 h-8 rounded-xl flex items-center justify-center bg-emerald-500/20 text-emerald-500 dark:text-emerald-400 shadow-[0_0_12px_rgba(16,185,129,0.25)]">
                <Tags className="w-4 h-4" />
              </span>
              <p className="text-xs font-semibold text-muted-foreground">Synthesized Keywords</p>
            </div>
          </div>
          <div className="space-y-2">
            <p className="text-3xl font-extrabold text-foreground font-mono tracking-tight">{totalKeywordsCount}</p>
            <div className="w-full h-1.5 rounded-full bg-muted dark:bg-zinc-800/80 overflow-hidden">
              <div className="h-full rounded-full bg-emerald-500 shadow-[0_0_10px_rgba(16,185,129,0.8)]" style={{ width: "100%" }}></div>
            </div>
          </div>
        </div>
      </div>

      {/* 3. Top 10 Trending Hot Topics (Podium Showcase for Top 3, NO outer border box) */}
      <div className="w-full rounded-3xl bg-card border border-border/60 dark:bg-zinc-900/40 dark:border-none p-6 backdrop-blur-xl shadow-xs dark:shadow-2xl dark:shadow-black/30 space-y-6">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-border/60 dark:border-zinc-800/40 pb-4">
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-2xl bg-amber-500/15 text-amber-500 dark:text-amber-400 shadow-[0_0_20px_rgba(245,158,11,0.25)]">
              <Flame className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-base font-bold text-foreground">Top Trends</h3>
            </div>
          </div>

          <button
            onClick={() => props.onNavigateTab("trends")}
            className="text-xs text-amber-600 dark:text-amber-400 hover:text-amber-700 dark:hover:text-amber-300 hover:underline font-medium flex items-center gap-1.5 cursor-pointer shrink-0"
          >
            <span>Explore All Trending Topics</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Podium Row for Top 3 Stories - Spaced evenly across full width */}
        {renderedPodiumCards.length > 0 ? (
          <div className="space-y-4">
            <div className="grid grid-cols-1 md:grid-cols-3 gap-5 w-full">
              {renderedPodiumCards}
            </div>

            {/* Remaining Stories */}
            {renderedRemainingHotTopicCards.length > 0 && (
              <div className="pt-3 space-y-3">
                <span className="text-[11px] font-semibold text-muted-foreground uppercase tracking-wider block">
                  Additional Trending Stories
                </span>
                <div className="grid grid-cols-1 lg:grid-cols-2 gap-3.5">
                  {renderedRemainingHotTopicCards}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="p-12 text-center text-xs text-muted-foreground bg-muted/30 rounded-2xl space-y-2 border border-border/50">
            <Newspaper className="w-8 h-8 text-muted-foreground/60 mx-auto" />
            <p className="text-foreground font-semibold">No Hot Topics Available Yet</p>
            <p className="text-muted-foreground">
              {isResearchCategory
                ? "Run the pipeline to ingest breakthrough science discoveries and peer-reviewed research publications."
                : isSportsCategory
                ? "Run the pipeline to ingest live scores, match results, and global tournament intelligence."
                : isHealthCategory
                ? "Run the pipeline to ingest clinical trials, disease treatments, and public health bulletins."
                : isFinanceCategory
                ? "Run the pipeline to ingest market indexes, central banking actions, earnings, and commodity movements."
                : isTechCategory
                ? "Run the pipeline to ingest enterprise computing, semiconductor releases, cybersecurity alerts, and consumer tech."
                : isEntertainmentCategory
                ? "Run the pipeline to ingest cinema releases, box office stats, streaming premieres, and gaming news."
                : "Run the pipeline to ingest headlines from Defense News, The News International, and global wire feeds."}
            </p>
          </div>
        )}
      </div>

      {/* 4. Keywords Section */}
      <div className="w-full rounded-3xl bg-card border border-border/60 dark:bg-zinc-900/40 dark:border-none p-6 backdrop-blur-xl shadow-xs dark:shadow-2xl dark:shadow-black/30 space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-border/60 dark:border-zinc-800/40 pb-4">
          <div className="flex items-center gap-3">
            <div className="w-9 h-9 rounded-2xl bg-emerald-500/15 text-emerald-500 dark:text-emerald-400 flex items-center justify-center shadow-[0_0_18px_rgba(16,185,129,0.25)]">
              <Tags className="w-4 h-4" />
            </div>
            <div>
              <h3 className="text-base font-bold text-foreground">Keywords</h3>
              <p className="text-xs text-muted-foreground">
                Strategic AI synthesized intelligence keywords
              </p>
            </div>
          </div>

          <button
            onClick={() => props.onNavigateTab("keywords")}
            className="text-xs text-emerald-600 dark:text-emerald-400 hover:text-emerald-700 dark:hover:text-emerald-300 hover:underline font-medium cursor-pointer flex items-center gap-1.5 shrink-0"
          >
            <span>Inspect All Keywords ({totalKeywordsCount})</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        </div>

        {/* Compact Colored Keyword Boxes (Tight around text, non-interactable) */}
        {renderedProminentKeywordCards.length > 0 ? (
          <div className="flex flex-wrap items-center gap-2.5 pt-1">
            {renderedProminentKeywordCards}
          </div>
        ) : (
          <p className="text-xs text-muted-foreground italic py-4">
            Run the intelligence pipeline to generate strategic keywords via Strategic AI Engine.
          </p>
        )}
      </div>

      {/* 5. Sleek Navigation Cards with Rounded Edges & Smooth Glow */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 select-none">
        <button
          onClick={() => props.onNavigateTab("trends")}
          className="p-5 rounded-3xl bg-card hover:bg-muted/60 border border-border/60 dark:bg-zinc-900/60 dark:hover:bg-zinc-850/90 cursor-pointer transition-all duration-300 group shadow-xs dark:shadow-lg dark:shadow-black/20 hover:shadow-[0_0_25px_rgba(245,158,11,0.15)] flex items-center justify-between"
        >
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-2xl bg-amber-500/15 text-amber-500 dark:text-amber-400 group-hover:scale-105 transition-transform shadow-[0_0_12px_rgba(245,158,11,0.15)]">
              <Flame className="w-4 h-4" />
            </div>
            <div className="text-left">
              <p className="text-xs font-semibold text-foreground group-hover:text-amber-600 dark:group-hover:text-amber-300 transition-colors">Trending Topics</p>
              <p className="text-[10px] text-muted-foreground">Live hot news & X explore</p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-muted-foreground group-hover:text-amber-500 group-hover:translate-x-1 transition-all" />
        </button>

        <button
          onClick={() => props.onNavigateTab("headlines")}
          className="p-5 rounded-3xl bg-card hover:bg-muted/60 border border-border/60 dark:bg-zinc-900/60 dark:hover:bg-zinc-850/90 cursor-pointer transition-all duration-300 group shadow-xs dark:shadow-lg dark:shadow-black/20 hover:shadow-[0_0_25px_rgba(59,130,246,0.15)] flex items-center justify-between"
        >
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-2xl bg-blue-500/15 text-blue-500 dark:text-blue-400 group-hover:scale-105 transition-transform shadow-[0_0_12px_rgba(59,130,246,0.15)]">
              <Globe className="w-4 h-4" />
            </div>
            <div className="text-left">
              <p className="text-xs font-semibold text-foreground group-hover:text-blue-600 dark:group-hover:text-blue-300 transition-colors">News Headlines</p>
              <p className="text-[10px] text-muted-foreground">{props.activeSourcesCount > 0 ? "All " + props.activeSourcesCount + " active media feeds" : "Authoritative media feeds"}</p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-muted-foreground group-hover:text-blue-500 group-hover:translate-x-1 transition-all" />
        </button>

        <button
          onClick={() => props.onNavigateTab("history")}
          className="p-5 rounded-3xl bg-card hover:bg-muted/60 border border-border/60 dark:bg-zinc-900/60 dark:hover:bg-zinc-850/90 cursor-pointer transition-all duration-300 group shadow-xs dark:shadow-lg dark:shadow-black/20 hover:shadow-[0_0_25px_rgba(16,185,129,0.15)] flex items-center justify-between"
        >
          <div className="flex items-center gap-3">
            <div className="p-2.5 rounded-2xl bg-emerald-500/15 text-emerald-500 dark:text-emerald-400 group-hover:scale-105 transition-transform shadow-[0_0_12px_rgba(16,185,129,0.15)]">
              <Calendar className="w-4 h-4" />
            </div>
            <div className="text-left">
              <p className="text-xs font-semibold text-foreground group-hover:text-emerald-600 dark:group-hover:text-emerald-300 transition-colors">Run History</p>
              <p className="text-[10px] text-muted-foreground">Archived Intelligence History</p>
            </div>
          </div>
          <ArrowRight className="w-4 h-4 text-muted-foreground group-hover:text-emerald-500 group-hover:translate-x-1 transition-all" />
        </button>
      </div>
    </div>
  );
}
