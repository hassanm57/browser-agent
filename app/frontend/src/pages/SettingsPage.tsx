import { useState, useEffect } from "react";
import type { ApplicationSettings, CookieAccount, CookieVerificationResult } from "../types";
import {
  Save,
  Check,
  Cpu,
  Globe,
  Sliders,
  Palette,
  Sun,
  Moon,
  Key,
  Shield,
  Download,
  Upload,
  Trash2,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  X,
  LogIn
} from "lucide-react";

interface SettingsPageProps {
  currentSettings: ApplicationSettings;
  onSaveSettings: (updatedSettings: ApplicationSettings) => void;
  currentTheme?: "dark" | "light";
  onToggleTheme?: () => void;
  backendApiBaseUrl?: string;
}

export function SettingsPage(props: SettingsPageProps) {
  const [formState, setFormState] = useState<ApplicationSettings>(props.currentSettings);
  const [saveSuccessMessage, setSaveSuccessMessage] = useState(false);

  // Cookie accounts state
  const [cookieAccountsList, setCookieAccountsList] = useState<CookieAccount[]>([]);
  const [activeCookieFilePath, setActiveCookieFilePath] = useState<string>("");
  const [isLoadingCookieAccounts, setIsLoadingCookieAccounts] = useState(false);

  // Verification status state: maps account_name to status object
  const [verificationStatusMap, setVerificationStatusMap] = useState<
    Record<string, { isVerifying: boolean; result?: CookieVerificationResult }>
  >({});

  // Export modal state
  const [isExportModalOpen, setIsExportModalOpen] = useState(false);
  const [exportAccountNameInput, setExportAccountNameInput] = useState("account_default");
  const [isExportingCookies, setIsExportingCookies] = useState(false);
  const [exportFeedbackMessage, setExportFeedbackMessage] = useState<string | null>(null);

  // Import modal state
  const [isImportModalOpen, setIsImportModalOpen] = useState(false);
  const [importAccountNameInput, setImportAccountNameInput] = useState("");
  const [importJsonContentInput, setImportJsonContentInput] = useState("");
  const [isImportingCookies, setIsImportingCookies] = useState(false);
  const [importFeedbackMessage, setImportFeedbackMessage] = useState<string | null>(null);

  // Interactive browser login state
  const [isLoginModalOpen, setIsLoginModalOpen] = useState(false);
  const [loginAccountNameInput, setLoginAccountNameInput] = useState("account_2");
  const [isLoggingInViaBrowser, setIsLoggingInViaBrowser] = useState(false);
  const [loginFeedbackMessage, setLoginFeedbackMessage] = useState<string | null>(null);

  const apiBaseUrl = props.backendApiBaseUrl || "http://localhost:8083";

  // Sync form state if props change
  useEffect(function () {
    setFormState(props.currentSettings);
  }, [props.currentSettings]);

  // Load cookie accounts from backend on component mount
  useEffect(function () {
    fetchCookieAccounts();
  }, []);

  function fetchCookieAccounts() {
    setIsLoadingCookieAccounts(true);
    fetch(apiBaseUrl + "/api/cookies/accounts")
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        if (data && data.accounts) {
          setCookieAccountsList(data.accounts);
          setActiveCookieFilePath(data.active_cookie_file_path || "");
        }
        setIsLoadingCookieAccounts(false);
      })
      .catch(function (error) {
        console.error("Failed to fetch cookie accounts:", error);
        setIsLoadingCookieAccounts(false);
      });
  }

  function handleFieldChange(fieldKey: keyof ApplicationSettings, fieldValue: string) {
    const updatedFormState = { ...formState };
    updatedFormState[fieldKey] = fieldValue;
    setFormState(updatedFormState);
  }

  function handleFormSubmit(event: React.FormEvent) {
    event.preventDefault();
    props.onSaveSettings(formState);
    setSaveSuccessMessage(true);
    setTimeout(function () {
      setSaveSuccessMessage(false);
    }, 2500);
  }

  function handleSelectActiveAccount(targetAccountName: string) {
    fetch(apiBaseUrl + "/api/cookies/select", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_name: targetAccountName })
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        if (data && data.settings) {
          props.onSaveSettings(data.settings);
        }
        fetchCookieAccounts();
      })
      .catch(function (error) {
        console.error("Failed to select active cookie account:", error);
      });
  }

  function handleDeleteAccount(targetAccountName: string) {
    const confirmed = window.confirm(
      "Are you sure you want to delete the cookie file for '" + targetAccountName + "'?"
    );
    if (!confirmed) {
      return;
    }

    fetch(apiBaseUrl + "/api/cookies/" + encodeURIComponent(targetAccountName), {
      method: "DELETE"
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        if (data && data.settings) {
          props.onSaveSettings(data.settings);
        }
        fetchCookieAccounts();
      })
      .catch(function (error) {
        console.error("Failed to delete cookie account:", error);
      });
  }

  function handleVerifyAccount(targetAccountName: string) {
    const updatedMap = { ...verificationStatusMap };
    updatedMap[targetAccountName] = { isVerifying: true };
    setVerificationStatusMap(updatedMap);

    fetch(apiBaseUrl + "/api/cookies/verify", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_name: targetAccountName })
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        const nextMap = { ...verificationStatusMap };
        nextMap[targetAccountName] = { isVerifying: false, result: data };
        setVerificationStatusMap(nextMap);
      })
      .catch(function (error) {
        const nextMap = { ...verificationStatusMap };
        nextMap[targetAccountName] = {
          isVerifying: false,
          result: { success: false, is_authenticated: false, error: String(error) }
        };
        setVerificationStatusMap(nextMap);
      });
  }

  function handleExportSubmit(event: React.FormEvent) {
    event.preventDefault();
    setIsExportingCookies(true);
    setExportFeedbackMessage(null);

    fetch(apiBaseUrl + "/api/cookies/export", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_name: exportAccountNameInput.trim() })
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        setIsExportingCookies(false);
        if (data && data.result && data.result.success) {
          setExportFeedbackMessage(
            "Successfully exported " +
              data.result.total_cookies +
              " cookies (" +
              data.result.x_cookies_count +
              " X.com cookies)!"
          );
          if (data.settings) {
            props.onSaveSettings(data.settings);
          }
          fetchCookieAccounts();
          setTimeout(function () {
            setIsExportModalOpen(false);
            setExportFeedbackMessage(null);
          }, 1800);
        } else {
          setExportFeedbackMessage("Export failed: " + (data.detail || "Unknown error"));
        }
      })
      .catch(function (error) {
        setIsExportingCookies(false);
        setExportFeedbackMessage("Error during export: " + String(error));
      });
  }

  function handleImportSubmit(event: React.FormEvent) {
    event.preventDefault();
    setIsImportingCookies(true);
    setImportFeedbackMessage(null);

    let parsedPayload = null;
    try {
      parsedPayload = JSON.parse(importJsonContentInput.trim());
    } catch (parseError) {
      setIsImportingCookies(false);
      setImportFeedbackMessage("Invalid JSON format. Please paste valid JSON cookies.");
      return;
    }

    fetch(apiBaseUrl + "/api/cookies/import", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        account_name: importAccountNameInput.trim() || "imported_account",
        cookies_data: parsedPayload
      })
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        setIsImportingCookies(false);
        if (data && data.result && data.result.success) {
          setImportFeedbackMessage(
            "Successfully imported " +
              data.result.total_cookies +
              " cookies (" +
              data.result.x_cookies_count +
              " X.com cookies)!"
          );
          if (data.settings) {
            props.onSaveSettings(data.settings);
          }
          fetchCookieAccounts();
          setTimeout(function () {
            setIsImportModalOpen(false);
            setImportFeedbackMessage(null);
            setImportJsonContentInput("");
            setImportAccountNameInput("");
          }, 1800);
        } else {
          setImportFeedbackMessage("Import failed: " + (data.detail || "Unknown error"));
        }
      })
      .catch(function (error) {
        setIsImportingCookies(false);
        setImportFeedbackMessage("Error during import: " + String(error));
      });
  }

  function handleInteractiveLoginSubmit(event: React.FormEvent) {
    event.preventDefault();
    setIsLoggingInViaBrowser(true);
    setLoginFeedbackMessage("Browser window opened! Please log in to your X.com account in the browser window...");

    fetch(apiBaseUrl + "/api/cookies/interactive-login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        account_name: loginAccountNameInput.trim() || "account_2",
        timeout_seconds: 120
      })
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        setIsLoggingInViaBrowser(false);
        if (data && data.result && data.result.success) {
          const detectedInfo = data.result.detected_account ? " as " + data.result.detected_account : "";
          setLoginFeedbackMessage(
            "Successfully logged in" +
              detectedInfo +
              "! Saved " +
              data.result.total_cookies +
              " cookies (" +
              data.result.x_cookies_count +
              " X.com cookies) to " +
              data.result.file_name
          );
          if (data.settings) {
            props.onSaveSettings(data.settings);
          }
          fetchCookieAccounts();
          setTimeout(function () {
            setIsLoginModalOpen(false);
            setLoginFeedbackMessage(null);
          }, 2500);
        } else {
          const failureDetail =
            (data && data.detail) ||
            (data && data.result && data.result.error) ||
            "Interactive login was not completed before the timeout.";
          setLoginFeedbackMessage("Interactive login failed: " + failureDetail);
        }
      })
      .catch(function (error) {
        setIsLoggingInViaBrowser(false);
        setLoginFeedbackMessage("Error during interactive login: " + String(error));
      });
  }

  const isDarkModeActive = props.currentTheme === "dark";

  return (
    <div className="space-y-6 max-w-4xl pb-12">
      {/* Header */}
      <div className="flex flex-col md:flex-row md:items-center md:justify-between gap-4 pb-4 border-b border-border">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground">
            System & AI Settings
          </h2>
          <p className="text-xs text-muted-foreground mt-0.5">
            Configure appearance theme, AI inference endpoint, X.com cookie authentication, and mining thresholds.
          </p>
        </div>

        {saveSuccessMessage && (
          <div className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-emerald-500/15 border border-emerald-500/30 text-emerald-600 dark:text-emerald-400 text-xs font-semibold animate-in fade-in-50">
            <Check className="w-4 h-4" />
            <span>Settings saved successfully!</span>
          </div>
        )}
      </div>

      {/* Appearance & Theme Section */}
      <div className="p-5 rounded-lg bg-card border border-border space-y-4 shadow-xs">
        <div className="flex items-center gap-2 border-b border-border pb-3">
          <Palette className="w-4 h-4 text-primary" />
          <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
            Appearance & Interface Theme
          </h3>
        </div>

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 p-4 rounded-lg bg-muted/30 border border-border">
          <div>
            <span className="text-xs font-semibold text-foreground block">
              Theme Mode
            </span>
            <span className="text-[11px] text-muted-foreground mt-0.5 block">
              Toggle between Crisp Light Mode and Deep Intelligence Dark Mode.
            </span>
          </div>

          <div className="inline-flex items-center p-1 rounded-xl bg-muted border border-border gap-1 shrink-0 select-none">
            <button
              type="button"
              onClick={function () {
                if (isDarkModeActive && props.onToggleTheme) {
                  props.onToggleTheme();
                }
              }}
              className={
                "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 cursor-pointer " +
                (!isDarkModeActive
                  ? "bg-card text-foreground font-semibold shadow-xs border border-border"
                  : "text-muted-foreground hover:text-foreground")
              }
            >
              <Sun className="w-3.5 h-3.5 text-amber-500" />
              <span>Light</span>
            </button>

            <button
              type="button"
              onClick={function () {
                if (!isDarkModeActive && props.onToggleTheme) {
                  props.onToggleTheme();
                }
              }}
              className={
                "flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium transition-all duration-200 cursor-pointer " +
                (isDarkModeActive
                  ? "bg-card text-foreground font-semibold shadow-xs border border-border"
                  : "text-muted-foreground hover:text-foreground")
              }
            >
              <Moon className="w-3.5 h-3.5 text-blue-400" />
              <span>Dark</span>
            </button>
          </div>
        </div>
      </div>

      {/* X (Twitter) Session & Headless Cookies Card */}
      <div className="p-5 rounded-lg bg-card border border-border space-y-4 shadow-xs">
        <div className="flex items-center justify-between border-b border-border pb-3">
          <div className="flex items-center gap-2">
            <Key className="w-4 h-4 text-amber-500 dark:text-amber-400" />
            <div>
              <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
                X (Twitter) Session & Cookie Authentication
              </h3>
              {activeCookieFilePath && (
                <span className="text-[10px] text-muted-foreground block">
                  Active file: <code className="font-mono text-foreground font-semibold">{activeCookieFilePath}</code>
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={fetchCookieAccounts}
              disabled={isLoadingCookieAccounts}
              className="flex items-center gap-1 px-2.5 py-1 rounded bg-muted hover:bg-muted/80 text-[11px] font-medium text-foreground transition-colors cursor-pointer"
            >
              <RefreshCw className={"w-3 h-3 " + (isLoadingCookieAccounts ? "animate-spin" : "")} />
              <span>Refresh</span>
            </button>

            <button
              type="button"
              onClick={function () {
                setLoginAccountNameInput("account_2");
                setLoginFeedbackMessage(null);
                setIsLoginModalOpen(true);
              }}
              className="flex items-center gap-1 px-2.5 py-1 rounded bg-purple-600/15 hover:bg-purple-600/25 border border-purple-500/30 text-[11px] font-semibold text-purple-600 dark:text-purple-400 transition-colors cursor-pointer"
              title="Launch a visible browser to log in directly"
            >
              <LogIn className="w-3 h-3" />
              <span>Log In via Browser</span>
            </button>

            <button
              type="button"
              onClick={function () {
                setExportAccountNameInput("account_default");
                setExportFeedbackMessage(null);
                setIsExportModalOpen(true);
              }}
              className="flex items-center gap-1 px-2.5 py-1 rounded bg-blue-600/15 hover:bg-blue-600/25 border border-blue-500/30 text-[11px] font-semibold text-blue-600 dark:text-blue-400 transition-colors cursor-pointer"
            >
              <Download className="w-3 h-3" />
              <span>Export from Browser</span>
            </button>

            <button
              type="button"
              onClick={function () {
                setImportAccountNameInput("");
                setImportJsonContentInput("");
                setImportFeedbackMessage(null);
                setIsImportModalOpen(true);
              }}
              className="flex items-center gap-1 px-2.5 py-1 rounded bg-muted hover:bg-muted/80 border border-border text-[11px] font-semibold text-foreground transition-colors cursor-pointer"
            >
              <Upload className="w-3 h-3" />
              <span>Import JSON</span>
            </button>
          </div>
        </div>

        <p className="text-[11px] text-muted-foreground leading-relaxed">
          For headless servers without a GUI display, the scraper injects authenticated cookies automatically from a JSON file.
          This preserves your signed-in X.com session without prompting for login or opening Chrome windows.
        </p>

        {/* Available Accounts Table */}
        <div className="space-y-2">
          <div className="text-[11px] font-bold text-muted-foreground uppercase tracking-wider">
            Available Cookie Accounts ({cookieAccountsList.length})
          </div>

          {cookieAccountsList.length === 0 ? (
            <div className="p-4 rounded-lg bg-muted/30 border border-dashed border-border text-center space-y-2">
              <Shield className="w-6 h-6 mx-auto text-muted-foreground/60" />
              <p className="text-xs font-medium text-foreground">No JSON cookie profiles found in cookies/</p>
              <p className="text-[11px] text-muted-foreground max-w-md mx-auto">
                Click <strong>"Log In via Browser"</strong> to authenticate in a dedicated browser window, <strong>"Export from Browser"</strong> to capture cookies from your current Chrome profile, or <strong>"Import JSON"</strong> to paste cookies.
              </p>
            </div>
          ) : (
            <div className="border border-border rounded-lg overflow-hidden divide-y divide-border">
              {cookieAccountsList.map(function (accountItem) {
                const isThisAccountActive = accountItem.is_active;
                const verifyState = verificationStatusMap[accountItem.account_name];

                return (
                  <div
                    key={accountItem.account_name}
                    className={
                      "p-3.5 flex flex-col md:flex-row md:items-center justify-between gap-3 transition-colors " +
                      (isThisAccountActive ? "bg-blue-500/5 dark:bg-blue-500/10" : "bg-card hover:bg-muted/20")
                    }
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-bold text-foreground">
                          {accountItem.account_name}
                        </span>

                        {accountItem.detected_account && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-purple-500/15 text-purple-600 dark:text-purple-400 border border-purple-500/30">
                            {accountItem.detected_account}
                          </span>
                        )}

                        {isThisAccountActive && (
                          <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-blue-500/20 text-blue-600 dark:text-blue-400 border border-blue-500/30">
                            ACTIVE
                          </span>
                        )}

                        {accountItem.has_auth_token ? (
                          <span className="flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-emerald-500/15 text-emerald-600 dark:text-emerald-400 border border-emerald-500/30">
                            <CheckCircle2 className="w-3 h-3" />
                            <span>auth_token verified</span>
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                            <AlertCircle className="w-3 h-3" />
                            <span>no auth_token</span>
                          </span>
                        )}
                      </div>

                      <div className="text-[11px] text-muted-foreground flex flex-wrap items-center gap-3">
                        <span>{accountItem.x_cookies_count} X cookies ({accountItem.total_cookies} total)</span>
                        {accountItem.detected_account ? (
                          <>
                            <span>•</span>
                            <span>Account: <strong className="text-foreground">{accountItem.detected_account}</strong></span>
                          </>
                        ) : accountItem.user_id ? (
                          <>
                            <span>•</span>
                            <span>User ID: <code className="text-[10px] font-mono">{accountItem.user_id}</code></span>
                          </>
                        ) : null}
                        <span>•</span>
                        <span>File: <code className="text-[10px] font-mono">{accountItem.relative_path}</code></span>
                        {accountItem.last_modified && (
                          <>
                            <span>•</span>
                            <span>Updated: {accountItem.last_modified.replace("T", " ").substring(0, 19)}</span>
                          </>
                        )}
                      </div>

                      {/* Verification feedback badge */}
                      {verifyState && verifyState.result && (
                        <div className="pt-1">
                          {verifyState.result.is_authenticated ? (
                            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
                              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                              <span>
                                Session Live & Authenticated
                                {verifyState.result.detected_account
                                  ? " as " + verifyState.result.detected_account
                                  : " on X.com!"}
                              </span>
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-red-500 dark:text-red-400">
                              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                              <span>
                                Authentication Check Failed: {verifyState.result.error || "Not signed in"}
                              </span>
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      {!isThisAccountActive && (
                        <button
                          type="button"
                          onClick={function () {
                            handleSelectActiveAccount(accountItem.account_name);
                          }}
                          className="px-2.5 py-1 rounded bg-muted hover:bg-muted/80 text-[11px] font-semibold text-foreground border border-border transition-colors cursor-pointer"
                        >
                          Use This Account
                        </button>
                      )}

                      <button
                        type="button"
                        onClick={function () {
                          handleVerifyAccount(accountItem.account_name);
                        }}
                        disabled={verifyState && verifyState.isVerifying}
                        className="flex items-center gap-1 px-2.5 py-1 rounded bg-muted hover:bg-muted/80 text-[11px] font-medium text-foreground border border-border transition-colors cursor-pointer"
                      >
                        <RefreshCw className={"w-3 h-3 " + (verifyState && verifyState.isVerifying ? "animate-spin" : "")} />
                        <span>{verifyState && verifyState.isVerifying ? "Testing..." : "Test Auth"}</span>
                      </button>

                      <button
                        type="button"
                        onClick={function () {
                          handleDeleteAccount(accountItem.account_name);
                        }}
                        className="p-1 rounded text-muted-foreground hover:text-red-500 hover:bg-red-500/10 transition-colors cursor-pointer"
                        title="Delete cookie file"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      <form onSubmit={handleFormSubmit} className="space-y-6">
        {/* LLM & Inference Parameters Card */}
        <div className="p-5 rounded-lg bg-card border border-border space-y-4 shadow-xs">
          <div className="flex items-center gap-2 border-b border-border pb-3">
            <Cpu className="w-4 h-4 text-blue-500 dark:text-blue-400" />
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
              AI Model Inference Engine
            </h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                Model Server Base URL
              </label>
              <input
                type="text"
                value={formState.vllm_base_url || ""}
                onChange={function (e) {
                  handleFieldChange("vllm_base_url", e.target.value);
                }}
                className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-primary transition-colors"
              />
              <span className="text-[10px] text-muted-foreground mt-1 block">
                Default: http://10.13.11.214:8000/v1
              </span>
            </div>

            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                API Key
              </label>
              <input
                type="text"
                value={formState.vllm_api_key || ""}
                onChange={function (e) {
                  handleFieldChange("vllm_api_key", e.target.value);
                }}
                className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-primary transition-colors"
              />
              <span className="text-[10px] text-muted-foreground mt-1 block">
                Local instance default is EMPTY
              </span>
            </div>

            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                Model Name
              </label>
              <input
                type="text"
                value={formState.llm_model_name || ""}
                onChange={function (e) {
                  handleFieldChange("llm_model_name", e.target.value);
                }}
                className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-primary transition-colors"
              />
              <span className="text-[10px] text-muted-foreground mt-1 block">
                Currently configured: Strategic AI Model
              </span>
            </div>

            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                Max Output Tokens
              </label>
              <input
                type="number"
                value={formState.llm_maximum_tokens || "8192"}
                onChange={function (e) {
                  handleFieldChange("llm_maximum_tokens", e.target.value);
                }}
                className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-primary transition-colors"
              />
            </div>
          </div>
        </div>

        {/* Browser & Profile Settings Card */}
        <div className="p-5 rounded-lg bg-card border border-border space-y-4 shadow-xs">
          <div className="flex items-center gap-2 border-b border-border pb-3">
            <Globe className="w-4 h-4 text-emerald-500 dark:text-emerald-400" />
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
              Browser-Use & Chrome Profile
            </h3>
          </div>

          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {/* Headless Mode Toggle */}
            <div className="flex items-center justify-between p-3 rounded bg-muted/40 border border-border">
              <div>
                <span className="text-xs font-medium text-foreground block">Headless Browser</span>
                <span className="text-[10px] text-muted-foreground">
                  Run Chrome in background (off = headful visible window)
                </span>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={formState.headless_mode === "true"}
                  onChange={function (e) {
                    handleFieldChange("headless_mode", e.target.checked ? "true" : "false");
                  }}
                  className="sr-only peer"
                />
                <div className="w-9 h-5 bg-muted-foreground/30 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-border after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-blue-600"></div>
              </label>
            </div>

            {/* Real Chrome Profile Toggle */}
            <div className="flex items-center justify-between p-3 rounded bg-muted/40 border border-border">
              <div>
                <span className="text-xs font-medium text-foreground block">Use Real Chrome Profile</span>
                <span className="text-[10px] text-muted-foreground">
                  Clones local default profile when running on desktop
                </span>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={formState.use_real_chrome === "true"}
                  onChange={function (e) {
                    handleFieldChange("use_real_chrome", e.target.checked ? "true" : "false");
                  }}
                  className="sr-only peer"
                />
                <div className="w-9 h-5 bg-muted-foreground/30 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-border after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-blue-600"></div>
              </label>
            </div>

            {/* Ask for Login Feature Toggle (User-requested: disabled by default) */}
            <div className="flex items-center justify-between p-3 rounded bg-muted/40 border border-border md:col-span-2">
              <div>
                <div className="flex items-center gap-1.5">
                  <span className="text-xs font-medium text-foreground block">
                    Interactive "Ask for Login" Prompt
                  </span>
                  <span className="px-1.5 py-0.5 rounded text-[9px] font-bold bg-muted text-muted-foreground border border-border">
                    OPTIONAL
                  </span>
                </div>
                <span className="text-[10px] text-muted-foreground">
                  When enabled, pops up a visible Chrome window and pauses for manual login if unauthenticated. Leave <strong>DISABLED (default)</strong> on headless servers to avoid blocking runs.
                </span>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={formState.ask_for_login_enabled === "true"}
                  onChange={function (e) {
                    handleFieldChange("ask_for_login_enabled", e.target.checked ? "true" : "false");
                  }}
                  className="sr-only peer"
                />
                <div className="w-9 h-5 bg-muted-foreground/30 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-border after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-blue-600"></div>
              </label>
            </div>
          </div>
        </div>

        {/* Mining Thresholds Card */}
        <div className="p-5 rounded-lg bg-card border border-border space-y-4 shadow-xs">
          <div className="flex items-center gap-2 border-b border-border pb-3">
            <Sliders className="w-4 h-4 text-purple-500 dark:text-purple-400" />
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
              Timeline Mining Thresholds
            </h3>
          </div>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                Max Tweets Per Trend
              </label>
              <input
                type="number"
                value={formState.maximum_tweets_per_trend || "20"}
                onChange={function (e) {
                  handleFieldChange("maximum_tweets_per_trend", e.target.value);
                }}
                className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-primary transition-colors"
              />
            </div>

            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                Max Scroll Rounds
              </label>
              <input
                type="number"
                value={formState.maximum_scroll_rounds || "12"}
                onChange={function (e) {
                  handleFieldChange("maximum_scroll_rounds", e.target.value);
                }}
                className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-primary transition-colors"
              />
            </div>

            <div>
              <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                Top Trends To Mine
              </label>
              <input
                type="number"
                value={formState.number_of_trends_to_mine || "5"}
                onChange={function (e) {
                  handleFieldChange("number_of_trends_to_mine", e.target.value);
                }}
                className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-primary transition-colors"
              />
            </div>
          </div>
        </div>

        {/* Submit Action */}
        <div className="flex justify-end">
          <button
            type="submit"
            className="flex items-center gap-2 px-5 py-2 rounded-md bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-colors shadow cursor-pointer"
          >
            <Save className="w-4 h-4" />
            <span>Save Configuration</span>
          </button>
        </div>
      </form>

      {/* Export Cookies Modal */}
      {isExportModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4 animate-in fade-in-50">
          <div className="bg-card border border-border rounded-xl shadow-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center gap-2">
                <Download className="w-4 h-4 text-blue-500" />
                <h4 className="text-sm font-bold text-foreground">Export Cookies from Browser</h4>
              </div>
              <button
                type="button"
                onClick={function () {
                  setIsExportModalOpen(false);
                }}
                className="p-1 rounded text-muted-foreground hover:text-foreground cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-muted-foreground">
              Extracts session cookies and saves them to{" "}
              <code className="text-foreground font-mono font-bold">cookies/{exportAccountNameInput}.json</code>.
            </p>

            <div className="p-3 rounded bg-amber-500/10 border border-amber-500/20 text-[11px] text-amber-700 dark:text-amber-400 space-y-1">
              <p className="font-semibold flex items-center gap-1">
                <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                <span>Notice for Google Chrome users:</span>
              </p>
              <p>
                Windows locks Chrome's cookie files while Google Chrome is open. If exporting from your desktop Chrome profile, please <strong>close Google Chrome</strong> before exporting, or use <strong>"Log In via Browser"</strong> to authenticate in an isolated browser window.
              </p>
            </div>

            <form onSubmit={handleExportSubmit} className="space-y-4">
              <div>
                <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                  Account Identifier / Label
                </label>
                <input
                  type="text"
                  value={exportAccountNameInput}
                  onChange={function (e) {
                    setExportAccountNameInput(e.target.value);
                  }}
                  placeholder="e.g. account_default or x_osint_account"
                  required
                  className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground outline-none focus:border-primary transition-colors font-mono"
                />
              </div>

              {exportFeedbackMessage && (
                <div className="p-3 rounded bg-muted/50 border border-border text-xs font-medium text-foreground">
                  {exportFeedbackMessage}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={function () {
                    setIsExportModalOpen(false);
                  }}
                  className="px-4 py-2 rounded bg-muted hover:bg-muted/80 text-xs font-medium text-foreground transition-colors cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isExportingCookies}
                  className="flex items-center gap-1.5 px-4 py-2 rounded bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-colors cursor-pointer disabled:opacity-50"
                >
                  {isExportingCookies ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Exporting...</span>
                    </>
                  ) : (
                    <>
                      <Download className="w-3.5 h-3.5" />
                      <span>Start Export</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Import Cookies Modal */}
      {isImportModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4 animate-in fade-in-50">
          <div className="bg-card border border-border rounded-xl shadow-2xl max-w-lg w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center gap-2">
                <Upload className="w-4 h-4 text-emerald-500" />
                <h4 className="text-sm font-bold text-foreground">Import Cookie JSON</h4>
              </div>
              <button
                type="button"
                onClick={function () {
                  setIsImportModalOpen(false);
                }}
                className="p-1 rounded text-muted-foreground hover:text-foreground cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-muted-foreground">
              Paste cookies exported from browser extensions (e.g. <em>Cookie-Editor</em>) or another machine. Both flat cookie arrays and standard storage_state format are accepted.
            </p>

            <form onSubmit={handleImportSubmit} className="space-y-4">
              <div>
                <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                  Account Name
                </label>
                <input
                  type="text"
                  value={importAccountNameInput}
                  onChange={function (e) {
                    setImportAccountNameInput(e.target.value);
                  }}
                  placeholder="e.g. account_secondary"
                  required
                  className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground outline-none focus:border-primary transition-colors font-mono"
                />
              </div>

              <div>
                <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                  Paste JSON Cookies
                </label>
                <textarea
                  rows={7}
                  value={importJsonContentInput}
                  onChange={function (e) {
                    setImportJsonContentInput(e.target.value);
                  }}
                  placeholder="[ { &quot;name&quot;: &quot;auth_token&quot;, &quot;value&quot;: &quot;...&quot;, &quot;domain&quot;: &quot;.x.com&quot; }, ... ]"
                  required
                  className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground outline-none focus:border-primary transition-colors font-mono text-[11px]"
                />
              </div>

              {importFeedbackMessage && (
                <div className="p-3 rounded bg-muted/50 border border-border text-xs font-medium text-foreground">
                  {importFeedbackMessage}
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={function () {
                    setIsImportModalOpen(false);
                  }}
                  className="px-4 py-2 rounded bg-muted hover:bg-muted/80 text-xs font-medium text-foreground transition-colors cursor-pointer"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isImportingCookies}
                  className="flex items-center gap-1.5 px-4 py-2 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold transition-colors cursor-pointer disabled:opacity-50"
                >
                  {isImportingCookies ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Importing...</span>
                    </>
                  ) : (
                    <>
                      <Upload className="w-3.5 h-3.5" />
                      <span>Save & Activate</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* Interactive Browser Login Modal */}
      {isLoginModalOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/60 backdrop-blur-xs p-4 animate-in fade-in-50">
          <div className="bg-card border border-border rounded-xl shadow-2xl max-w-md w-full p-6 space-y-4">
            <div className="flex items-center justify-between border-b border-border pb-3">
              <div className="flex items-center gap-2">
                <LogIn className="w-4 h-4 text-purple-500" />
                <h4 className="text-sm font-bold text-foreground">Log In via Browser</h4>
              </div>
              <button
                type="button"
                onClick={function () {
                  if (!isLoggingInViaBrowser) {
                    setIsLoginModalOpen(false);
                  }
                }}
                disabled={isLoggingInViaBrowser}
                className="p-1 rounded text-muted-foreground hover:text-foreground cursor-pointer disabled:opacity-30"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-muted-foreground leading-relaxed">
              Opens a dedicated, visible Google Chrome window navigated to <strong>https://x.com/login</strong>.
              Log into your target account (e.g. <code>@Hassan1Mansoor</code>). Once signed in, your session cookies are automatically captured and saved.
            </p>

            <form onSubmit={handleInteractiveLoginSubmit} className="space-y-4">
              <div>
                <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                  Save Account Name As
                </label>
                <input
                  type="text"
                  value={loginAccountNameInput}
                  onChange={function (e) {
                    setLoginAccountNameInput(e.target.value);
                  }}
                  placeholder="e.g. account_2 or Hassan1Mansoor"
                  required
                  disabled={isLoggingInViaBrowser}
                  className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground outline-none focus:border-primary transition-colors font-mono disabled:opacity-50"
                />
              </div>

              {loginFeedbackMessage && (
                <div className="p-3 rounded bg-muted/60 border border-border text-xs font-medium text-foreground flex items-center gap-2">
                  {isLoggingInViaBrowser && (
                    <RefreshCw className="w-3.5 h-3.5 animate-spin text-purple-500 shrink-0" />
                  )}
                  <span>{loginFeedbackMessage}</span>
                </div>
              )}

              <div className="flex justify-end gap-2 pt-2">
                <button
                  type="button"
                  onClick={function () {
                    setIsLoginModalOpen(false);
                  }}
                  disabled={isLoggingInViaBrowser}
                  className="px-4 py-2 rounded bg-muted hover:bg-muted/80 text-xs font-medium text-foreground transition-colors cursor-pointer disabled:opacity-50"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isLoggingInViaBrowser}
                  className="flex items-center gap-1.5 px-4 py-2 rounded bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold transition-colors cursor-pointer disabled:opacity-50"
                >
                  {isLoggingInViaBrowser ? (
                    <>
                      <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                      <span>Waiting for Login...</span>
                    </>
                  ) : (
                    <>
                      <LogIn className="w-3.5 h-3.5" />
                      <span>Open Browser Window</span>
                    </>
                  )}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  );
}
