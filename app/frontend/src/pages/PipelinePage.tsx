import { useState, useEffect } from "react";
import type { CountryItem, PipelineRunRecord, PipelineScheduleStatus } from "../types";
import {
  Play,
  Square,
  Globe,
  Loader2,
  AlertCircle,
  CheckCircle2,
  Clock,
  Flame,
  Radio,
  Cpu,
  MessageSquare,
  Timer,
  ChevronDown,
  Moon,
  PlusCircle,
  X
} from "lucide-react";

export function formatPipelineDate(dateString?: string | null): string {
  if (!dateString) return "No runs recorded yet";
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

export function formatPipelineDuration(startedAt?: string | null, finishedAt?: string | null): string {
  if (!startedAt || !finishedAt) return "";
  const startTimestamp = new Date(startedAt).getTime();
  const finishTimestamp = new Date(finishedAt).getTime();
  if (isNaN(startTimestamp) || isNaN(finishTimestamp) || finishTimestamp < startTimestamp) {
    return "";
  }

  const totalElapsedSeconds = Math.max(0, Math.round((finishTimestamp - startTimestamp) / 1000));
  // A pipeline run never exceeds 4 hours under normal execution. Multi-hour gaps represent interrupted / overnight server restarts
  if (totalElapsedSeconds > 4 * 3600) {
    return "";
  }

  const elapsedHours = Math.floor(totalElapsedSeconds / 3600);
  const elapsedMinutes = Math.floor((totalElapsedSeconds % 3600) / 60);
  const remainingSeconds = totalElapsedSeconds % 60;

  if (elapsedHours > 0) {
    return `${elapsedHours}h ${elapsedMinutes}m ${remainingSeconds}s`;
  }
  if (elapsedMinutes === 0) {
    return `${remainingSeconds}s`;
  }
  return `${elapsedMinutes}m ${remainingSeconds}s`;
}

export function formatStopwatchDisplay(totalSecondsCount: number): string {
  if (totalSecondsCount <= 0) {
    return "0s";
  }

  const hoursCount = Math.floor(totalSecondsCount / 3600);
  const remainingSecondsAfterHours = totalSecondsCount % 3600;
  const minutesCount = Math.floor(remainingSecondsAfterHours / 60);
  const secondsCount = remainingSecondsAfterHours % 60;

  if (hoursCount > 0) {
    return hoursCount + "h " + minutesCount + "m " + secondsCount + "s";
  }

  if (minutesCount > 0) {
    return minutesCount + "m " + secondsCount + "s";
  }

  return secondsCount + "s";
}

interface PipelinePageProps {
  availableCountries?: CountryItem[];
  selectedCountries?: string[];
  onToggleCountry?: (countryName: string) => void;
  onSelectAllCountries?: () => void;
  onDeselectAllCountries?: () => void;
  pipelineStatus: "idle" | "running" | "completed" | "cancelled" | "error";
  currentPipelineStepMessage: string;
  pipelineProgressPercentage: number;
  onStartPipeline: () => void;
  onStartNewPipeline?: () => void;
  onCancelPipeline: () => void;
  recentRunsList?: PipelineRunRecord[];
  onInspectRun?: (runId: number) => void;
  activePipelineCountry?: string | null;
  currentPipelinePhase?: string;
  pipelineScheduleStatus?: PipelineScheduleStatus;
  onStartSchedule?: (
    intervalMinutes: number,
    countries?: string[],
    quietHoursEnabled?: boolean,
    quietHoursStart?: string,
    quietHoursEnd?: string
  ) => void;
  onStopSchedule?: () => void;
}

export function PipelinePage(props: PipelinePageProps) {

  const isPipelineActive = props.pipelineStatus === "running";
  const recentRuns = props.recentRunsList || [];
  const latestRun = recentRuns.length > 0 ? recentRuns[0] : null;

  const scheduleStatus = props.pipelineScheduleStatus;
  const isScheduleActive = scheduleStatus ? scheduleStatus.is_active : false;

  const [isTimerPopoverOpen, setIsTimerPopoverOpen] = useState<boolean>(false);
  const [selectedIntervalMinutes, setSelectedIntervalMinutes] = useState<number>(30);
  const [customIntervalInput, setCustomIntervalInput] = useState<string>("");
  const [quietHoursEnabled, setQuietHoursEnabled] = useState<boolean>(false);
  const [quietHoursStart, setQuietHoursStart] = useState<string>("01:00");
  const [quietHoursEnd, setQuietHoursEnd] = useState<string>("06:00");

  // Keep internal form state synchronized with active schedule status
  useEffect(function () {
    if (scheduleStatus) {
      if (scheduleStatus.interval_minutes) {
        setSelectedIntervalMinutes(scheduleStatus.interval_minutes);
      }
      if (scheduleStatus.quiet_hours_enabled !== undefined) {
        setQuietHoursEnabled(scheduleStatus.quiet_hours_enabled);
      }
      if (scheduleStatus.quiet_hours_start) {
        setQuietHoursStart(scheduleStatus.quiet_hours_start);
      }
      if (scheduleStatus.quiet_hours_end) {
        setQuietHoursEnd(scheduleStatus.quiet_hours_end);
      }
    }
  }, [scheduleStatus]);

  // Close timer popover when user presses Escape key
  useEffect(function () {
    function handleEscapeKeyDown(event: KeyboardEvent) {
      if (event.key === "Escape") {
        setIsTimerPopoverOpen(false);
      }
    }
    window.addEventListener("keydown", handleEscapeKeyDown);
    return function () {
      window.removeEventListener("keydown", handleEscapeKeyDown);
    };
  }, []);

  // Close timer popover when user clicks outside
  useEffect(function () {
    if (!isTimerPopoverOpen) return;
    function handleOutsideClick(event: MouseEvent) {
      const targetElement = event.target as HTMLElement;
      if (!targetElement.closest(".pipeline-timer-popover-container")) {
        setIsTimerPopoverOpen(false);
      }
    }
    document.addEventListener("mousedown", handleOutsideClick);
    return function () {
      document.removeEventListener("mousedown", handleOutsideClick);
    };
  }, [isTimerPopoverOpen]);

  function handleTriggerStartSchedule() {
    if (props.onStartSchedule) {
      props.onStartSchedule(
        selectedIntervalMinutes,
        props.selectedCountries,
        quietHoursEnabled,
        quietHoursStart,
        quietHoursEnd
      );
    }
    setIsTimerPopoverOpen(false);
  }

  // 5 Strategic Phases definition for visual stepper (Trends24 completely removed)
  const PIPELINE_PHASES = [
    { id: "news_sources", name: "News Intel", desc: "17 Ground Truth Feeds", icon: Globe },
    { id: "x_accounts", name: "Correspondent X", desc: "Pentagon & OSINT Feeds", icon: Flame },
    { id: "llm_synthesis", name: "Query Synthesis", desc: "Query Engine", icon: Cpu },
    { id: "x_mining", name: "X.com Mining", desc: "Explore & Live Tweets", icon: MessageSquare },
    { id: "done", name: "15 Keywords", desc: "Intelligence Export", icon: CheckCircle2 }
  ];

  // Map phase string to index for stepper progression
  function getPhaseStepIndex(phaseName?: string): number {
    if (!phaseName || phaseName === "init") return 0;
    if (phaseName === "news_sources") return 1;
    if (phaseName === "x_accounts" || phaseName === "x_scraping") return 2;
    if (phaseName === "llm_synthesis") return 3;
    if (phaseName === "x_mining" || phaseName === "boolean_mining") return 4;
    if (phaseName === "done") return 5;
    return 0;
  }

  const activePhaseIndex = getPhaseStepIndex(props.currentPipelinePhase);

  return (
    <div className="space-y-6 max-w-6xl">
      {/* Sleek Minimal Header & Execution Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-3 border-b border-border/40">
        <div>
          <div className="flex items-center gap-2.5">
            <h2 className="text-xl font-bold tracking-tight text-foreground">
              Pipeline Controller
            </h2>
            <span
              className={
                "inline-flex items-center gap-1.5 text-[10px] font-mono px-2 py-0.5 rounded-full font-medium " +
                (isPipelineActive
                  ? "bg-primary/15 text-primary animate-pulse border border-primary/20"
                  : latestRun && latestRun.status === "completed"
                  ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border border-emerald-500/20"
                  : "bg-muted text-muted-foreground border border-border/40")
              }
            >
              <span className="w-1.5 h-1.5 rounded-full bg-current"></span>
              {isPipelineActive ? "RUNNING" : latestRun ? latestRun.status.toUpperCase() : "IDLE"}
            </span>
          </div>
          {latestRun && (
            <div className="text-[11px] text-muted-foreground mt-0.5 font-mono space-y-0.5">
              <p>Last run: {formatPipelineDate(latestRun.finished_at || latestRun.started_at)}</p>
              {formatPipelineDuration(latestRun.started_at, latestRun.finished_at) && (
                <p className="text-foreground/80 font-medium flex items-center gap-1.5">
                  <Clock className="w-3 h-3 text-muted-foreground shrink-0" />
                  <span>Ran for: {formatPipelineDuration(latestRun.started_at, latestRun.finished_at)}</span>
                </p>
              )}
            </div>
          )}
        </div>

        {/* Action Controls */}
        <div className="flex items-center gap-2">
          {latestRun && props.onInspectRun && !isPipelineActive && (
            <button
              onClick={() => props.onInspectRun!(latestRun.id)}
              className="px-3 py-2 text-xs rounded-xl bg-card hover:bg-muted text-foreground transition-colors font-medium border border-border/60 cursor-pointer shadow-xs"
            >
              Inspect Keywords →
            </button>
          )}

          {/* Auto-Runner Scheduler Button / Popover */}
          {isScheduleActive ? (
            <button
              onClick={props.onStopSchedule}
              className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-semibold bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30 hover:bg-rose-500/25 transition-all cursor-pointer shadow-xs"
              title="Stop recurring autonomous pipeline execution"
            >
              <Square className="w-3.5 h-3.5 fill-current" />
              <span>Stop Auto-Runner</span>
            </button>
          ) : (
            <div className="relative inline-flex pipeline-timer-popover-container">
              <button
                onClick={function () {
                  setIsTimerPopoverOpen(!isTimerPopoverOpen);
                }}
                className="flex items-center gap-1.5 px-3 py-2 rounded-xl text-xs font-medium bg-card hover:bg-muted text-foreground transition-colors border border-border/60 cursor-pointer shadow-xs"
                title="Configure 24/7 autonomous background monitoring"
              >
                <Timer className="w-3.5 h-3.5 text-blue-500" />
                <span>Auto-Runner: Off</span>
                <ChevronDown className="w-3 h-3 opacity-60 ml-0.5" />
              </button>

              {/* Timer Popover Menu */}
              {isTimerPopoverOpen && (
                <div className="absolute right-0 top-full mt-2 w-80 p-4 bg-card border border-border rounded-xl shadow-2xl z-50 text-xs space-y-3.5 animate-in fade-in-50 duration-150">
                  <div className="flex items-center justify-between border-b border-border/50 pb-2.5">
                    <div className="flex items-center gap-2 font-semibold text-foreground">
                      <Timer className="w-4 h-4 text-blue-500" />
                      <span>24/7 Autonomous Monitoring</span>
                    </div>
                    <button
                      onClick={function () {
                        setIsTimerPopoverOpen(false);
                      }}
                      className="text-muted-foreground hover:text-foreground cursor-pointer p-0.5"
                    >
                      <X className="w-4 h-4" />
                    </button>
                  </div>

                  <p className="text-[11px] text-muted-foreground leading-relaxed">
                    Runs the intelligence pipeline in the background on a recurring schedule. Fast incremental LLM caching processes fresh breaking news without re-processing older stories.
                  </p>

                  {/* Interval Presets */}
                  <div className="space-y-1.5">
                    <label className="text-[11px] font-medium text-foreground">
                      Run Frequency:
                    </label>
                    <div className="grid grid-cols-4 gap-1.5">
                      {[15, 30, 60, 120].map(function (presetMinutes) {
                        const isPresetSelected =
                          selectedIntervalMinutes === presetMinutes &&
                          customIntervalInput === "";
                        const presetLabel =
                          presetMinutes >= 60
                            ? presetMinutes / 60 + "h"
                            : presetMinutes + "m";
                        return (
                          <button
                            key={presetMinutes}
                            type="button"
                            onClick={function () {
                              setSelectedIntervalMinutes(presetMinutes);
                              setCustomIntervalInput("");
                            }}
                            className={
                              "px-2 py-1.5 rounded-lg text-xs font-medium text-center border transition-all cursor-pointer " +
                              (isPresetSelected
                                ? "bg-primary text-primary-foreground border-primary shadow-xs"
                                : "bg-muted/40 border-border/70 text-muted-foreground hover:text-foreground hover:bg-muted")
                            }
                          >
                            {presetLabel}
                          </button>
                        );
                      })}
                    </div>
                  </div>

                  {/* Custom Interval Input */}
                  <div className="space-y-1.5">
                    <label className="text-[11px] font-medium text-muted-foreground">
                      Custom interval (minutes):
                    </label>
                    <input
                      type="number"
                      min={1}
                      max={1440}
                      placeholder="e.g. 45"
                      value={customIntervalInput}
                      onChange={function (inputEvent) {
                        const valueString = inputEvent.target.value;
                        setCustomIntervalInput(valueString);
                        const numericValue = parseInt(valueString, 10);
                        if (!isNaN(numericValue) && numericValue > 0) {
                          setSelectedIntervalMinutes(numericValue);
                        }
                      }}
                      className="w-full bg-muted/40 border border-border rounded-lg px-2.5 py-1.5 text-xs text-foreground placeholder:text-muted-foreground focus:outline-none focus:border-primary"
                    />
                  </div>

                  {/* Quiet Hours Section */}
                  <div className="pt-2 border-t border-border/40 space-y-2">
                    <label className="flex items-center gap-2 cursor-pointer select-none">
                      <input
                        type="checkbox"
                        checked={quietHoursEnabled}
                        onChange={function (e) {
                          setQuietHoursEnabled(e.target.checked);
                        }}
                        className="rounded border-border text-primary focus:ring-primary w-3.5 h-3.5"
                      />
                      <span className="text-[11px] font-medium text-foreground flex items-center gap-1.5">
                        <Moon className="w-3.5 h-3.5 text-indigo-400" />
                        <span>Quiet Hours (pause overnight)</span>
                      </span>
                    </label>

                    {quietHoursEnabled && (
                      <div className="grid grid-cols-2 gap-2 pl-5 pt-1">
                        <div>
                          <label className="text-[10px] text-muted-foreground">From:</label>
                          <input
                            type="time"
                            value={quietHoursStart}
                            onChange={function (e) {
                              setQuietHoursStart(e.target.value);
                            }}
                            className="w-full bg-muted/40 border border-border rounded px-2 py-1 text-xs text-foreground mt-0.5 focus:outline-none focus:border-primary"
                          />
                        </div>
                        <div>
                          <label className="text-[10px] text-muted-foreground">To:</label>
                          <input
                            type="time"
                            value={quietHoursEnd}
                            onChange={function (e) {
                              setQuietHoursEnd(e.target.value);
                            }}
                            className="w-full bg-muted/40 border border-border rounded px-2 py-1 text-xs text-foreground mt-0.5 focus:outline-none focus:border-primary"
                          />
                        </div>
                      </div>
                    )}
                  </div>

                  {/* Start Schedule Button */}
                  <button
                    onClick={handleTriggerStartSchedule}
                    className="w-full py-2 px-3 rounded-xl bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white font-semibold text-xs transition-all flex items-center justify-center gap-2 cursor-pointer shadow-blue-500/20 shadow-xs"
                  >
                    <Clock className="w-3.5 h-3.5" />
                    <span>
                      Start Auto-Runner (Every {selectedIntervalMinutes}m)
                    </span>
                  </button>
                </div>
              )}
            </div>
          )}

          {/* Regular Run / Fresh Run / Cancel Pipeline Buttons */}
          {isPipelineActive ? (
            <button
              onClick={props.onCancelPipeline}
              className="flex items-center gap-2 px-5 py-2 rounded-xl bg-red-600 hover:bg-red-500 text-white text-xs font-semibold shadow-xs transition-all cursor-pointer"
            >
              <Square className="w-3.5 h-3.5 fill-current" />
              <span>Cancel Pipeline</span>
            </button>
          ) : (
            <div className="flex items-center gap-2">
              <button
                onClick={props.onStartPipeline}
                className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold shadow-xs transition-all bg-gradient-to-r from-blue-600 to-indigo-600 hover:from-blue-500 hover:to-indigo-500 text-white shadow-blue-500/20 hover:shadow-blue-500/30 cursor-pointer"
                title="Incremental run: synthesizes topics on top of already fetched results"
              >
                <Play className="w-3.5 h-3.5 fill-current" />
                <span>Run Pipeline</span>
              </button>

              {props.onStartNewPipeline && (
                <button
                  onClick={props.onStartNewPipeline}
                  className="flex items-center gap-2 px-4 py-2 rounded-xl text-xs font-semibold shadow-xs transition-all bg-gradient-to-r from-emerald-600 to-teal-600 hover:from-emerald-500 hover:to-teal-500 text-white shadow-emerald-500/20 hover:shadow-emerald-500/30 cursor-pointer"
                  title="Fresh run: starts a new standalone run from scratch and saves it in DB alongside previous runs"
                >
                  <PlusCircle className="w-3.5 h-3.5" />
                  <span>Run New Pipeline</span>
                </button>
              )}
            </div>
          )}
        </div>
      </div>

      {/* Autonomous Auto-Runner Active Banner */}
      {isScheduleActive && scheduleStatus && (
        <div className="p-3.5 rounded-2xl border border-emerald-500/30 bg-emerald-500/10 flex flex-wrap items-center justify-between gap-3 text-xs shadow-xs animate-in fade-in-50 duration-200">
          <div className="flex items-center gap-3">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-emerald-400 opacity-75"></span>
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-emerald-500"></span>
            </span>
            <div className="flex flex-col sm:flex-row sm:items-center gap-1 sm:gap-3">
              <span className="font-semibold text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5">
                <Timer className="w-3.5 h-3.5 text-emerald-500" />
                <span>Autonomous Auto-Runner Active (Every {scheduleStatus.interval_minutes}m)</span>
              </span>

              {scheduleStatus.is_in_quiet_hours ? (
                <span className="text-amber-600 dark:text-amber-400 font-medium flex items-center gap-1">
                  <Moon className="w-3.5 h-3.5" />
                  <span>Quiet Hours ({scheduleStatus.quiet_hours_start} – {scheduleStatus.quiet_hours_end}). Paused until morning.</span>
                </span>
              ) : scheduleStatus.is_pipeline_running_now || isPipelineActive ? (
                <span className="text-blue-600 dark:text-blue-400 font-medium flex items-center gap-1.5">
                  <Loader2 className="w-3.5 h-3.5 animate-spin" />
                  <span>Executing Cycle #{scheduleStatus.total_cycles_completed + 1} now...</span>
                </span>
              ) : (
                <span className="text-muted-foreground font-mono flex items-center gap-1.5">
                  <span>Next run in:</span>
                  <strong className="text-foreground bg-background/80 border border-border/50 px-2 py-0.5 rounded font-mono font-bold">
                    {formatStopwatchDisplay(scheduleStatus.seconds_remaining)}
                  </strong>
                  <span>(Cycle #{scheduleStatus.total_cycles_completed + 1})</span>
                </span>
              )}

              {scheduleStatus.total_cycles_completed > 0 && (
                <span className="text-muted-foreground text-[11px] bg-background/50 border border-border/40 px-2 py-0.5 rounded font-mono">
                  {scheduleStatus.total_cycles_completed} cycle{scheduleStatus.total_cycles_completed > 1 ? "s" : ""} completed
                </span>
              )}
            </div>
          </div>

          <button
            onClick={props.onStopSchedule}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded-xl text-xs font-semibold bg-rose-500/15 text-rose-600 dark:text-rose-400 border border-rose-500/30 hover:bg-rose-500/25 transition-colors cursor-pointer"
          >
            <Square className="w-3 h-3 fill-current" />
            <span>Stop Auto-Runner</span>
          </button>
        </div>
      )}

      {/* Progress & 5-Phase Pipeline Stepper */}
      <div className="p-5 rounded-2xl bg-card border border-border/50 space-y-4 shadow-xs">
        {/* Status Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            {isPipelineActive ? (
              <Loader2 className="w-3.5 h-3.5 text-primary animate-spin" />
            ) : props.pipelineStatus === "completed" ? (
              <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
            ) : props.pipelineStatus === "cancelled" ? (
              <AlertCircle className="w-3.5 h-3.5 text-amber-600 dark:text-amber-400" />
            ) : (
              <Radio className="w-3.5 h-3.5 text-muted-foreground" />
            )}
            <span className="text-xs font-medium text-foreground">
              Status: <span className="capitalize">{props.pipelineStatus}</span>
            </span>
          </div>

          <span className="text-xs font-mono font-medium text-primary">
            {props.pipelineProgressPercentage}%
          </span>
        </div>

        {/* Progress Bar Container */}
        <div className="w-full h-1.5 bg-muted/60 rounded-full overflow-hidden border border-border/40 relative">
          <div
            className="h-full bg-gradient-to-r from-blue-600 via-indigo-500 to-cyan-400 transition-all duration-300 rounded-full"
            style={{ width: props.pipelineProgressPercentage + "%" }}
          ></div>
        </div>

        {/* 5-Phase Visual Stepper */}
        <div className="grid grid-cols-2 sm:grid-cols-5 gap-2.5 pt-1">
          {PIPELINE_PHASES.map((phase, phaseIndex) => {
            const PhaseIcon = phase.icon;
            const isCompleted = activePhaseIndex > phaseIndex + 1 || props.pipelineStatus === "completed";
            const isCurrent = isPipelineActive && activePhaseIndex === phaseIndex + 1;

            return (
              <div
                key={phase.id}
                className={
                  "p-2.5 rounded-xl border transition-all text-xs flex flex-col justify-between select-none " +
                  (isCurrent
                    ? "bg-primary/10 border-primary shadow-xs ring-1 ring-primary/40"
                    : isCompleted
                    ? "bg-emerald-500/5 border-emerald-500/30 text-foreground"
                    : "bg-muted/20 border-border/40 text-muted-foreground")
                }
              >
                <div className="flex items-center justify-between mb-1.5">
                  <span className="text-[10px] font-mono text-muted-foreground">
                    0{phaseIndex + 1}
                  </span>
                  {isCurrent ? (
                    <Loader2 className="w-3.5 h-3.5 text-primary animate-spin" />
                  ) : isCompleted ? (
                    <CheckCircle2 className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400" />
                  ) : (
                    <PhaseIcon className="w-3.5 h-3.5 text-muted-foreground/60" />
                  )}
                </div>
                <div>
                  <div className={"font-medium " + (isCurrent ? "text-primary font-semibold" : isCompleted ? "text-foreground" : "text-muted-foreground")}>
                    {phase.name}
                  </div>
                  <div className="text-[10px] text-muted-foreground/80 truncate">
                    {phase.desc}
                  </div>
                </div>
              </div>
            );
          })}
        </div>

        {/* Current Activity: Clean live step message only when active */}
        {isPipelineActive && props.currentPipelineStepMessage && (
          <div className="text-[11px] text-muted-foreground font-mono truncate pt-1 border-t border-border/30">
            {props.currentPipelineStepMessage}
          </div>
        )}
      </div>

      {/* Old Pipelines Execution History */}
      {recentRuns.length > 0 && (
        <div className="p-5 rounded-2xl bg-card border border-border/50 shadow-xs space-y-3 select-none">
          <div className="flex items-center justify-between border-b border-border/40 pb-3">
            <div className="flex items-center gap-2">
              <Clock className="w-4 h-4 text-muted-foreground" />
              <h3 className="text-xs font-semibold text-foreground">
                Past Pipeline Runs & Timestamps ({recentRuns.length} Total Runs Stored)
              </h3>
            </div>
            <span className="text-[11px] text-muted-foreground font-mono">
              Storage: intelligence_records
            </span>
          </div>

          <div className="divide-y divide-border/40 max-h-64 overflow-y-auto">
            {recentRuns.map((run) => (
              <div
                key={run.id}
                className="py-2.5 flex items-center justify-between text-xs hover:bg-muted/30 px-2 rounded-lg transition-colors"
              >
                <div className="flex items-center gap-3">
                  <span className="font-mono text-[11px] text-muted-foreground/70">#{run.id}</span>
                  <span className="font-semibold text-foreground">Intelligence Run</span>
                  <span
                    className={
                      "text-[9px] font-semibold uppercase tracking-wider px-2 py-0.5 rounded-md border " +
                      (run.run_type === "fresh"
                        ? "bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 border-emerald-500/30"
                        : "bg-blue-500/10 text-blue-600 dark:text-blue-400 border-blue-500/30")
                    }
                  >
                    {run.run_type === "fresh" ? "Fresh Run" : "Incremental"}
                  </span>
                  <span className="text-muted-foreground flex items-center gap-1.5 flex-wrap">
                    <span>Ran on</span>
                    <strong className="text-foreground/90 font-medium font-mono">
                      {formatPipelineDate(run.finished_at || run.started_at)}
                    </strong>
                    {formatPipelineDuration(run.started_at, run.finished_at) && (
                      <span className="text-muted-foreground/80 font-mono text-[10px] bg-muted/60 px-1.5 py-0.5 rounded border border-border/40">
                        {formatPipelineDuration(run.started_at, run.finished_at)}
                      </span>
                    )}
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <span
                    className={
                      "text-[10px] font-mono px-2.5 py-0.5 rounded-full font-medium " +
                      (run.status === "completed"
                        ? "bg-emerald-500/15 text-emerald-600 dark:text-emerald-400"
                        : run.status === "running"
                        ? "bg-primary/15 text-primary"
                        : "bg-amber-500/15 text-amber-600 dark:text-amber-400")
                    }
                  >
                    {run.status.toUpperCase()}
                  </span>
                  {props.onInspectRun && (
                    <button
                      onClick={() => props.onInspectRun!(run.id)}
                      className="text-[11px] text-primary hover:underline font-medium ml-2 cursor-pointer"
                    >
                      Inspect Keywords →
                    </button>
                  )}
                </div>
              </div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
