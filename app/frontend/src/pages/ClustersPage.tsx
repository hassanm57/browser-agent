import { useState, useEffect, useRef } from "react";
import {
  Network,
  Search,
  ExternalLink,
  ZoomIn,
  ZoomOut,
  RotateCcw,
  X,
  Globe,
  Layers,
  RefreshCw,
  CheckCircle2,
  Sparkles
} from "lucide-react";
import type {
  ClusterVisualizationData,
  ClusterVisualizationItem,
  ClusterVisualizationArticle
} from "../types";

interface ClustersPageProps {
  backendApiBaseUrl: string;
  activeCategory?: string;
}

export function ClustersPage(props: ClustersPageProps) {
  // Visualization data fetched from backend
  const [visualizationData, setVisualizationData] = useState<ClusterVisualizationData | null>(null);
  const [isLoadingData, setIsLoadingData] = useState<boolean>(true);
  const [loadingErrorMessage, setLoadingErrorMessage] = useState<string | null>(null);

  // View controls: clusters vs individual articles
  const [currentViewMode, setCurrentViewMode] = useState<"clusters" | "articles">("clusters");

  // Projection algorithm: PCA vs t-SNE
  const [currentProjectionAlgorithm, setCurrentProjectionAlgorithm] = useState<"tsne" | "pca">("tsne");

  // Filtering state - all clusters displayed in space by default
  const [searchFilterQuery, setSearchFilterQuery] = useState<string>("");
  const [isMultiSourceOnlyFilterActive, setIsMultiSourceOnlyFilterActive] = useState<boolean>(false);
  const [selectedSourceFilterName, setSelectedSourceFilterName] = useState<string>("");

  // Interactive selection state
  const [selectedClusterItem, setSelectedClusterItem] = useState<ClusterVisualizationItem | null>(null);
  const [hoveredClusterId, setHoveredClusterId] = useState<number | null>(null);
  const [hoveredArticleItem, setHoveredArticleItem] = useState<ClusterVisualizationArticle | null>(null);
  const [tooltipCoordinates, setTooltipCoordinates] = useState<{ x: number; y: number } | null>(null);

  // Pan and zoom state for SVG viewport
  const [zoomScaleFactor, setZoomScaleFactor] = useState<number>(1.0);
  const [panOffsetXCoordinate, setPanOffsetXCoordinate] = useState<number>(0);
  const [panOffsetYCoordinate, setPanOffsetYCoordinate] = useState<number>(0);
  const [isMouseDraggingCanvas, setIsMouseDraggingCanvas] = useState<boolean>(false);
  const [dragStartPoint, setDragStartPoint] = useState<{ x: number; y: number }>({ x: 0, y: 0 });

  const svgCanvasContainerReference = useRef<HTMLDivElement | null>(null);

  // Fetch cluster visualization data from the backend
  function fetchClustersVisualizationData() {
    setIsLoadingData(true);
    setLoadingErrorMessage(null);

    const categoryParameter = props.activeCategory || "defence";
    const apiUrl = props.backendApiBaseUrl + "/api/clusters/visualization?category=" + encodeURIComponent(categoryParameter);
    fetch(apiUrl)
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP error with status code " + response.status);
        }
        return response.json();
      })
      .then(function (parsedData: ClusterVisualizationData) {
        setVisualizationData(parsedData);
        setIsLoadingData(false);
      })
      .catch(function (error: Error) {
        console.error("Failed to load cluster visualization data:", error);
        setLoadingErrorMessage(error.message || "Failed to load cluster visualization data");
        setIsLoadingData(false);
      });
  }

  // Load data on initial mount and when active category changes
  useEffect(function () {
    fetchClustersVisualizationData();
  }, [props.backendApiBaseUrl, props.activeCategory]);

  // Handle zooming via mouse scroll wheel
  function handleCanvasWheelZoom(wheelEvent: React.WheelEvent<HTMLDivElement>) {
    wheelEvent.preventDefault();
    const zoomDelta = wheelEvent.deltaY * -0.0015;
    let newScaleFactor = zoomScaleFactor + zoomDelta;
    if (newScaleFactor < 0.4) {
      newScaleFactor = 0.4;
    }
    if (newScaleFactor > 5.0) {
      newScaleFactor = 5.0;
    }
    setZoomScaleFactor(newScaleFactor);
  }

  // Handle canvas panning on mouse drag
  function handleCanvasMouseDown(mouseEvent: React.MouseEvent<SVGSVGElement>) {
    if (mouseEvent.button !== 0) {
      return; // Only pan on primary left mouse button
    }
    setIsMouseDraggingCanvas(true);
    setDragStartPoint({
      x: mouseEvent.clientX - panOffsetXCoordinate,
      y: mouseEvent.clientY - panOffsetYCoordinate
    });
  }

  function handleCanvasMouseMove(mouseEvent: React.MouseEvent<SVGSVGElement>) {
    if (!isMouseDraggingCanvas) {
      return;
    }
    const updatedOffsetX = mouseEvent.clientX - dragStartPoint.x;
    const updatedOffsetY = mouseEvent.clientY - dragStartPoint.y;
    setPanOffsetXCoordinate(updatedOffsetX);
    setPanOffsetYCoordinate(updatedOffsetY);
  }

  function handleCanvasMouseUp() {
    setIsMouseDraggingCanvas(false);
  }

  // Reset zoom and pan to initial default values
  function handleResetView() {
    setZoomScaleFactor(1.0);
    setPanOffsetXCoordinate(0);
    setPanOffsetYCoordinate(0);
  }

  function handleZoomIn() {
    let nextZoom = zoomScaleFactor + 0.3;
    if (nextZoom > 5.0) {
      nextZoom = 5.0;
    }
    setZoomScaleFactor(nextZoom);
  }

  function handleZoomOut() {
    let nextZoom = zoomScaleFactor - 0.3;
    if (nextZoom < 0.4) {
      nextZoom = 0.4;
    }
    setZoomScaleFactor(nextZoom);
  }

  // Loading state render
  if (isLoadingData) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[500px] text-center space-y-4">
        <RefreshCw className="w-8 h-8 text-primary animate-spin" />
        <div className="space-y-1">
          <h3 className="text-sm font-semibold text-foreground">Generating 2D Cluster Graph...</h3>
          <p className="text-xs text-muted-foreground max-w-sm">
            Calculating SentenceTransformer dense semantic embeddings and projecting HDBSCAN story clusters via t-SNE and PCA.
          </p>
        </div>
      </div>
    );
  }

  // Error state render
  if (loadingErrorMessage || !visualizationData || visualizationData.clusters.length === 0) {
    return (
      <div className="p-12 text-center text-muted-foreground space-y-3">
        <Network className="w-8 h-8 text-muted-foreground/60 mx-auto" />
        <h3 className="text-sm font-semibold text-foreground">No Story Clusters Available</h3>
        <p className="text-xs text-muted-foreground max-w-md mx-auto">
          {loadingErrorMessage || "Please run the intelligence pipeline first to ingest news sources and form story clusters."}
        </p>
        <button
          onClick={fetchClustersVisualizationData}
          className="mt-4 inline-flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md bg-primary text-primary-foreground hover:bg-primary/90 transition-colors"
        >
          <RefreshCw className="w-3.5 h-3.5" />
          Retry Loading
        </button>
      </div>
    );
  }

  const allClustersList = visualizationData.clusters;
  const allArticlesList = visualizationData.articles;
  const cleanSearchQuery = searchFilterQuery.trim().toLowerCase();

  // Filter clusters using traditional procedural loops
  const filteredClustersList: ClusterVisualizationItem[] = [];
  for (let clusterIndex = 0; clusterIndex < allClustersList.length; clusterIndex++) {
    const clusterRecord = allClustersList[clusterIndex];

    // Filter by multi-source toggle
    if (isMultiSourceOnlyFilterActive && !clusterRecord.multi_source) {
      continue;
    }

    // Filter by specific news source
    if (selectedSourceFilterName) {
      let isSourceFoundInCluster = false;
      for (let sourceIndex = 0; sourceIndex < clusterRecord.source_names.length; sourceIndex++) {
        if (clusterRecord.source_names[sourceIndex] === selectedSourceFilterName) {
          isSourceFoundInCluster = true;
          break;
        }
      }
      if (!isSourceFoundInCluster) {
        continue;
      }
    }

    // Filter by search text query
    if (cleanSearchQuery) {
      const headlineMatches = clusterRecord.representative_headline.toLowerCase().indexOf(cleanSearchQuery) !== -1;
      let memberHeadlineMatches = false;
      for (let articleIndex = 0; articleIndex < clusterRecord.articles.length; articleIndex++) {
        const articleItem = clusterRecord.articles[articleIndex];
        if (articleItem.headline.toLowerCase().indexOf(cleanSearchQuery) !== -1 ||
            articleItem.source_name.toLowerCase().indexOf(cleanSearchQuery) !== -1) {
          memberHeadlineMatches = true;
          break;
        }
      }
      if (!headlineMatches && !memberHeadlineMatches) {
        continue;
      }
    }

    filteredClustersList.push(clusterRecord);
  }

  // Filter individual articles using traditional procedural loops
  const filteredArticlesList: ClusterVisualizationArticle[] = [];
  for (let articleIndex = 0; articleIndex < allArticlesList.length; articleIndex++) {
    const articleRecord = allArticlesList[articleIndex];

    // Filter by multi-source toggle
    if (isMultiSourceOnlyFilterActive && !articleRecord.multi_source) {
      continue;
    }

    // Filter by specific news source
    if (selectedSourceFilterName && articleRecord.source_name !== selectedSourceFilterName) {
      continue;
    }

    // Filter by search query
    if (cleanSearchQuery) {
      const headlineMatch = articleRecord.headline.toLowerCase().indexOf(cleanSearchQuery) !== -1;
      const sourceMatch = articleRecord.source_name.toLowerCase().indexOf(cleanSearchQuery) !== -1;
      const topicMatch = articleRecord.representative_headline.toLowerCase().indexOf(cleanSearchQuery) !== -1;
      if (!headlineMatch && !sourceMatch && !topicMatch) {
        continue;
      }
    }

    filteredArticlesList.push(articleRecord);
  }

  // Render news source select options using procedural loop
  function renderSourceFilterOptions() {
    const sourceOptionElements = [];
    sourceOptionElements.push(
      <option key="all_sources" value="">
        All News Sources ({visualizationData?.sources_summary.length || 0})
      </option>
    );

    const summaryList = visualizationData?.sources_summary || [];
    for (let sourceIndex = 0; sourceIndex < summaryList.length; sourceIndex++) {
      const sourceSummaryItem = summaryList[sourceIndex];
      sourceOptionElements.push(
        <option key={sourceSummaryItem.source_name} value={sourceSummaryItem.source_name}>
          {sourceSummaryItem.source_name} ({sourceSummaryItem.count})
        </option>
      );
    }
    return sourceOptionElements;
  }

  // Render cluster nodes in SVG using procedural loop
  function renderClusterNodes() {
    const renderedNodes = [];

    for (let clusterIndex = 0; clusterIndex < filteredClustersList.length; clusterIndex++) {
      const clusterRecord = filteredClustersList[clusterIndex];

      // Coordinate based on selected projection algorithm
      const coordinateX = currentProjectionAlgorithm === "tsne" ? clusterRecord.tsne_x : clusterRecord.pca_x;
      const coordinateY = currentProjectionAlgorithm === "tsne" ? clusterRecord.tsne_y : clusterRecord.pca_y;

      const isSelected = selectedClusterItem && selectedClusterItem.cluster_id === clusterRecord.cluster_id;
      const isHovered = hoveredClusterId === clusterRecord.cluster_id;

      // Circle radius scales with number of articles in the cluster
      let circleRadius = 7;
      if (clusterRecord.headline_count >= 6) {
        circleRadius = 16;
      } else if (clusterRecord.headline_count >= 4) {
        circleRadius = 13;
      } else if (clusterRecord.headline_count >= 2) {
        circleRadius = 10;
      }

      renderedNodes.push(
        <g
          key={"cluster_node_" + clusterRecord.cluster_id}
          className="cursor-pointer transition-transform duration-150"
          onClick={function () {
            setSelectedClusterItem(clusterRecord);
          }}
          onMouseEnter={function (mouseEvent) {
            setHoveredClusterId(clusterRecord.cluster_id);
            setHoveredArticleItem(null);
            setTooltipCoordinates({
              x: mouseEvent.clientX,
              y: mouseEvent.clientY
            });
          }}
          onMouseMove={function (mouseEvent) {
            setTooltipCoordinates({
              x: mouseEvent.clientX,
              y: mouseEvent.clientY
            });
          }}
          onMouseLeave={function () {
            setHoveredClusterId(null);
            setTooltipCoordinates(null);
          }}
        >
          {/* Subtle outer glow ring for multi-source stories */}
          {clusterRecord.multi_source && (
            <circle
              cx={coordinateX}
              cy={coordinateY}
              r={circleRadius + 4}
              fill="none"
              stroke={clusterRecord.color}
              strokeWidth={1.5}
              strokeDasharray="3,3"
              opacity={isSelected || isHovered ? 0.9 : 0.45}
            />
          )}

          {/* Active selection highlight halo */}
          {(isSelected || isHovered) && (
            <circle
              cx={coordinateX}
              cy={coordinateY}
              r={circleRadius + 7}
              fill={clusterRecord.color}
              opacity={0.25}
            />
          )}

          {/* Main cluster centroid node */}
          <circle
            cx={coordinateX}
            cy={coordinateY}
            r={circleRadius}
            fill={clusterRecord.color}
            stroke={isSelected ? "#ffffff" : "rgba(0, 0, 0, 0.4)"}
            strokeWidth={isSelected ? 2.5 : 1}
            opacity={0.9}
          />

          {/* Article count label inside large clusters */}
          {clusterRecord.headline_count > 1 && (
            <text
              x={coordinateX}
              y={coordinateY + 3.5}
              textAnchor="middle"
              fill="#ffffff"
              fontSize={circleRadius > 11 ? "10px" : "8px"}
              fontWeight="bold"
              pointerEvents="none"
              style={{ userSelect: "none" }}
            >
              {clusterRecord.headline_count}
            </text>
          )}
        </g>
      );
    }

    return renderedNodes;
  }

  // Render individual article nodes in SVG using procedural loop
  function renderArticleNodes() {
    const renderedArticleNodes = [];

    for (let articleIndex = 0; articleIndex < filteredArticlesList.length; articleIndex++) {
      const articleRecord = filteredArticlesList[articleIndex];

      const coordinateX = currentProjectionAlgorithm === "tsne" ? articleRecord.tsne_x : articleRecord.pca_x;
      const coordinateY = currentProjectionAlgorithm === "tsne" ? articleRecord.tsne_y : articleRecord.pca_y;

      const isBelongingToSelectedCluster =
        selectedClusterItem && selectedClusterItem.cluster_id === articleRecord.cluster_id;
      const isBelongingToHoveredCluster =
        hoveredClusterId !== null && hoveredClusterId === articleRecord.cluster_id;

      renderedArticleNodes.push(
        <g
          key={articleRecord.article_id}
          className="cursor-pointer"
          onClick={function () {
            // Find parent cluster and select it
            for (let cIdx = 0; cIdx < allClustersList.length; cIdx++) {
              if (allClustersList[cIdx].cluster_id === articleRecord.cluster_id) {
                setSelectedClusterItem(allClustersList[cIdx]);
                break;
              }
            }
          }}
          onMouseEnter={function (mouseEvent) {
            setHoveredClusterId(articleRecord.cluster_id);
            setHoveredArticleItem(articleRecord);
            setTooltipCoordinates({
              x: mouseEvent.clientX,
              y: mouseEvent.clientY
            });
          }}
          onMouseMove={function (mouseEvent) {
            setTooltipCoordinates({
              x: mouseEvent.clientX,
              y: mouseEvent.clientY
            });
          }}
          onMouseLeave={function () {
            setHoveredClusterId(null);
            setHoveredArticleItem(null);
            setTooltipCoordinates(null);
          }}
        >
          {/* Highlight halo when active */}
          {(isBelongingToSelectedCluster || isBelongingToHoveredCluster) && (
            <circle
              cx={coordinateX}
              cy={coordinateY}
              r={9}
              fill={articleRecord.cluster_color}
              opacity={0.3}
            />
          )}

          {/* Article circle point */}
          <circle
            cx={coordinateX}
            cy={coordinateY}
            r={isBelongingToSelectedCluster || isBelongingToHoveredCluster ? 5.5 : 4}
            fill={articleRecord.cluster_color}
            stroke={isBelongingToSelectedCluster ? "#ffffff" : "rgba(0, 0, 0, 0.3)"}
            strokeWidth={isBelongingToSelectedCluster ? 2 : 0.8}
            opacity={0.88}
          />
        </g>
      );
    }

    return renderedArticleNodes;
  }

  // Render article cards inside the selected cluster inspector panel
  function renderArticlesInSelectedCluster() {
    if (!selectedClusterItem) {
      return null;
    }

    const renderedArticleCards = [];
    const articlesList = selectedClusterItem.articles || [];

    for (let articleIndex = 0; articleIndex < articlesList.length; articleIndex++) {
      const articleItem = articlesList[articleIndex];

      renderedArticleCards.push(
        <div
          key={articleItem.article_id || "cluster_article_" + articleIndex}
          className="p-3.5 rounded-lg bg-card border border-border space-y-2 hover:border-primary/50 transition-colors"
        >
          {/* Outlet source name badge */}
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1.5 px-2 py-0.5 rounded text-[11px] font-semibold bg-muted text-foreground">
                <Globe className="w-3 h-3 text-primary shrink-0" />
                {articleItem.source_name}
              </span>
              {articleItem.is_fresh ? (
                <span className="inline-flex items-center gap-1 text-[9px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/20 border border-emerald-500/30 px-1.5 py-0.5 rounded-full shrink-0 shadow-[0_0_8px_rgba(16,185,129,0.2)]">
                  <Sparkles className="w-2.5 h-2.5 text-emerald-400" />
                  NEW
                </span>
              ) : null}
            </div>

            {/* Direct article external link */}
            {articleItem.url ? (
              <a
                href={articleItem.url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 text-[11px] font-medium text-primary hover:text-primary/80 transition-colors"
                title="Open original news article in new tab"
              >
                <span>Read Story</span>
                <ExternalLink className="w-3 h-3" />
              </a>
            ) : (
              <span className="text-[10px] text-muted-foreground/60 italic">No direct URL</span>
            )}
          </div>

          {/* Headline text */}
          <p className="text-xs font-medium text-foreground leading-relaxed">
            {articleItem.headline}
          </p>

          {/* Optional summary snippet */}
          {articleItem.summary && articleItem.summary.length > 20 && (
            <p className="text-[11px] text-muted-foreground line-clamp-3 leading-normal pt-1 border-t border-border/40">
              {articleItem.summary}
            </p>
          )}

          {/* Extracted named entities for this article */}
          {renderArticleEntityChips(articleItem)}
        </div>
      );
    }

    return renderedArticleCards;
  }

  // Render entity chips for a single article card using procedural loops
  function renderArticleEntityChips(articleItem: ClusterVisualizationArticle) {
    if (!articleItem.extracted_entities) {
      return null;
    }

    const entityRecord = articleItem.extracted_entities;
    const citiesList = entityRecord.cities || [];
    const countriesList = entityRecord.countries || [];
    const personsList = entityRecord.persons || [];
    const organizationsList = entityRecord.organizations || [];
    const hardwareList = entityRecord.hardware_and_pacts || [];

    const totalCount =
      citiesList.length +
      countriesList.length +
      personsList.length +
      organizationsList.length +
      hardwareList.length;

    if (totalCount === 0) {
      return null;
    }

    const renderedChips = [];

    for (let cityIndex = 0; cityIndex < citiesList.length; cityIndex++) {
      const cityName = citiesList[cityIndex];
      renderedChips.push(
        <span
          key={"art_city_" + cityName}
          className="text-[9px] px-1.5 py-0.5 rounded bg-rose-500/10 text-rose-400 border border-rose-500/20 font-medium"
        >
          📍 {cityName}
        </span>
      );
    }

    for (let countryIndex = 0; countryIndex < countriesList.length; countryIndex++) {
      const countryName = countriesList[countryIndex];
      renderedChips.push(
        <span
          key={"art_country_" + countryName}
          className="text-[9px] px-1.5 py-0.5 rounded bg-blue-500/10 text-blue-400 border border-blue-500/20 font-medium"
        >
          🌐 {countryName}
        </span>
      );
    }

    for (let personIndex = 0; personIndex < personsList.length; personIndex++) {
      const personName = personsList[personIndex];
      renderedChips.push(
        <span
          key={"art_person_" + personName}
          className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-500/10 text-emerald-400 border border-emerald-500/20 font-medium"
        >
          👤 {personName}
        </span>
      );
    }

    for (let orgIndex = 0; orgIndex < organizationsList.length; orgIndex++) {
      const organizationName = organizationsList[orgIndex];
      renderedChips.push(
        <span
          key={"art_org_" + organizationName}
          className="text-[9px] px-1.5 py-0.5 rounded bg-purple-500/10 text-purple-400 border border-purple-500/20 font-medium"
        >
          🏛️ {organizationName}
        </span>
      );
    }

    for (let hardwareIndex = 0; hardwareIndex < hardwareList.length; hardwareIndex++) {
      const hardwareName = hardwareList[hardwareIndex];
      renderedChips.push(
        <span
          key={"art_hw_" + hardwareName}
          className="text-[9px] px-1.5 py-0.5 rounded bg-amber-500/10 text-amber-400 border border-amber-500/20 font-medium"
        >
          🛡️ {hardwareName}
        </span>
      );
    }

    return (
      <div className="flex flex-wrap gap-1 pt-1.5 border-t border-border/30">
        {renderedChips}
      </div>
    );
  }

  // Render news source badges for the selected cluster using a procedural loop
  function renderSelectedClusterSourceBadges() {
    if (!selectedClusterItem) {
      return null;
    }
    const renderedBadgeElements = [];
    const sourceNamesList = selectedClusterItem.source_names || [];
    for (let sourceIndex = 0; sourceIndex < sourceNamesList.length; sourceIndex++) {
      const sourceNameItem = sourceNamesList[sourceIndex];
      renderedBadgeElements.push(
        <span
          key={sourceNameItem}
          className="px-2 py-0.5 rounded text-[10px] font-semibold bg-primary/10 text-primary border border-primary/20"
        >
          {sourceNameItem}
        </span>
      );
    }
    return renderedBadgeElements;
  }

  // Render named entity badges for the selected cluster
  function renderSelectedClusterEntityBadges() {
    if (!selectedClusterItem || !selectedClusterItem.extracted_entities) {
      return null;
    }

    const entityRecord = selectedClusterItem.extracted_entities;
    const citiesList = entityRecord.cities || [];
    const countriesList = entityRecord.countries || [];
    const personsList = entityRecord.persons || [];
    const organizationsList = entityRecord.organizations || [];
    const hardwareList = entityRecord.hardware_and_pacts || [];

    const totalCount =
      citiesList.length +
      countriesList.length +
      personsList.length +
      organizationsList.length +
      hardwareList.length;

    if (totalCount === 0) {
      return null;
    }

    const renderedPills = [];

    for (let cityIndex = 0; cityIndex < citiesList.length; cityIndex++) {
      const cityName = citiesList[cityIndex];
      renderedPills.push(
        <span
          key={"cl_city_" + cityName}
          className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-rose-500/10 text-rose-400 border border-rose-500/20"
        >
          <span>📍</span>
          <span>{cityName}</span>
        </span>
      );
    }

    for (let countryIndex = 0; countryIndex < countriesList.length; countryIndex++) {
      const countryName = countriesList[countryIndex];
      renderedPills.push(
        <span
          key={"cl_country_" + countryName}
          className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-blue-500/10 text-blue-400 border border-blue-500/20"
        >
          <span>🌐</span>
          <span>{countryName}</span>
        </span>
      );
    }

    for (let personIndex = 0; personIndex < personsList.length; personIndex++) {
      const personName = personsList[personIndex];
      renderedPills.push(
        <span
          key={"cl_person_" + personName}
          className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-emerald-500/10 text-emerald-400 border border-emerald-500/20"
        >
          <span>👤</span>
          <span>{personName}</span>
        </span>
      );
    }

    for (let orgIndex = 0; orgIndex < organizationsList.length; orgIndex++) {
      const organizationName = organizationsList[orgIndex];
      renderedPills.push(
        <span
          key={"cl_org_" + organizationName}
          className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-purple-500/10 text-purple-400 border border-purple-500/20"
        >
          <span>🏛️</span>
          <span>{organizationName}</span>
        </span>
      );
    }

    for (let hardwareIndex = 0; hardwareIndex < hardwareList.length; hardwareIndex++) {
      const hardwareName = hardwareList[hardwareIndex];
      renderedPills.push(
        <span
          key={"cl_hardware_" + hardwareName}
          className="inline-flex items-center gap-1 px-2 py-0.5 rounded text-[10px] font-medium bg-amber-500/10 text-amber-400 border border-amber-500/20"
        >
          <span>🛡️</span>
          <span>{hardwareName}</span>
        </span>
      );
    }

    return (
      <div className="px-4 py-3 bg-muted/20 border-b border-border space-y-1.5">
        <div className="text-[11px] font-medium text-muted-foreground flex items-center justify-between">
          <span>Named Entities (NER):</span>
          <span className="text-[10px] text-muted-foreground/70 font-mono">{totalCount} detected</span>
        </div>
        <div className="flex flex-wrap gap-1.5">
          {renderedPills}
        </div>
      </div>
    );
  }

  // Active cluster for tooltip display
  let tooltipClusterRecord: ClusterVisualizationItem | null = null;
  if (hoveredClusterId !== null) {
    for (let clusterIndex = 0; clusterIndex < allClustersList.length; clusterIndex++) {
      if (allClustersList[clusterIndex].cluster_id === hoveredClusterId) {
        tooltipClusterRecord = allClustersList[clusterIndex];
        break;
      }
    }
  }

  return (
    <div className="space-y-6">
      {/* Top Header & Overview Bar */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <div className="flex items-center gap-2">
            <div className="p-2 rounded-lg bg-primary/10 text-primary">
              <Network className="w-5 h-5" />
            </div>
            <div>
              <h1 className="text-lg font-bold text-foreground tracking-tight">
                Visualise News Clusters
              </h1>
              <p className="text-xs text-muted-foreground">
                2D Semantic space projection of raw news story clusters and articles using Dense Embeddings (all-MiniLM-L6-v2) + {currentProjectionAlgorithm.toUpperCase()}
              </p>
            </div>
          </div>
        </div>

        {/* Quick Stats Pill Badges */}
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-card border border-border">
            <span className="font-semibold text-foreground">{visualizationData.total_clusters}</span>
            <span className="text-muted-foreground">Story Clusters</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-card border border-border">
            <span className="font-semibold text-foreground">{visualizationData.total_articles}</span>
            <span className="text-muted-foreground">Ingested Articles</span>
          </div>
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-amber-500/10 border border-amber-500/20 text-amber-500 font-medium">
            <Sparkles className="w-3.5 h-3.5" />
            <span>{visualizationData.multi_source_clusters_count} Multi-Source Stories</span>
          </div>
        </div>
      </div>

      {/* Control Bar: Filters, View Toggles & Algorithms */}
      <div className="flex flex-wrap items-center justify-between gap-3 p-3 rounded-lg bg-card border border-border">
        {/* Left Side: Search & Source Filters */}
        <div className="flex flex-wrap items-center gap-2 flex-1 min-w-[280px]">
          {/* Keyword Search Input */}
          <div className="relative flex-1 min-w-[200px] max-w-sm">
            <Search className="w-3.5 h-3.5 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
            <input
              type="text"
              value={searchFilterQuery}
              onChange={function (inputEvent) {
                setSearchFilterQuery(inputEvent.target.value);
              }}
              placeholder="Search headline or topic..."
              className="w-full pl-8 pr-8 py-1.5 rounded-md bg-muted/60 border border-border text-xs text-foreground placeholder:text-muted-foreground/70 focus:outline-none focus:ring-1 focus:ring-primary"
            />
            {searchFilterQuery && (
              <button
                onClick={function () {
                  setSearchFilterQuery("");
                }}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
              >
                <X className="w-3.5 h-3.5" />
              </button>
            )}
          </div>

          {/* News Source Dropdown */}
          <select
            value={selectedSourceFilterName}
            onChange={function (selectEvent) {
              setSelectedSourceFilterName(selectEvent.target.value);
            }}
            className="py-1.5 px-2.5 rounded-md bg-muted/60 border border-border text-xs text-foreground focus:outline-none focus:ring-1 focus:ring-primary cursor-pointer"
          >
            {renderSourceFilterOptions()}
          </select>

          {/* Multi-source Only Toggle Button */}
          <button
            onClick={function () {
              setIsMultiSourceOnlyFilterActive(!isMultiSourceOnlyFilterActive);
            }}
            className={
              "flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-medium transition-colors cursor-pointer " +
              (isMultiSourceOnlyFilterActive
                ? "bg-amber-500 text-black font-semibold shadow-xs"
                : "bg-muted/60 text-muted-foreground hover:text-foreground border border-border")
            }
          >
            <Layers className="w-3.5 h-3.5" />
            <span>Multi-Source Stories</span>
            {isMultiSourceOnlyFilterActive && <CheckCircle2 className="w-3 h-3" />}
          </button>
        </div>

        {/* Right Side: View Mode & Projection Algorithm Toggles */}
        <div className="flex items-center gap-2">
          {/* View Mode Toggle: Clusters vs Articles */}
          <div className="flex items-center p-0.5 rounded-lg bg-muted/60 border border-border">
            <button
              onClick={function () {
                setCurrentViewMode("clusters");
              }}
              className={
                "px-2.5 py-1 rounded-md text-xs font-medium transition-colors " +
                (currentViewMode === "clusters"
                  ? "bg-card text-foreground shadow-xs font-semibold"
                  : "text-muted-foreground hover:text-foreground")
              }
            >
              Story Clusters
            </button>
            <button
              onClick={function () {
                setCurrentViewMode("articles");
              }}
              className={
                "px-2.5 py-1 rounded-md text-xs font-medium transition-colors " +
                (currentViewMode === "articles"
                  ? "bg-card text-foreground shadow-xs font-semibold"
                  : "text-muted-foreground hover:text-foreground")
              }
            >
              All Articles
            </button>
          </div>

          {/* Algorithm Toggle: t-SNE vs PCA */}
          <div className="flex items-center p-0.5 rounded-lg bg-muted/60 border border-border">
            <button
              onClick={function () {
                setCurrentProjectionAlgorithm("tsne");
              }}
              className={
                "px-2.5 py-1 rounded-md text-xs font-medium transition-colors " +
                (currentProjectionAlgorithm === "tsne"
                  ? "bg-card text-foreground shadow-xs font-semibold"
                  : "text-muted-foreground hover:text-foreground")
              }
              title="t-Distributed Stochastic Neighbor Embedding for non-linear clustering"
            >
              t-SNE
            </button>
            <button
              onClick={function () {
                setCurrentProjectionAlgorithm("pca");
              }}
              className={
                "px-2.5 py-1 rounded-md text-xs font-medium transition-colors " +
                (currentProjectionAlgorithm === "pca"
                  ? "bg-card text-foreground shadow-xs font-semibold"
                  : "text-muted-foreground hover:text-foreground")
              }
              title="Principal Component Analysis for linear variance projection"
            >
              PCA
            </button>
          </div>
        </div>
      </div>

      {/* Main Canvas & Detail Sidebar Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 items-start">
        {/* Interactive 2D Graph Canvas (Spans 8 or 12 columns) */}
        <div
          className={
            "relative rounded-xl bg-card border border-border overflow-hidden shadow-xs " +
            (selectedClusterItem ? "lg:col-span-8" : "lg:col-span-12")
          }
        >
          {/* Canvas Navigation Toolbar Overlay */}
          <div className="absolute top-3 right-3 z-10 flex items-center gap-1.5 p-1 rounded-lg bg-background/80 backdrop-blur-md border border-border shadow-xs">
            <button
              onClick={handleZoomIn}
              className="p-1.5 rounded-md hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
              title="Zoom in"
            >
              <ZoomIn className="w-4 h-4" />
            </button>
            <button
              onClick={handleZoomOut}
              className="p-1.5 rounded-md hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
              title="Zoom out"
            >
              <ZoomOut className="w-4 h-4" />
            </button>
            <div className="w-[1px] h-4 bg-border my-auto"></div>
            <button
              onClick={handleResetView}
              className="p-1.5 rounded-md hover:bg-muted text-muted-foreground hover:text-foreground transition-colors"
              title="Reset view and centering"
            >
              <RotateCcw className="w-4 h-4" />
            </button>
            <span className="text-[10px] text-muted-foreground font-mono px-1.5">
              {Math.round(zoomScaleFactor * 100)}%
            </span>
          </div>

          {/* Canvas Guide Legend on Top Left */}
          <div className="absolute top-3 left-3 z-10 flex flex-col gap-1 p-2 rounded-lg bg-background/80 backdrop-blur-md border border-border shadow-xs pointer-events-none text-[10px] text-muted-foreground">
            <div className="flex items-center gap-1.5">
              <span className="w-2 h-2 rounded-full bg-blue-500"></span>
              <span>Each color represents a specific story cluster</span>
            </div>
            <div className="flex items-center gap-1.5">
              <span className="w-2.5 h-2.5 rounded-full border border-dashed border-amber-500"></span>
              <span>Dashed ring = Multi-source story (2+ outlets)</span>
            </div>
            <span className="text-[9px] text-muted-foreground/70 pt-0.5">
              Drag to pan • Scroll wheel to zoom • Click node to inspect sources
            </span>
          </div>

          {/* SVG Canvas Area */}
          <div
            ref={svgCanvasContainerReference}
            onWheel={handleCanvasWheelZoom}
            className="w-full h-[640px] select-none cursor-grab active:cursor-grabbing bg-dot-grid"
            style={{
              backgroundImage:
                "radial-gradient(circle, rgba(120, 120, 120, 0.12) 1px, transparent 1px)",
              backgroundSize: "24px 24px"
            }}
          >
            <svg
              className="w-full h-full"
              viewBox="0 0 1000 700"
              preserveAspectRatio="xMidYMid meet"
              onMouseDown={handleCanvasMouseDown}
              onMouseMove={handleCanvasMouseMove}
              onMouseUp={handleCanvasMouseUp}
              onMouseLeave={handleCanvasMouseUp}
            >
              <g
                transform={
                  "translate(" +
                  panOffsetXCoordinate +
                  ", " +
                  panOffsetYCoordinate +
                  ") scale(" +
                  zoomScaleFactor +
                  ")"
                }
              >
                {/* Render nodes based on active view mode */}
                {currentViewMode === "clusters" ? renderClusterNodes() : renderArticleNodes()}
              </g>
            </svg>
          </div>
        </div>

        {/* Selected Cluster Inspector Drawer / Sidebar */}
        {selectedClusterItem && (
          <div className="lg:col-span-4 rounded-xl bg-card border border-border overflow-hidden shadow-xs flex flex-col max-h-[640px]">
            {/* Inspector Header */}
            <div className="p-4 bg-muted/40 border-b border-border flex items-start justify-between gap-3">
              <div className="space-y-1">
                <div className="flex items-center gap-2">
                  <span
                    className="w-3 h-3 rounded-full shrink-0 shadow-xs"
                    style={{ backgroundColor: selectedClusterItem.color }}
                  ></span>
                  <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground">
                    Story Cluster #{selectedClusterItem.cluster_id}
                  </span>
                  {selectedClusterItem.multi_source && (
                    <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-amber-500/15 text-amber-400 border border-amber-500/30">
                      Cross-Source
                    </span>
                  )}
                  {selectedClusterItem.is_fresh && (
                    <span className="inline-flex items-center gap-1 text-[9px] font-bold uppercase tracking-wider text-emerald-400 bg-emerald-500/20 border border-emerald-500/30 px-1.5 py-0.5 rounded-full shadow-[0_0_8px_rgba(16,185,129,0.2)]">
                      <Sparkles className="w-2.5 h-2.5 text-emerald-400" />
                      NEW
                    </span>
                  )}
                </div>
                <h3 className="text-xs font-semibold text-foreground leading-relaxed">
                  {selectedClusterItem.representative_headline}
                </h3>
              </div>

              <button
                onClick={function () {
                  setSelectedClusterItem(null);
                }}
                className="p-1 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted transition-colors shrink-0"
                title="Close inspector"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {/* Ingested News Outlets Badges */}
            <div className="px-4 py-3 bg-card border-b border-border space-y-1.5">
              <div className="text-[11px] font-medium text-muted-foreground">
                Reporting Media Outlets ({selectedClusterItem.source_names.length}):
              </div>
              <div className="flex flex-wrap gap-1.5">
                {renderSelectedClusterSourceBadges()}
              </div>
            </div>

            {/* Named Entities (NER) Badges */}
            {renderSelectedClusterEntityBadges()}

            {/* Articles List with Direct Links */}
            <div className="flex-1 overflow-y-auto p-4 space-y-3">
              <div className="text-[11px] font-semibold text-foreground flex items-center justify-between">
                <span>Ingested Source Articles</span>
                <span className="text-muted-foreground font-mono">
                  {selectedClusterItem.articles.length} total
                </span>
              </div>

              <div className="space-y-2.5">
                {renderArticlesInSelectedCluster()}
              </div>
            </div>
          </div>
        )}
      </div>

      {/* Hover Floating Tooltip */}
      {tooltipCoordinates && tooltipClusterRecord && (
        <div
          className="fixed z-50 pointer-events-none p-3 rounded-lg bg-popover/95 backdrop-blur-md border border-border shadow-lg max-w-sm space-y-1.5 animate-in fade-in-50 duration-100"
          style={{
            left: tooltipCoordinates.x + 15,
            top: tooltipCoordinates.y + 15
          }}
        >
          <div className="flex items-center justify-between gap-2">
            <div className="flex items-center gap-1.5">
              <span
                className="w-2.5 h-2.5 rounded-full shrink-0"
                style={{ backgroundColor: tooltipClusterRecord.color }}
              ></span>
              <span className="text-[10px] font-bold uppercase tracking-wider text-muted-foreground">
                Cluster #{tooltipClusterRecord.cluster_id}
              </span>
            </div>

            {tooltipClusterRecord.multi_source && (
              <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-amber-500/20 text-amber-400">
                Multi-Source
              </span>
            )}
          </div>

          <p className="text-xs font-medium text-foreground leading-snug">
            {hoveredArticleItem ? hoveredArticleItem.headline : tooltipClusterRecord.representative_headline}
          </p>

          <div className="flex items-center gap-2 pt-1 border-t border-border/40 text-[10px] text-muted-foreground">
            {hoveredArticleItem ? (
              <span className="font-semibold text-primary">{hoveredArticleItem.source_name}</span>
            ) : (
              <span>
                {tooltipClusterRecord.headline_count} article
                {tooltipClusterRecord.headline_count !== 1 ? "s" : ""} across{" "}
                {tooltipClusterRecord.source_names.length} source
                {tooltipClusterRecord.source_names.length !== 1 ? "s" : ""}
              </span>
            )}
          </div>

          {/* Quick Entity Tags Preview in Tooltip */}
          {tooltipClusterRecord.extracted_entities && (
            ((tooltipClusterRecord.extracted_entities.cities?.length || 0) > 0) ||
            ((tooltipClusterRecord.extracted_entities.persons?.length || 0) > 0) ||
            ((tooltipClusterRecord.extracted_entities.countries?.length || 0) > 0)
          ) && (
            <div className="flex flex-wrap items-center gap-1.5 pt-1 border-t border-border/40 text-[9px]">
              {tooltipClusterRecord.extracted_entities.cities && tooltipClusterRecord.extracted_entities.cities.length > 0 && (
                <span className="text-rose-400 font-medium">📍 {tooltipClusterRecord.extracted_entities.cities[0]}</span>
              )}
              {tooltipClusterRecord.extracted_entities.countries && tooltipClusterRecord.extracted_entities.countries.length > 0 && (
                <span className="text-blue-400 font-medium">🌐 {tooltipClusterRecord.extracted_entities.countries[0]}</span>
              )}
              {tooltipClusterRecord.extracted_entities.persons && tooltipClusterRecord.extracted_entities.persons.length > 0 && (
                <span className="text-emerald-400 font-medium">👤 {tooltipClusterRecord.extracted_entities.persons[0]}</span>
              )}
            </div>
          )}
        </div>
      )}
    </div>
  );
}
