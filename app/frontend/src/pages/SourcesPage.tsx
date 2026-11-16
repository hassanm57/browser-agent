import { useState } from "react";
import type { SourceItem, CategoryProfileItem } from "../types";
import { Globe, Plus, Trash2, X, Rss, AtSign } from "lucide-react";

interface SourcesPageProps {
  sourcesList: SourceItem[];
  availableCategories?: CategoryProfileItem[];
  activeCategory?: string;
  onSelectCategory?: (categorySlug: string) => void;
  onToggleSource: (sourceIndex: number, enabled: boolean) => void;
  onDeleteSource: (sourceIndex: number) => void;
  onAddSource: (newSource: SourceItem) => void;
}

export function SourcesPage(props: SourcesPageProps) {
  const [isAddFormOpen, setIsAddFormOpen] = useState(false);
  const [newName, setNewName] = useState("");
  const [newUrl, setNewUrl] = useState("");
  const [newType, setNewType] = useState("web");
  const [formErrorMessage, setFormErrorMessage] = useState("");

  // Handle URL change with auto-detection of RSS feeds and X accounts
  function handleUrlChange(event: React.ChangeEvent<HTMLInputElement>) {
    const enteredUrl = event.target.value;
    setNewUrl(enteredUrl);

    const lower = enteredUrl.toLowerCase();
    if (lower.includes("/rss") || lower.includes("/feed") || lower.endsWith(".xml")) {
      setNewType("rss");
    } else if (lower.includes("x.com/") || lower.includes("twitter.com/")) {
      setNewType("x_account");
    }
  }

  function handleFormSubmit(event: React.FormEvent) {
    event.preventDefault();
    if (newName.trim().length === 0) {
      setFormErrorMessage("Please enter a valid source name.");
      return;
    }
    if (!newUrl.startsWith("http://") && !newUrl.startsWith("https://")) {
      setFormErrorMessage("URL must begin with http:// or https://");
      return;
    }

    props.onAddSource({
      name: newName.trim(),
      category: "national_regional",
      type: newType,
      url: newUrl.trim(),
      enabled: true
    });

    setNewName("");
    setNewUrl("");
    setNewType("web");
    setFormErrorMessage("");
    setIsAddFormOpen(false);
  }

  // Count active sources
  let activeCount = 0;
  for (let sourceIndex = 0; sourceIndex < props.sourcesList.length; sourceIndex++) {
    if (props.sourcesList[sourceIndex].enabled) {
      activeCount = activeCount + 1;
    }
  }

  // Render sources list rows using traditional for loop
  const renderedSourceRows = [];
  for (let sourceIndex = 0; sourceIndex < props.sourcesList.length; sourceIndex++) {
    const sourceItem = props.sourcesList[sourceIndex];
    const isRss = sourceItem.type === "rss";
    const isXAccount = sourceItem.type === "x_account" || sourceItem.type === "twitter";

    let iconElement = <Globe className="w-4 h-4" strokeWidth={1.75} />;
    let iconBgClass = "bg-blue-500/10 text-blue-600 dark:text-blue-400";
    let badgeClass = "bg-blue-500/10 text-blue-600 dark:text-blue-300 border border-blue-500/20";

    if (isRss) {
      iconElement = <Rss className="w-4 h-4" strokeWidth={1.75} />;
      iconBgClass = "bg-amber-500/10 text-amber-600 dark:text-amber-400";
      badgeClass = "bg-amber-500/10 text-amber-600 dark:text-amber-300 border border-amber-500/20";
    } else if (isXAccount) {
      iconElement = <AtSign className="w-4 h-4" strokeWidth={1.75} />;
      iconBgClass = "bg-sky-500/10 text-sky-600 dark:text-sky-400";
      badgeClass = "bg-sky-500/10 text-sky-600 dark:text-sky-300 border border-sky-500/20";
    }

    renderedSourceRows.push(
      <div
        key={sourceItem.name + "_" + sourceIndex}
        className="p-3.5 rounded-lg bg-card border border-border flex items-center justify-between gap-4 transition-all hover:border-border/80"
      >
        <div className="flex items-center gap-3 overflow-hidden">
          <div
            className={
              "w-8 h-8 rounded-lg flex items-center justify-center shrink-0 transition-colors " +
              iconBgClass
            }
          >
            {iconElement}
          </div>

          <div className="overflow-hidden">
            <div className="flex items-center gap-2">
              <span className="text-xs font-semibold text-foreground">{sourceItem.name}</span>
              <span
                className={
                  "text-[9px] px-1.5 py-0.2 rounded uppercase font-mono font-medium " +
                  badgeClass
                }
              >
                {sourceItem.type}
              </span>
            </div>
            <a
              href={sourceItem.url}
              target="_blank"
              rel="noreferrer"
              className="text-[11px] text-muted-foreground hover:text-blue-600 dark:hover:text-blue-400 truncate block mt-0.5"
            >
              {sourceItem.url}
            </a>
          </div>
        </div>

        {/* Toggle Switch and Delete Button */}
        <div className="flex items-center gap-3 shrink-0">
          <label className="relative inline-flex items-center cursor-pointer">
            <input
              type="checkbox"
              checked={sourceItem.enabled}
              onChange={function (e) {
                props.onToggleSource(sourceIndex, e.target.checked);
              }}
              className="sr-only peer"
            />
            <div className="w-9 h-5 bg-muted-foreground/30 dark:bg-zinc-700 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-zinc-300 after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-emerald-600"></div>
          </label>

          <button
            onClick={function () {
              props.onDeleteSource(sourceIndex);
            }}
            className="text-muted-foreground hover:text-red-500 p-1.5 rounded hover:bg-muted transition-colors cursor-pointer"
            title="Delete source"
          >
            <Trash2 className="w-3.5 h-3.5" />
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-5xl">
      {/* Top Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-border/80">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            Intelligence Sources Manager
          </h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            {props.sourcesList.length} configured · {activeCount} active. Changes persist directly into category sources.
          </p>
        </div>

        <button
          onClick={function () {
            setIsAddFormOpen(!isAddFormOpen);
            setFormErrorMessage("");
          }}
          className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-colors shadow-xs self-start md:self-auto cursor-pointer"
        >
          <Plus className="w-3.5 h-3.5" />
          <span>Add New Source</span>
        </button>
      </div>

      {/* Category Tab Selector */}
      {props.availableCategories && props.availableCategories.length > 0 && (
        <div className="flex items-center gap-2 p-1.5 rounded-xl bg-muted/60 dark:bg-zinc-900/60 border border-border/50 w-fit flex-wrap">
          <span className="text-[11px] font-bold uppercase tracking-wider text-muted-foreground px-2">
            Category Sources:
          </span>
          {props.availableCategories.map(function (cat) {
            const isSelected = (props.activeCategory || "defence") === cat.slug;
            return (
              <button
                key={cat.slug}
                type="button"
                onClick={function () {
                  if (props.onSelectCategory) {
                    props.onSelectCategory(cat.slug);
                  }
                }}
                className={
                  "inline-flex items-center gap-2 px-3 py-1 rounded-lg text-xs font-bold transition-all cursor-pointer " +
                  (isSelected
                    ? cat.slug === "sports"
                      ? "bg-emerald-600 text-white shadow-xs border-2 border-emerald-400 dark:border-emerald-300"
                      : cat.slug === "health"
                      ? "bg-rose-600 text-white shadow-xs border-2 border-rose-400 dark:border-rose-300"
                      : cat.slug === "research"
                      ? "bg-purple-600 text-white shadow-xs border-2 border-purple-400 dark:border-purple-300"
                      : cat.slug === "finance"
                      ? "bg-amber-600 text-white shadow-xs border-2 border-amber-400 dark:border-amber-300"
                      : cat.slug === "technology"
                      ? "bg-cyan-600 text-white shadow-xs border-2 border-cyan-400 dark:border-cyan-300"
                      : cat.slug === "entertainment"
                      ? "bg-fuchsia-600 text-white shadow-xs border-2 border-fuchsia-400 dark:border-fuchsia-300"
                      : "bg-blue-600 text-white shadow-xs border-2 border-blue-400 dark:border-blue-300"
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
              </button>
            );
          })}
        </div>
      )}

      {/* Add New Source Accordion Form */}
      {isAddFormOpen && (
        <form
          onSubmit={handleFormSubmit}
          className="p-4 rounded-lg bg-card border border-border space-y-4 shadow-lg animate-in fade-in-50 duration-150"
        >
          <div className="flex items-center justify-between border-b border-border/60 pb-2">
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
              Add Intelligence Source
            </h3>
            <button
              type="button"
              onClick={function () {
                setIsAddFormOpen(false);
              }}
              className="text-muted-foreground hover:text-foreground cursor-pointer"
            >
              <X className="w-4 h-4" />
            </button>
          </div>

          {formErrorMessage && (
            <div className="text-xs text-red-500 bg-red-500/10 p-2 rounded border border-red-500/30">
              {formErrorMessage}
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1">
                Source Name
              </label>
              <input
                type="text"
                placeholder="e.g. Al Jazeera English"
                value={newName}
                onChange={function (e) {
                  setNewName(e.target.value);
                }}
                className="w-full px-3 py-1.5 rounded bg-background border border-border text-xs text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500"
              />
            </div>

            <div className="sm:col-span-2">
              <label className="block text-[11px] font-medium text-muted-foreground mb-1">
                Target URL
              </label>
              <input
                type="text"
                placeholder="https://..."
                value={newUrl}
                onChange={handleUrlChange}
                className="w-full px-3 py-1.5 rounded bg-background border border-border text-xs text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 font-mono"
              />
            </div>
          </div>

          <div className="flex items-center justify-between pt-2">
            <div className="flex items-center gap-2">
              <label className="text-[11px] font-medium text-muted-foreground">Type:</label>
              <select
                value={newType}
                onChange={function (e) {
                  setNewType(e.target.value);
                }}
                className="px-2 py-1 rounded bg-background border border-border text-xs text-foreground outline-none cursor-pointer"
              >
                <option value="web">Web Scraper</option>
                <option value="rss">RSS Feed</option>
                <option value="x_account">X / Twitter Account</option>
              </select>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={function () {
                  setIsAddFormOpen(false);
                }}
                className="px-3 py-1.5 rounded bg-muted hover:bg-muted/80 text-xs text-foreground font-medium border border-border/60 transition-colors cursor-pointer"
              >
                Cancel
              </button>
              <button
                type="submit"
                className="px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-500 text-xs text-white font-semibold transition-colors shadow-xs cursor-pointer"
              >
                Save Source
              </button>
            </div>
          </div>
        </form>
      )}

      {/* Sources List */}
      <div className="space-y-2.5">
        {renderedSourceRows.length > 0 ? (
          renderedSourceRows
        ) : (
          <div className="p-8 text-center text-xs text-muted-foreground">
            No sources configured in sources.json.
          </div>
        )}
      </div>
    </div>
  );
}
