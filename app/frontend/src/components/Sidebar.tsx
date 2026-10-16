import type { NavigationTabType } from "../types";
import {
  LayoutDashboard,
  PlayCircle,
  Flame,
  Newspaper,
  MessageSquare,
  Tags,
  Globe,
  History,
  Settings,
  Terminal,
  TrendingUp,
  AtSign,
  LogIn
} from "lucide-react";

interface SidebarProps {
  currentActiveTab: NavigationTabType;
  onSelectTab: (selectedTab: NavigationTabType) => void;
  isLogPanelOpen: boolean;
  onToggleLogPanel: () => void;
  activeSourcesCount: number;
}

export function Sidebar(props: SidebarProps) {
  // Navigation groups inspired by premium Linear/Vercel design
  const navigationGroups = [
    {
      heading: "Overview",
      items: [
        { id: "dashboard" as NavigationTabType, label: "Dashboard", icon: LayoutDashboard },
        { id: "pipeline" as NavigationTabType, label: "Run Pipeline", icon: PlayCircle },
        { id: "signin" as NavigationTabType, label: "Sign-In", icon: LogIn },
      ]
    },
    {
      heading: "Intelligence",
      items: [
        { id: "trends" as NavigationTabType, label: "Trending Topics", icon: Flame },
        { id: "headlines" as NavigationTabType, label: "News Headlines", icon: Newspaper },
        { id: "tweets" as NavigationTabType, label: "Extracted Tweets", icon: MessageSquare },
        { id: "keywords" as NavigationTabType, label: "Keywords", icon: Tags },
        { id: "twitter_handles" as NavigationTabType, label: "Twitter Scraper", icon: AtSign },
      ]
    },
    {
      heading: "System",
      items: [
        { 
          id: "sources" as NavigationTabType, 
          label: "Sources", 
          icon: Globe,
          badge: props.activeSourcesCount > 0 ? String(props.activeSourcesCount) : undefined
        },
        { id: "history" as NavigationTabType, label: "History", icon: History },
        { id: "settings" as NavigationTabType, label: "Settings", icon: Settings },
      ]
    }
  ];

  // Render navigation elements using a traditional for loop (avoiding functional .map())
  const renderedNavGroups = [];
  for (let groupIndex = 0; groupIndex < navigationGroups.length; groupIndex++) {
    const currentGroup = navigationGroups[groupIndex];
    const groupItems = currentGroup.items;

    const renderedItemsInGroup = [];
    for (let itemIndex = 0; itemIndex < groupItems.length; itemIndex++) {
      const navItem = groupItems[itemIndex];
      const isSelected = props.currentActiveTab === navItem.id;
      const IconComponent = navItem.icon;

      renderedItemsInGroup.push(
        <button
          key={navItem.id}
          onClick={function () {
            props.onSelectTab(navItem.id);
          }}
          className={
            "w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg text-[13px] font-medium transition-all duration-200 select-none group text-left " +
            (isSelected
              ? "bg-white/10 text-white font-medium shadow-sm"
              : "text-zinc-400 hover:text-zinc-100 hover:bg-white/5")
          }
        >
          <div className="flex items-center gap-2.5">
            <IconComponent
              className={
                "w-4 h-4 transition-colors duration-200 " +
                (isSelected ? "text-blue-400" : "text-zinc-400 group-hover:text-zinc-200")
              }
              strokeWidth={1.75}
            />
            <span className="tracking-tight">{navItem.label}</span>
          </div>

          {navItem.badge && (
            <span
              className={
                "text-[10px] font-mono px-2 py-0.5 rounded-full font-semibold " +
                (navItem.id === "trends"
                  ? "bg-amber-500/15 text-amber-400"
                  : navItem.id === "headlines"
                  ? "bg-blue-500/15 text-blue-400"
                  : navItem.id === "tweets"
                  ? "bg-purple-500/15 text-purple-400"
                  : navItem.id === "keywords"
                  ? "bg-amber-500/15 text-amber-300"
                  : navItem.id === "history"
                  ? "bg-rose-500/15 text-rose-400"
                  : "bg-blue-500/15 text-blue-400")
              }
            >
              {navItem.badge}
            </span>
          )}
        </button>
      );
    }

    renderedNavGroups.push(
      <div key={currentGroup.heading} className="flex flex-col gap-0.5">
        <span className="px-2.5 mb-1 text-[10px] font-semibold tracking-wider text-muted-foreground uppercase">
          {currentGroup.heading}
        </span>
        <div className="space-y-0.5">{renderedItemsInGroup}</div>
      </div>
    );
  }

  return (
    <aside className="w-60 h-screen shrink-0 overflow-hidden bg-card/80 backdrop-blur-md border-r border-border flex flex-col justify-between select-none">
      {/* Top Header / Clean Brand Indicator */}
      <div>
        <div className="h-14 px-4 border-b border-border/80 flex items-center gap-2.5">
          <div className="w-7 h-7 rounded-lg bg-gradient-to-tr from-amber-600 via-yellow-500 to-amber-400 flex items-center justify-center text-zinc-950 shadow-md shadow-amber-500/25 ring-1 ring-amber-400/40 shrink-0">
            <TrendingUp className="w-4 h-4 text-zinc-950" strokeWidth={2.5} />
          </div>
          <span className="text-sm font-semibold text-foreground tracking-tight">
            Trendline
          </span>
        </div>

        {/* Grouped Nav Items */}
        <nav className="p-3 space-y-4 overflow-y-auto max-h-[calc(100vh-125px)]">
          {renderedNavGroups}
        </nav>
      </div>

      {/* Bottom Live Logs Toggle */}
      <div className="p-3 border-t border-border/80">
        <button
          onClick={props.onToggleLogPanel}
          className={
            "w-full flex items-center justify-between px-2.5 py-1.5 rounded-lg text-[13px] font-medium transition-all duration-200 cursor-pointer " +
            (props.isLogPanelOpen
              ? "bg-blue-500/15 text-blue-600 dark:text-blue-400 font-medium"
              : "text-muted-foreground hover:text-foreground hover:bg-muted/50")
          }
        >
          <div className="flex items-center gap-2.5">
            <Terminal className="w-4 h-4 text-blue-600 dark:text-blue-400" strokeWidth={1.75} />
            <span className="tracking-tight">Live Telemetry</span>
          </div>
          <span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>
        </button>
      </div>
    </aside>
  );
}
