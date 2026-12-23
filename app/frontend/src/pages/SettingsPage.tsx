import { useState, useEffect } from "react";
import type {
  ApplicationSettings,
  CookieAccount,
  CookieVerificationResult,
  ProxyTestResult
} from "../types";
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
  Upload,
  Trash2,
  CheckCircle2,
  AlertCircle,
  RefreshCw,
  X,
  Plus,
  Download,
  Network,
  Info,
  ShieldCheck,
  HelpCircle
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
  const [saveButtonState, setSaveButtonState] = useState<"idle" | "saving" | "saved">("idle");

  // Cookie accounts state
  const [cookieAccountsList, setCookieAccountsList] = useState<CookieAccount[]>([]);
  const [activeCookieFilePath, setActiveCookieFilePath] = useState<string>("");
  const [isLoadingCookieAccounts, setIsLoadingCookieAccounts] = useState(false);

  // Verification status state: maps account_name to status object
  const [verificationStatusMap, setVerificationStatusMap] = useState<
    Record<string, { isVerifying: boolean; result?: CookieVerificationResult }>
  >({});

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
  const [isSyncingFirefox, setIsSyncingFirefox] = useState(false);
  const [firefoxSyncMessage, setFirefoxSyncMessage] = useState<string | null>(null);

  // Proxy connectivity test state
  const [proxyTestTargetUrl, setProxyTestTargetUrl] = useState("https://www.google.com");
  const [isTestingProxy, setIsTestingProxy] = useState(false);
  const [proxyTestResult, setProxyTestResult] = useState<ProxyTestResult | null>(null);

  const apiBaseUrl = props.backendApiBaseUrl || "http://localhost:8083";

  // Sync form state if props change
  useEffect(function () {
    setFormState(props.currentSettings);
  }, [props.currentSettings]);

  function handleTestProxyConnection() {
    setIsTestingProxy(true);
    setProxyTestResult(null);

    fetch(apiBaseUrl + "/api/proxy/test", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        target_url: proxyTestTargetUrl.trim() || "https://www.google.com"
      })
    })
      .then(function (response) {
        return response.json();
      })
      .then(function (data: ProxyTestResult) {
        setIsTestingProxy(false);
        setProxyTestResult(data);
      })
      .catch(function (error) {
        setIsTestingProxy(false);
        setProxyTestResult({
          success: false,
          target_url: proxyTestTargetUrl,
          used_proxy: formState.use_proxy === "true",
          error: "Network request failed: " + String(error)
        });
      });
  }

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
    if (saveButtonState === "saving") {
      return;
    }

    setSaveButtonState("saving");
    props.onSaveSettings(formState);

    // Transition from loading to checkmark saved, then back to idle
    setTimeout(function () {
      setSaveButtonState("saved");
      setSaveSuccessMessage(true);

      setTimeout(function () {
        setSaveButtonState("idle");
        setSaveSuccessMessage(false);
      }, 2000);
    }, 600);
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
    const targetAccountItem = cookieAccountsList.find(function (acc) {
      return acc.account_name === targetAccountName;
    });
    const wasActive = targetAccountItem ? targetAccountItem.is_active : false;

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
        if (wasActive) {
          const remainingAccounts = cookieAccountsList.filter(function (acc) {
            return acc.account_name !== targetAccountName;
          });
          if (remainingAccounts.length > 0) {
            const nextAccount = remainingAccounts[0];
            handleSelectActiveAccount(nextAccount.account_name);
            return;
          }
        }
        fetchCookieAccounts();
      })
      .catch(function (error) {
        console.error("Failed to delete cookie account:", error);
      });
  }

  function handleDownloadCookies(targetAccountName?: string) {
    let accountToDownload = targetAccountName;
    if (!accountToDownload) {
      // If no explicit account is specified, download the currently active/selected account
      for (let index = 0; index < cookieAccountsList.length; index++) {
        if (cookieAccountsList[index].is_active) {
          accountToDownload = cookieAccountsList[index].account_name;
          break;
        }
      }
    }

    let downloadUrl = apiBaseUrl + "/api/cookies/download";
    if (accountToDownload) {
      downloadUrl = apiBaseUrl + "/api/cookies/" + encodeURIComponent(accountToDownload) + "/download";
    }

    // Trigger browser download by creating and clicking a temporary anchor link
    const temporaryAnchorElement = document.createElement("a");
    temporaryAnchorElement.href = downloadUrl;
    temporaryAnchorElement.setAttribute("download", "");
    document.body.appendChild(temporaryAnchorElement);
    temporaryAnchorElement.click();
    document.body.removeChild(temporaryAnchorElement);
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

  // Auto-refresh cookie accounts list when "Stream X Window" tab finishes saving cookies
  useEffect(function () {
    function handleWindowMessage(event: MessageEvent) {
      if (event.origin !== window.location.origin) {
        return;
      }
      const messageData = event.data;
      if (messageData && messageData.type === "x_account_added") {
        const savedResult = messageData.result || {};
        setFirefoxSyncMessage(
          "Connected via Stream X Window! Saved " +
            (savedResult.x_cookies_count || 0) +
            " long-lived X.com cookies to " +
            (savedResult.file_name || "cookies") +
            "."
        );
        if (messageData.settings) {
          props.onSaveSettings(messageData.settings);
        }
        fetchCookieAccounts();
      }
    }

    function handleStorageUpdate(event: StorageEvent) {
      if (event.key === "x_account_last_saved_ts") {
        fetchCookieAccounts();
      }
    }

    window.addEventListener("message", handleWindowMessage);
    window.addEventListener("storage", handleStorageUpdate);
    return function () {
      window.removeEventListener("message", handleWindowMessage);
      window.removeEventListener("storage", handleStorageUpdate);
    };
  }, []);

  function handleOpenStreamXWindow() {
    const nextSuggestedName = "account_" + String(cookieAccountsList.length + 1);
    const streamTabUrl =
      window.location.origin +
      "/?x_login_account=" +
      encodeURIComponent(nextSuggestedName);
    const openedStreamTab = window.open(streamTabUrl, "_blank");
    if (!openedStreamTab) {
      setFirefoxSyncMessage(
        "Popup blocked by your browser. Please allow popups for this site and click 'Stream X Window' again."
      );
    }
  }

  function handleSyncFromOpenFirefox() {
    setIsSyncingFirefox(true);
    setFirefoxSyncMessage(null);
    const suggestedName = "firefox_account";

    fetch(apiBaseUrl + "/api/cookies/sync-firefox", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ account_name: suggestedName })
    })
      .then(function (response) {
        return response.json().then(function (body) {
          return { ok: response.ok, body: body };
        });
      })
      .then(function (outcome) {
        setIsSyncingFirefox(false);
        if (outcome.ok && outcome.body && outcome.body.result && outcome.body.result.success) {
          setFirefoxSyncMessage(
            "Fetched " +
              outcome.body.result.x_cookies_count +
              " X.com cookies from your open Firefox browser and activated " +
              outcome.body.result.file_name +
              "!"
          );
          if (outcome.body.settings) {
            props.onSaveSettings(outcome.body.settings);
          }
          fetchCookieAccounts();
        } else {
          setFirefoxSyncMessage(
            "Firefox sync note: " +
              ((outcome.body && outcome.body.detail) || "No logged-in X.com session found in Firefox yet.")
          );
        }
      })
      .catch(function (err) {
        setIsSyncingFirefox(false);
        setFirefoxSyncMessage("Firefox sync error: " + String(err));
      });
  }

  function handleInteractiveLoginSubmit(event: React.FormEvent) {
    event.preventDefault();
    const isFirefoxBrowser =
      typeof navigator !== "undefined" &&
      navigator.userAgent.toLowerCase().indexOf("firefox") !== -1;

    // Immediately open a real native X.com login tab inside the user's browser on click
    // so it ALWAYS opens visibly right next to the app tab (never hidden or blocked).
    let openedXLoginTab: Window | null = null;
    if (isFirefoxBrowser) {
      openedXLoginTab = window.open("https://x.com/i/flow/login", "_blank");
    }

    setIsLoggingInViaBrowser(true);
    setLoginFeedbackMessage(
      isFirefoxBrowser
        ? "Opened x.com in a new tab! Sign in there (or if you are already signed in on another Firefox tab, cookies will be detected automatically and the tab will close)..."
        : "Opening browser window to x.com/login... Sign in to automatically capture and save cookies."
    );

    fetch(apiBaseUrl + "/api/cookies/interactive-login", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        account_name: loginAccountNameInput.trim() || "account_2",
        timeout_seconds: 180,
        prefer_firefox_tab: isFirefoxBrowser
      })
    })
      .then(function (response) {
        return response.json().then(function (body) {
          return { ok: response.ok, body: body };
        });
      })
      .then(function (outcome) {
        const data = outcome.body;
        setIsLoggingInViaBrowser(false);
        if (outcome.ok && data && data.result && data.result.success) {
          // Automatically close the opened x.com tab once cookies are captured and saved
          try {
            if (openedXLoginTab && !openedXLoginTab.closed) {
              openedXLoginTab.close();
            }
          } catch (_closeErr) {
            // Ignore if browser prevented scripted close
          }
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
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-border pb-3">
          <div className="flex items-center gap-2">
            <Key className="w-4 h-4 text-emerald-500" />
            <div>
              <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
                X (Twitter) Session Cookies
              </h3>
              {activeCookieFilePath && (
                <span className="text-[10px] text-muted-foreground block">
                  Active session: <code className="font-mono text-emerald-600 dark:text-emerald-400 font-semibold">{activeCookieFilePath}</code>
                </span>
              )}
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={fetchCookieAccounts}
              disabled={isLoadingCookieAccounts}
              title="Refresh list"
              className="p-1.5 rounded bg-muted hover:bg-muted/80 text-muted-foreground hover:text-foreground transition-colors cursor-pointer"
            >
              <RefreshCw className={"w-3.5 h-3.5 " + (isLoadingCookieAccounts ? "animate-spin" : "")} />
            </button>

            <button
              type="button"
              onClick={function () {
                setLoginAccountNameInput("account_2");
                setLoginFeedbackMessage(null);
                setIsLoginModalOpen(true);
              }}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold transition-colors cursor-pointer shadow-xs"
              title="Open X.com login tab to sign in and automatically capture cookies"
            >
              <Plus className="w-4 h-4 stroke-[2.5]" />
              <span>Add X Account</span>
            </button>

            <button
              type="button"
              onClick={handleSyncFromOpenFirefox}
              disabled={isSyncingFirefox}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold transition-colors cursor-pointer shadow-xs disabled:opacity-50"
              title="Automatically fetch X.com cookies from your already logged-in Firefox tab"
            >
              <RefreshCw className={"w-3.5 h-3.5 " + (isSyncingFirefox ? "animate-spin" : "")} />
              <span>{isSyncingFirefox ? "Syncing..." : "Sync from Firefox"}</span>
            </button>

            <button
              type="button"
              onClick={handleOpenStreamXWindow}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-purple-600 hover:bg-purple-500 text-white text-xs font-semibold transition-colors cursor-pointer shadow-xs"
              title="Fallback: open streamed interactive X.com window or browse Linux files for cookies manually"
            >
              <Globe className="w-3.5 h-3.5" />
              <span>Stream X Window</span>
            </button>

            <button
              type="button"
              onClick={function () {
                setImportAccountNameInput("");
                setImportJsonContentInput("");
                setImportFeedbackMessage(null);
                setIsImportModalOpen(true);
              }}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-muted hover:bg-muted/80 border border-border text-xs font-semibold text-foreground transition-colors cursor-pointer"
            >
              <Upload className="w-3.5 h-3.5" />
              <span>Import JSON</span>
            </button>

            <button
              type="button"
              onClick={function () {
                handleDownloadCookies();
              }}
              disabled={cookieAccountsList.length === 0}
              className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-muted hover:bg-muted/80 border border-border text-xs font-semibold text-foreground transition-colors cursor-pointer disabled:opacity-50 disabled:cursor-not-allowed"
              title="Download cookies and backup files (.json & .bak) as a ZIP for the selected account"
            >
              <Download className="w-3.5 h-3.5" />
              <span>Download Cookies</span>
            </button>
          </div>
        </div>

        {firefoxSyncMessage && (
          <div className="p-2.5 rounded-md bg-muted/60 border border-border text-xs font-medium text-foreground flex items-center justify-between gap-2">
            <span>{firefoxSyncMessage}</span>
            <button
              type="button"
              onClick={function () {
                setFirefoxSyncMessage(null);
              }}
              className="p-0.5 text-muted-foreground hover:text-foreground cursor-pointer"
            >
              <X className="w-3.5 h-3.5" />
            </button>
          </div>
        )}

        {/* Available Accounts List */}
        <div className="space-y-2">
          {cookieAccountsList.length === 0 ? (
            <div className="p-4 rounded-lg bg-muted/30 border border-dashed border-border text-center space-y-2">
              <Shield className="w-6 h-6 mx-auto text-muted-foreground/60" />
              <p className="text-xs font-medium text-foreground">No cookie profiles found in cookies/</p>
              <p className="text-[11px] text-muted-foreground max-w-md mx-auto">
                Use <strong>"Add X Account"</strong> or <strong>"Import JSON"</strong> to add an authenticated X account.
              </p>
            </div>
          ) : (
            <div className="space-y-2.5">
              {cookieAccountsList.map(function (accountItem) {
                const isThisAccountActive = accountItem.is_active;
                const verifyState = verificationStatusMap[accountItem.account_name];

                return (
                  <div
                    key={accountItem.account_name}
                    className={
                      "p-3.5 rounded-lg transition-all flex flex-col md:flex-row md:items-center justify-between gap-3 " +
                      (isThisAccountActive
                        ? "border-2 border-emerald-500 bg-emerald-500/10 dark:bg-emerald-950/30 shadow-xs"
                        : "border border-border bg-card hover:bg-muted/15")
                    }
                  >
                    <div className="space-y-1">
                      <div className="flex items-center gap-2">
                        <span
                          className={
                            "text-xs font-bold " +
                            (isThisAccountActive
                              ? "text-emerald-900 dark:text-emerald-300"
                              : "text-foreground")
                          }
                        >
                          {accountItem.account_name}
                        </span>

                        {isThisAccountActive && (
                          <span className="flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-bold bg-emerald-600 text-white dark:bg-emerald-500 dark:text-zinc-950 shadow-xs">
                            <Check className="w-3 h-3 stroke-[2.5]" />
                            <span>SELECTED</span>
                          </span>
                        )}

                        {accountItem.detected_account && (
                          <span className="px-2 py-0.5 rounded text-[10px] font-semibold bg-purple-500/15 text-purple-600 dark:text-purple-400 border border-purple-500/30">
                            {accountItem.detected_account}
                          </span>
                        )}

                        {accountItem.has_auth_token ? (
                          <span className="flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-emerald-500/15 text-emerald-700 dark:text-emerald-400 border border-emerald-500/30">
                            <CheckCircle2 className="w-3 h-3" />
                            <span>auth_token</span>
                          </span>
                        ) : (
                          <span className="flex items-center gap-1 px-1.5 py-0.5 rounded text-[10px] font-medium bg-amber-500/15 text-amber-600 dark:text-amber-400 border border-amber-500/30">
                            <AlertCircle className="w-3 h-3" />
                            <span>no token</span>
                          </span>
                        )}
                      </div>

                      <div className="text-[11px] text-muted-foreground flex items-center gap-2">
                        <span>{accountItem.x_cookies_count} X cookies</span>
                        <span>•</span>
                        <code className="text-[10px] font-mono text-muted-foreground">
                          {accountItem.relative_path}
                        </code>
                      </div>

                      {/* Verification feedback badge */}
                      {verifyState && verifyState.result && (
                        <div className="pt-1">
                          {verifyState.result.is_authenticated ? (
                            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-emerald-600 dark:text-emerald-400">
                              <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                              <span>
                                Authenticated
                                {verifyState.result.detected_account
                                  ? " as " + verifyState.result.detected_account
                                  : " on X.com"}
                              </span>
                            </span>
                          ) : (
                            <span className="inline-flex items-center gap-1.5 text-[11px] font-semibold text-red-500 dark:text-red-400">
                              <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                              <span>
                                Not signed in: {verifyState.result.error || "Session invalid"}
                              </span>
                            </span>
                          )}
                        </div>
                      )}
                    </div>

                    <div className="flex items-center gap-2 shrink-0">
                      {!isThisAccountActive ? (
                        <button
                          type="button"
                          onClick={function () {
                            handleSelectActiveAccount(accountItem.account_name);
                          }}
                          className="px-2.5 py-1 rounded-md bg-muted hover:bg-muted/80 text-[11px] font-semibold text-foreground border border-border transition-colors cursor-pointer"
                        >
                          Select
                        </button>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2.5 py-1 rounded-md text-[11px] font-semibold text-emerald-700 dark:text-emerald-300 bg-emerald-500/20 border border-emerald-500/40">
                          <Check className="w-3 h-3 stroke-[2.5]" />
                          <span>Active</span>
                        </span>
                      )}

                      <button
                        type="button"
                        onClick={function () {
                          handleVerifyAccount(accountItem.account_name);
                        }}
                        disabled={verifyState && verifyState.isVerifying}
                        className="flex items-center gap-1 px-2.5 py-1 rounded-md bg-muted hover:bg-muted/80 text-[11px] font-medium text-foreground border border-border transition-colors cursor-pointer"
                      >
                        <RefreshCw className={"w-3 h-3 " + (verifyState && verifyState.isVerifying ? "animate-spin" : "")} />
                        <span>{verifyState && verifyState.isVerifying ? "Checking..." : "Test Auth"}</span>
                      </button>

                      <button
                        type="button"
                        onClick={function () {
                          handleDownloadCookies(accountItem.account_name);
                        }}
                        className="p-1 rounded-md text-muted-foreground hover:text-foreground hover:bg-muted transition-colors cursor-pointer"
                        title={"Download " + accountItem.account_name + " (.json and .bak) as ZIP"}
                      >
                        <Download className="w-3.5 h-3.5" />
                      </button>

                      <button
                        type="button"
                        onClick={function () {
                          handleDeleteAccount(accountItem.account_name);
                        }}
                        className="p-1 rounded-md text-muted-foreground hover:text-red-500 hover:bg-red-500/10 transition-colors cursor-pointer"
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
                  When X is not signed in, automatically pops up an "Add Account" window on your screen to prompt for login and save your session.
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

        {/* Proxy & Geo-Unblocking Configuration Card */}
        <div className="p-5 rounded-lg bg-card border border-border space-y-4 shadow-xs">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-border pb-3">
            <div className="flex items-center gap-2">
              <Network className="w-4 h-4 text-cyan-500 dark:text-cyan-400" />
              <div>
                <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
                  Proxy Routing & Geo-Unblocking
                </h3>
                <span className="text-[10px] text-muted-foreground block">
                  Route browser scraper traffic through a local SOCKS5/HTTP proxy to unblock geo-restricted websites while preserving local LLM access.
                </span>
              </div>
            </div>

            <div className="flex items-center gap-2">
              {formState.use_proxy === "true" ? (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-bold bg-cyan-500/15 text-cyan-600 dark:text-cyan-400 border border-cyan-500/30">
                  <CheckCircle2 className="w-3 h-3 stroke-[2.5]" />
                  <span>PROXY ACTIVE</span>
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[10px] font-medium bg-muted text-muted-foreground border border-border">
                  <span>DIRECT CONNECT</span>
                </span>
              )}
            </div>
          </div>

          {/* Context & Usage Instructions Box */}
          <div className="p-4 rounded-lg bg-muted/30 border border-border space-y-3">
            <div className="flex items-start gap-2.5">
              <Info className="w-4 h-4 text-blue-500 dark:text-blue-400 shrink-0 mt-0.5" />
              <div className="space-y-2 text-xs">
                <span className="font-semibold text-foreground block">
                  How & When to Use Proxy Routing
                </span>
                <p className="text-[11px] text-muted-foreground leading-relaxed">
                  Several major Indian publications (such as <strong>Indian Express</strong>, <strong>Hindustan Times</strong>, <strong>Times of India</strong>, <strong>The Telegraph India</strong>, and <strong>Firstpost</strong>) block traffic from certain countries or cloud data centers.
                </p>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-2.5 pt-1">
                  <div className="p-2.5 rounded bg-card border border-border/70 space-y-1">
                    <span className="text-[11px] font-bold text-foreground flex items-center gap-1.5">
                      <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
                      <span>Desktop / Local PC (Cloudflare WARP Mode)</span>
                    </span>
                    <p className="text-[10px] text-muted-foreground leading-normal">
                      Turn on <strong>Cloudflare WARP in Proxy Mode</strong> (run <code className="font-mono text-foreground font-semibold">warp-cli mode proxy</code> or select <em>1.1.1.1 with WARP &gt; Mode &gt; Proxy</em>). Leave proxy server as <code className="font-mono text-cyan-600 dark:text-cyan-400 font-semibold">socks5://127.0.0.1:40000</code>. Only the browser traffic routes through the proxy, keeping your local LLM (<code className="font-mono text-foreground">10.13.11.x</code> or <code className="font-mono text-foreground">127.0.0.1</code>) 100% connected.
                    </p>
                  </div>

                  <div className="p-2.5 rounded bg-card border border-border/70 space-y-1">
                    <span className="text-[11px] font-bold text-foreground flex items-center gap-1.5">
                      <Globe className="w-3.5 h-3.5 text-blue-500" />
                      <span>Headless Cloud Server with System VPN</span>
                    </span>
                    <p className="text-[10px] text-muted-foreground leading-normal">
                      If running on a remote headless cloud server that has a system-wide VPN (e.g. WireGuard/OpenVPN) active, or is hosted in an unrestricted region, simply toggle Proxy Routing <strong>OFF</strong>. All scraper and LLM traffic will communicate directly without an intermediary SOCKS proxy.
                    </p>
                  </div>
                </div>

                <div className="p-2 rounded bg-amber-500/10 border border-amber-500/20 text-[10px] text-amber-700 dark:text-amber-300 flex items-center gap-2">
                  <HelpCircle className="w-3.5 h-3.5 shrink-0" />
                  <span>
                    <strong>Local LLM Protection:</strong> Addresses in <em>Proxy Bypass</em> (e.g. <code className="font-mono font-semibold">localhost, 127.0.0.1, 10.*, 192.168.*</code>) bypass the proxy automatically so local vLLM inference is never affected.
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Form Controls */}
          <div className="space-y-4">
            {/* Enable Proxy Toggle */}
            <div className="flex items-center justify-between p-3.5 rounded bg-muted/40 border border-border">
              <div>
                <span className="text-xs font-semibold text-foreground block">
                  Enable Proxy Routing (<code className="font-mono text-[10px]">USE_PROXY</code>)
                </span>
                <span className="text-[10px] text-muted-foreground">
                  When enabled, all HTTP requests and browser-use sessions route through the configured proxy server.
                </span>
              </div>
              <label className="relative inline-flex items-center cursor-pointer">
                <input
                  type="checkbox"
                  checked={formState.use_proxy === "true"}
                  onChange={function (e) {
                    handleFieldChange("use_proxy", e.target.checked ? "true" : "false");
                  }}
                  className="sr-only peer"
                />
                <div className="w-9 h-5 bg-muted-foreground/30 peer-focus:outline-none rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:left-[2px] after:bg-white after:border-border after:border after:rounded-full after:h-4 after:w-4 after:transition-all peer-checked:bg-cyan-600"></div>
              </label>
            </div>

            {/* Proxy Inputs Grid */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
              <div>
                <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                  Proxy Server URL (<code className="font-mono text-[10px]">PROXY_SERVER</code>)
                </label>
                <input
                  type="text"
                  value={formState.proxy_server || ""}
                  placeholder="socks5://127.0.0.1:40000"
                  onChange={function (e) {
                    handleFieldChange("proxy_server", e.target.value);
                  }}
                  className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-cyan-500 transition-colors"
                />
                <span className="text-[10px] text-muted-foreground mt-1 block">
                  Default: <code className="font-mono font-semibold">socks5://127.0.0.1:40000</code> (Cloudflare WARP proxy mode)
                </span>
              </div>

              <div>
                <label className="block text-[11px] font-medium text-muted-foreground mb-1.5">
                  Proxy Bypass Rules (<code className="font-mono text-[10px]">PROXY_BYPASS</code>)
                </label>
                <input
                  type="text"
                  value={formState.proxy_bypass || ""}
                  placeholder="localhost,127.0.0.1,10.*,192.168.*"
                  onChange={function (e) {
                    handleFieldChange("proxy_bypass", e.target.value);
                  }}
                  className="w-full px-3 py-2 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-cyan-500 transition-colors"
                />
                <span className="text-[10px] text-muted-foreground mt-1 block">
                  Comma-separated hostnames/CIDR wildcards to bypass (preserves local LLM connectivity)
                </span>
              </div>
            </div>

            {/* Test Connectivity Subsection */}
            <div className="p-3.5 rounded bg-muted/20 border border-border/80 space-y-3">
              <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                <div>
                  <span className="text-xs font-semibold text-foreground block">
                    Test Proxy Connectivity
                  </span>
                  <span className="text-[10px] text-muted-foreground">
                    Send a test HTTP GET request through the currently configured proxy server to verify connectivity and measure latency.
                  </span>
                </div>

                <button
                  type="button"
                  onClick={handleTestProxyConnection}
                  disabled={isTestingProxy}
                  className="flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-cyan-600 hover:bg-cyan-500 text-white text-xs font-semibold transition-colors cursor-pointer shrink-0 disabled:opacity-50 disabled:cursor-not-allowed shadow-xs"
                >
                  <RefreshCw className={"w-3.5 h-3.5 " + (isTestingProxy ? "animate-spin" : "")} />
                  <span>{isTestingProxy ? "Testing..." : "Test Connection"}</span>
                </button>
              </div>

              <div className="flex flex-col sm:flex-row sm:items-center gap-2">
                <input
                  type="text"
                  value={proxyTestTargetUrl}
                  onChange={function (e) {
                    setProxyTestTargetUrl(e.target.value);
                  }}
                  placeholder="https://www.google.com"
                  className="flex-1 px-3 py-1.5 rounded bg-background border border-border text-xs text-foreground font-mono outline-none focus:border-cyan-500 transition-colors"
                />
                <div className="flex items-center gap-1.5 shrink-0">
                  <button
                    type="button"
                    onClick={function () {
                      setProxyTestTargetUrl("https://indianexpress.com");
                    }}
                    className="px-2 py-1 rounded bg-muted hover:bg-muted/80 border border-border text-[10px] font-medium text-foreground transition-colors cursor-pointer"
                  >
                    Indian Express
                  </button>
                  <button
                    type="button"
                    onClick={function () {
                      setProxyTestTargetUrl("https://www.google.com");
                    }}
                    className="px-2 py-1 rounded bg-muted hover:bg-muted/80 border border-border text-[10px] font-medium text-foreground transition-colors cursor-pointer"
                  >
                    Google
                  </button>
                </div>
              </div>

              {/* Test Result Feedback */}
              {proxyTestResult && (
                <div
                  className={
                    "p-2.5 rounded border text-xs flex items-start gap-2 " +
                    (proxyTestResult.success
                      ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-800 dark:text-emerald-300"
                      : "bg-red-500/10 border-red-500/30 text-red-800 dark:text-red-300")
                  }
                >
                  {proxyTestResult.success ? (
                    <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
                  ) : (
                    <AlertCircle className="w-4 h-4 text-red-500 shrink-0 mt-0.5" />
                  )}
                  <div className="space-y-0.5 flex-1">
                    <div className="flex items-center justify-between gap-2">
                      <span className="font-semibold">
                        {proxyTestResult.success ? "Connection Succeeded" : "Connection Failed"}
                      </span>
                      {proxyTestResult.latency_ms !== undefined && (
                        <span className="font-mono text-[10px] font-bold px-1.5 py-0.5 rounded bg-background/50 border border-current">
                          {proxyTestResult.latency_ms} ms
                        </span>
                      )}
                    </div>
                    <p className="text-[11px] leading-relaxed">
                      {proxyTestResult.message || proxyTestResult.error}
                    </p>
                    <div className="text-[10px] opacity-80 pt-0.5">
                      Target: <code className="font-mono">{proxyTestResult.target_url}</code>
                      {proxyTestResult.used_proxy && proxyTestResult.proxy_server && (
                        <span> • Via Proxy: <code className="font-mono">{proxyTestResult.proxy_server}</code></span>
                      )}
                    </div>
                  </div>
                </div>
              )}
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
        <div className="flex justify-end items-center gap-3">
          {saveSuccessMessage && (
            <span className="text-xs font-medium text-emerald-600 dark:text-emerald-400 flex items-center gap-1.5 animate-in fade-in-50">
              <Check className="w-3.5 h-3.5 stroke-[2.5]" />
              <span>Configuration saved</span>
            </span>
          )}

          <button
            type="submit"
            disabled={saveButtonState === "saving"}
            className={
              "flex items-center gap-2 px-5 py-2 rounded-md text-xs font-semibold transition-all duration-200 shadow-xs cursor-pointer disabled:opacity-90 " +
              (saveButtonState === "saved"
                ? "bg-emerald-600 hover:bg-emerald-600 text-white"
                : saveButtonState === "saving"
                ? "bg-blue-600 text-white cursor-wait"
                : "bg-blue-600 hover:bg-blue-500 text-white")
            }
          >
            {saveButtonState === "saving" ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Saving...</span>
              </>
            ) : saveButtonState === "saved" ? (
              <>
                <Check className="w-4 h-4 stroke-[2.5] animate-in zoom-in-75 duration-200" />
                <span>Saved!</span>
              </>
            ) : (
              <>
                <Save className="w-4 h-4" />
                <span>Save Configuration</span>
              </>
            )}
          </button>
        </div>
      </form>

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
                <Plus className="w-4 h-4 text-blue-500 stroke-[2.5]" />
                <h4 className="text-sm font-bold text-foreground">Add X Account</h4>
              </div>
              <button
                type="button"
                onClick={function () {
                  setIsLoggingInViaBrowser(false);
                  setIsLoginModalOpen(false);
                  setLoginFeedbackMessage(null);
                }}
                className="p-1 rounded text-muted-foreground hover:text-foreground cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            <p className="text-xs text-muted-foreground leading-relaxed">
              Opens <strong>https://x.com/i/flow/login</strong> directly in a new browser tab.
              If you are already logged into X.com in another Firefox tab (or once you finish signing in), your long-lived cookies are automatically captured, saved, and the tab closes.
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
                  placeholder="e.g. account_2 or x_intel_account"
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
                    setIsLoggingInViaBrowser(false);
                    setIsLoginModalOpen(false);
                    setLoginFeedbackMessage(null);
                  }}
                  className="px-4 py-2 rounded bg-muted hover:bg-muted/80 text-xs font-medium text-foreground transition-colors cursor-pointer"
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
                      <Plus className="w-4 h-4 stroke-[2.5]" />
                      <span>Open X.com Login Tab</span>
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
