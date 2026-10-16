import { useState, useEffect } from "react";
import type { NavigationTabType, XAccountCredentials } from "../types";
import {
  LogIn,
  CheckCircle2,
  AlertCircle,
  Eye,
  EyeOff,
  ShieldCheck,
  KeyRound,
  User,
  Lock,
  RefreshCw,
  PlayCircle,
  ArrowRight,
  ExternalLink,
  Laptop,
  Check,
  X,
  LogOut
} from "lucide-react";

interface SignInPageProps {
  backendApiBaseUrl: string;
  onSelectTab: (selectedTab: NavigationTabType) => void;
}

interface TelemetryLogEntry {
  id: string;
  timestamp: string;
  phase: string;
  message: string;
}

export function SignInPage(props: SignInPageProps) {
  // Credentials input state
  const [usernameOrEmail, setUsernameOrEmail] = useState<string>("");
  const [accountPassword, setAccountPassword] = useState<string>("");
  const [totpSecretKey, setTotpSecretKey] = useState<string>("");
  const [accountProfileName, setAccountProfileName] = useState<string>("account_default");
  const [isHeadlessModeEnabled, setIsHeadlessModeEnabled] = useState<boolean>(false);

  // Click-to-reveal visibility toggles for password and 2FA secret
  const [isPasswordVisible, setIsPasswordVisible] = useState<boolean>(false);
  const [isTotpSecretVisible, setIsTotpSecretVisible] = useState<boolean>(false);
  const [isTotpSectionExpanded, setIsTotpSectionExpanded] = useState<boolean>(false);

  // Stored credentials and authentication status from backend
  const [loadedCredentials, setLoadedCredentials] = useState<XAccountCredentials | null>(null);
  const [isLoadingCredentials, setIsLoadingCredentials] = useState<boolean>(true);

  // Sign-in execution state
  const [isAgentSigningIn, setIsAgentSigningIn] = useState<boolean>(false);
  const [currentStepMessage, setCurrentStepMessage] = useState<string>("");
  const [currentStepPhase, setCurrentStepPhase] = useState<string>("");
  const [agentLogsList, setAgentLogsList] = useState<TelemetryLogEntry[]>([]);

  // Feedback notifications
  const [statusNotificationMessage, setStatusNotificationMessage] = useState<string | null>(null);
  const [isSuccessNotification, setIsSuccessNotification] = useState<boolean>(false);
  const [isVerifyingSession, setIsVerifyingSession] = useState<boolean>(false);

  // Function to show brief alert banners
  function displayFeedbackNotice(messageText: string, isSuccessful: boolean) {
    setStatusNotificationMessage(messageText);
    setIsSuccessNotification(isSuccessful);
    setTimeout(function () {
      setStatusNotificationMessage(null);
    }, 5000);
  }

  // Load existing credentials and authentication status from backend
  function fetchCurrentCredentialsAndStatus() {
    setIsLoadingCredentials(true);
    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-credentials";

    fetch(apiUrl)
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.json();
      })
      .then(function (payload) {
        if (payload && payload.credentials) {
          const credentialsData: XAccountCredentials = payload.credentials;
          setLoadedCredentials(credentialsData);
          if (credentialsData.username_or_email) {
            setUsernameOrEmail(credentialsData.username_or_email);
          }
          if (credentialsData.password) {
            setAccountPassword(credentialsData.password);
          }
          if (credentialsData.totp_secret) {
            setTotpSecretKey(credentialsData.totp_secret);
            setIsTotpSectionExpanded(true);
          }
          if (credentialsData.account_name) {
            setAccountProfileName(credentialsData.account_name);
          }
        }
        setIsLoadingCredentials(false);
      })
      .catch(function (error: Error) {
        console.error("Failed to fetch X credentials:", error);
        setIsLoadingCredentials(false);
      });
  }

  // Fetch credentials on initial mount
  useEffect(function () {
    fetchCurrentCredentialsAndStatus();
  }, [props.backendApiBaseUrl]);

  // Connect to live telemetry websocket for agent step updates
  useEffect(function () {
    const wsUrl = props.backendApiBaseUrl.replace(/^http/, "ws") + "/ws/telemetry";
    let socketInstance: WebSocket | null = null;

    try {
      socketInstance = new WebSocket(wsUrl);

      socketInstance.onmessage = function (event) {
        try {
          const parsedMessage = JSON.parse(event.data);
          if (parsedMessage.type === "x_auth_progress") {
            const timestampString = parsedMessage.timestamp || new Date().toTimeString().split(" ")[0];
            const newLogEntry: TelemetryLogEntry = {
              id: Math.random().toString(36).substring(2, 9),
              timestamp: timestampString,
              phase: parsedMessage.phase || "PROGRESS",
              message: parsedMessage.message || ""
            };
            setCurrentStepPhase(parsedMessage.phase || "");
            setCurrentStepMessage(parsedMessage.message || "");
            setAgentLogsList(function (previousLogs) {
              return [...previousLogs, newLogEntry];
            });
          } else if (parsedMessage.type === "x_auth_status") {
            if (parsedMessage.status === "authenticated") {
              setIsAgentSigningIn(false);
              displayFeedbackNotice("Successfully authenticated as " + (parsedMessage.detected_account || "X user") + "!", true);
              fetchCurrentCredentialsAndStatus();
            } else if (parsedMessage.status === "failed") {
              setIsAgentSigningIn(false);
              displayFeedbackNotice(parsedMessage.error || "Sign-in failed to reach authenticated state.", false);
            }
          }
        } catch (parseError) {
          // Ignore unparseable frames
        }
      };
    } catch (wsError) {
      console.error("WebSocket connection error on SignInPage:", wsError);
    }

    return function () {
      if (socketInstance) {
        socketInstance.close();
      }
    };
  }, [props.backendApiBaseUrl]);

  // Save credentials to backend
  function handleSaveCredentialsOnly() {
    if (!usernameOrEmail.trim() || !accountPassword.trim()) {
      displayFeedbackNotice("Please enter both your X username/email and password.", false);
      return;
    }

    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-credentials";
    const payload = {
      username_or_email: usernameOrEmail.trim(),
      password: accountPassword.trim(),
      totp_secret: totpSecretKey.trim(),
      account_name: accountProfileName.trim() || "account_default"
    };

    fetch(apiUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.json();
      })
      .then(function () {
        displayFeedbackNotice("Credentials saved securely to local disk.", true);
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        displayFeedbackNotice("Failed to save credentials: " + error.message, false);
      });
  }

  // Launch autonomous Browser Agent sign-in
  function handleStartAutonomousAgentLogin() {
    if (!usernameOrEmail.trim() || !accountPassword.trim()) {
      displayFeedbackNotice("Please enter your X username/email and password to begin sign-in.", false);
      return;
    }

    setIsAgentSigningIn(true);
    setAgentLogsList([]);
    setCurrentStepPhase("INIT");
    setCurrentStepMessage("Initializing browser environment and local LLM client...");

    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-agent-login";
    const payload = {
      username_or_email: usernameOrEmail.trim(),
      password: accountPassword.trim(),
      totp_secret: totpSecretKey.trim(),
      account_name: accountProfileName.trim() || "account_default",
      headless: isHeadlessModeEnabled
    };

    fetch(apiUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().then(function (errorBody) {
            throw new Error(errorBody.detail || "Sign-in failed with status code " + response.status);
          });
        }
        return response.json();
      })
      .then(function (responseData) {
        setIsAgentSigningIn(false);
        displayFeedbackNotice(responseData.message || "Successfully signed into X.com!", true);
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        setIsAgentSigningIn(false);
        displayFeedbackNotice(error.message || "Sign-in failed to reach an authenticated session.", false);
      });
  }

  // Re-verify existing session cookies
  function handleReVerifySession() {
    setIsVerifyingSession(true);
    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-verify";

    fetch(apiUrl, { method: "POST" })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("HTTP " + response.status);
        }
        return response.json();
      })
      .then(function (payload) {
        setIsVerifyingSession(false);
        if (payload && payload.result && payload.result.is_authenticated) {
          displayFeedbackNotice("Session verified! Active on X as " + (payload.result.detected_handle || "user") + ".", true);
        } else {
          displayFeedbackNotice("Session is expired or cookies are invalid. Please run Sign-In again.", false);
        }
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        setIsVerifyingSession(false);
        displayFeedbackNotice("Verification error: " + error.message, false);
      });
  }

  // Sign out / clear session
  function handleSignOut() {
    if (!confirm("Are you sure you want to sign out and clear your active authentication session?")) {
      return;
    }

    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-signout";
    fetch(apiUrl, { method: "POST" })
      .then(function () {
        displayFeedbackNotice("Signed out successfully. Authentication state cleared.", true);
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        displayFeedbackNotice("Failed to sign out: " + error.message, false);
      });
  }

  const isAuthenticated = loadedCredentials !== null && loadedCredentials.is_authenticated === true;
  const detectedHandle = loadedCredentials?.detected_handle || "";
  const detectedDisplayName = loadedCredentials?.detected_display_name || "";
  const lastVerifiedAt = loadedCredentials?.last_verified_at || "";
  const activeCookieFilePath = loadedCredentials?.active_cookie_file || "";

  // Render log elements using procedural for loop for junior developer readability
  const renderedLogEntries = [];
  for (let logIndex = 0; logIndex < agentLogsList.length; logIndex++) {
    const logItem = agentLogsList[logIndex];
    const isSuccess = logItem.phase === "SUCCESS";
    const isError = logItem.phase === "ERROR" || logItem.phase === "FATAL_ERROR";

    renderedLogEntries.push(
      <div
        key={logItem.id}
        className={
          "font-mono text-xs py-1 px-2.5 rounded border " +
          (isSuccess
            ? "bg-emerald-500/10 border-emerald-500/25 text-emerald-400"
            : isError
            ? "bg-rose-500/10 border-rose-500/25 text-rose-400"
            : "bg-muted/40 border-border/40 text-muted-foreground")
        }
      >
        <span className="text-[10px] text-zinc-500 mr-2">[{logItem.timestamp}]</span>
        <span className="font-semibold mr-1.5 uppercase tracking-wider text-[10px]">[{logItem.phase}]</span>
        <span>{logItem.message}</span>
      </div>
    );
  }

  return (
    <div className="space-y-6 max-w-4xl pb-12">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3 pb-4 border-b border-border/80">
        <div>
          <h2 className="text-xl font-bold tracking-tight text-foreground flex items-center gap-2.5">
            <div className="p-1.5 rounded-lg bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
              <LogIn className="w-5 h-5" />
            </div>
            <span>X (Twitter) Autonomous Sign-In</span>
          </h2>
          <p className="text-xs text-muted-foreground mt-1">
            Store your account credentials so Browser-Use can log in autonomously, persist cookies, and unlock tweet timelines for the pipeline.
          </p>
        </div>

        {/* Action Button to Pipeline if already signed in */}
        {isAuthenticated ? (
          <button
            onClick={function () {
              props.onSelectTab("pipeline");
            }}
            className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white shadow-xs transition-colors cursor-pointer shrink-0"
          >
            <span>Continue to Run Pipeline</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        ) : null}
      </div>

      {/* Floating Status Notification Banner */}
      {statusNotificationMessage ? (
        <div
          className={
            "p-3 rounded-lg border text-xs flex items-center justify-between gap-3 animate-in fade-in-50 duration-150 " +
            (isSuccessNotification
              ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-600 dark:text-emerald-400"
              : "bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-400")
          }
        >
          <div className="flex items-center gap-2">
            {isSuccessNotification ? (
              <CheckCircle2 className="w-4 h-4 shrink-0 text-emerald-500" />
            ) : (
              <AlertCircle className="w-4 h-4 shrink-0 text-rose-500" />
            )}
            <span className="font-medium">{statusNotificationMessage}</span>
          </div>
          <button
            onClick={function () {
              setStatusNotificationMessage(null);
            }}
            className="hover:opacity-75 cursor-pointer"
          >
            <X className="w-3.5 h-3.5" />
          </button>
        </div>
      ) : null}

      {/* Authentication Status Card */}
      <div
        className={
          "p-5 rounded-xl border relative overflow-hidden transition-all " +
          (isAuthenticated
            ? "bg-emerald-500/[0.04] border-emerald-500/30 shadow-sm shadow-emerald-500/5"
            : "bg-card border-border")
        }
      >
        <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
          <div className="space-y-1.5">
            <div className="flex items-center gap-2.5 flex-wrap">
              <span className="text-xs font-bold text-foreground">Current Account Status</span>
              {isLoadingCredentials ? (
                <span className="inline-flex items-center gap-1 text-[11px] font-medium text-muted-foreground bg-muted px-2 py-0.5 rounded-full">
                  <RefreshCw className="w-3 h-3 animate-spin text-muted-foreground" />
                  Checking Status...
                </span>
              ) : isAuthenticated ? (
                <span className="inline-flex items-center gap-1 text-[11px] font-bold uppercase tracking-wider text-emerald-700 dark:text-emerald-300 bg-emerald-500/15 border border-emerald-500/30 px-2.5 py-0.5 rounded-full shadow-xs">
                  <CheckCircle2 className="w-3 h-3 text-emerald-600 dark:text-emerald-400" />
                  Successfully Signed In
                </span>
              ) : (
                <span className="inline-flex items-center gap-1 text-[11px] font-semibold uppercase tracking-wider text-amber-700 dark:text-amber-300 bg-amber-500/15 border border-amber-500/30 px-2 py-0.5 rounded-full">
                  <AlertCircle className="w-3 h-3 text-amber-600 dark:text-amber-400" />
                  Not Authenticated
                </span>
              )}
            </div>

            {isAuthenticated ? (
              <div className="pt-1 text-xs space-y-1">
                <div className="flex items-center gap-2 text-foreground font-semibold">
                  <User className="w-3.5 h-3.5 text-emerald-600 dark:text-emerald-400 shrink-0" />
                  <span>{detectedHandle || usernameOrEmail}</span>
                  {detectedDisplayName && detectedDisplayName !== detectedHandle ? (
                    <span className="text-muted-foreground font-normal">({detectedDisplayName})</span>
                  ) : null}
                </div>
                {activeCookieFilePath ? (
                  <p className="text-[11px] text-muted-foreground font-mono truncate">
                    Storage State: {activeCookieFilePath}
                  </p>
                ) : null}
                {lastVerifiedAt ? (
                  <p className="text-[11px] text-muted-foreground">
                    Last Verified: {new Date(lastVerifiedAt).toLocaleString()}
                  </p>
                ) : null}
              </div>
            ) : (
              <p className="text-xs text-muted-foreground max-w-lg">
                No active X.com session detected. Fill in your credentials below and click <strong>"Sign In with Browser Agent"</strong> to authenticate automatically.
              </p>
            )}
          </div>

          {/* Action buttons on status card */}
          {isAuthenticated ? (
            <div className="flex items-center gap-2 flex-wrap self-start sm:self-center">
              <button
                onClick={handleReVerifySession}
                disabled={isVerifyingSession}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md text-xs font-semibold bg-muted hover:bg-muted/80 text-foreground border border-border/80 transition-colors cursor-pointer"
                title="Verify if current session cookies are still valid"
              >
                <RefreshCw className={"w-3 h-3 " + (isVerifyingSession ? "animate-spin" : "")} />
                <span>{isVerifyingSession ? "Verifying..." : "Verify Session"}</span>
              </button>

              <button
                onClick={handleSignOut}
                className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs text-muted-foreground hover:text-rose-500 hover:bg-muted transition-colors cursor-pointer"
                title="Clear active session state"
              >
                <LogOut className="w-3 h-3" />
                <span>Sign Out</span>
              </button>
            </div>
          ) : null}
        </div>
      </div>

      {/* Credentials Input Form */}
      <div className="p-5 rounded-xl bg-card border border-border space-y-4 shadow-2xs">
        <div className="pb-3 border-b border-border/60 flex items-center justify-between">
          <div className="flex items-center gap-2">
            <KeyRound className="w-4 h-4 text-blue-500" />
            <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
              Account Credentials
            </h3>
          </div>
          <span className="text-[11px] text-muted-foreground flex items-center gap-1">
            <ShieldCheck className="w-3.5 h-3.5 text-emerald-500" />
            <span>Encrypted with browser-use sensitive_data</span>
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {/* Username or Email Input */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-foreground flex items-center gap-1.5">
              <User className="w-3 h-3 text-muted-foreground" />
              <span>Username, Phone, or Email</span>
            </label>
            <input
              type="text"
              placeholder="e.g. your_x_handle or name@email.com"
              value={usernameOrEmail}
              onChange={function (event) {
                setUsernameOrEmail(event.target.value);
              }}
              className="w-full px-3 py-2 rounded-lg bg-muted/40 border border-border/80 text-xs text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 transition-colors"
            />
          </div>

          {/* Password Input with Click-to-Reveal */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-foreground flex items-center justify-between">
              <span className="flex items-center gap-1.5">
                <Lock className="w-3 h-3 text-muted-foreground" />
                <span>Password</span>
              </span>
              <button
                type="button"
                onClick={function () {
                  setIsPasswordVisible(!isPasswordVisible);
                }}
                className="text-[11px] text-muted-foreground hover:text-foreground inline-flex items-center gap-1 cursor-pointer select-none"
                title={isPasswordVisible ? "Hide password" : "Show password"}
              >
                {isPasswordVisible ? (
                  <>
                    <EyeOff className="w-3 h-3 text-blue-500" />
                    <span>Hide</span>
                  </>
                ) : (
                  <>
                    <Eye className="w-3 h-3" />
                    <span>Click to reveal</span>
                  </>
                )}
              </button>
            </label>
            <div className="relative">
              <input
                type={isPasswordVisible ? "text" : "password"}
                placeholder="••••••••••••"
                value={accountPassword}
                onChange={function (event) {
                  setAccountPassword(event.target.value);
                }}
                className="w-full pl-3 pr-10 py-2 rounded-lg bg-muted/40 border border-border/80 text-xs text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 transition-colors font-mono"
              />
              <button
                type="button"
                onClick={function () {
                  setIsPasswordVisible(!isPasswordVisible);
                }}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground cursor-pointer"
                title={isPasswordVisible ? "Hide password" : "Reveal password"}
              >
                {isPasswordVisible ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>
        </div>

        {/* Optional 2FA TOTP Authenticator Key (Collapsible) */}
        <div className="pt-2 border-t border-border/40 space-y-2.5">
          <button
            type="button"
            onClick={function () {
              setIsTotpSectionExpanded(!isTotpSectionExpanded);
            }}
            className="flex items-center justify-between w-full text-left text-xs font-semibold text-muted-foreground hover:text-foreground cursor-pointer select-none"
          >
            <span className="flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-blue-500" />
              <span>Two-Factor Authentication (2FA) TOTP Key (Optional)</span>
            </span>
            <span className="text-[11px] text-blue-500">
              {isTotpSectionExpanded ? "Collapse ▲" : "Configure 2FA ▼"}
            </span>
          </button>

          {isTotpSectionExpanded ? (
            <div className="p-3.5 rounded-lg bg-muted/20 border border-border/60 space-y-2">
              <div className="flex items-center justify-between">
                <label className="text-[11px] font-semibold text-foreground">
                  TOTP Secret Key (from Authenticator app setup)
                </label>
                <button
                  type="button"
                  onClick={function () {
                    setIsTotpSecretVisible(!isTotpSecretVisible);
                  }}
                  className="text-[10px] text-muted-foreground hover:text-foreground inline-flex items-center gap-1 cursor-pointer select-none"
                >
                  {isTotpSecretVisible ? <EyeOff className="w-3 h-3" /> : <Eye className="w-3 h-3" />}
                  <span>{isTotpSecretVisible ? "Hide" : "Reveal"}</span>
                </button>
              </div>

              <div className="relative">
                <input
                  type={isTotpSecretVisible ? "text" : "password"}
                  placeholder="e.g. JBSWY3DPEHPK3PXP"
                  value={totpSecretKey}
                  onChange={function (event) {
                    setTotpSecretKey(event.target.value);
                  }}
                  className="w-full px-3 py-1.5 rounded-md bg-card border border-border/80 text-xs font-mono text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 transition-colors"
                />
              </div>
              <p className="text-[11px] text-muted-foreground leading-relaxed">
                If your X account has an Authenticator app enabled, paste your 2FA secret key here. Browser-Use passes this via the <code className="text-blue-500 font-mono">bu_2fa_code</code> placeholder and automatically calculates fresh 6-digit verification codes at login.
              </p>
            </div>
          ) : null}
        </div>

        {/* Execution Mode Settings */}
        <div className="pt-2 border-t border-border/40 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-3">
            <label className="inline-flex items-center gap-2 cursor-pointer select-none text-xs text-foreground">
              <input
                type="checkbox"
                checked={!isHeadlessModeEnabled}
                onChange={function (event) {
                  setIsHeadlessModeEnabled(!event.target.checked);
                }}
                className="w-3.5 h-3.5 rounded accent-blue-600"
              />
              <span className="flex items-center gap-1 font-medium">
                <Laptop className="w-3 h-3 text-muted-foreground" />
                <span>Visible Chrome Window (watch agent type & log in live)</span>
              </span>
            </label>
          </div>

          <div className="flex items-center gap-2 text-xs">
            <span className="text-muted-foreground">Cookie Profile:</span>
            <input
              type="text"
              value={accountProfileName}
              onChange={function (event) {
                setAccountProfileName(event.target.value);
              }}
              className="w-36 px-2 py-1 rounded bg-muted/40 border border-border/80 text-xs font-mono text-foreground outline-none"
              placeholder="account_default"
            />
          </div>
        </div>

        {/* Form Action Buttons */}
        <div className="pt-3 border-t border-border/60 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-3">
          <button
            type="button"
            onClick={handleSaveCredentialsOnly}
            className="inline-flex items-center justify-center gap-1.5 px-3.5 py-2 rounded-lg text-xs font-semibold bg-muted hover:bg-muted/80 text-foreground border border-border/80 transition-colors cursor-pointer"
          >
            <Check className="w-3.5 h-3.5" />
            <span>Save Credentials Only</span>
          </button>

          <button
            type="button"
            onClick={handleStartAutonomousAgentLogin}
            disabled={isAgentSigningIn}
            className={
              "inline-flex items-center justify-center gap-2 px-5 py-2 rounded-lg text-xs font-bold text-white shadow-sm transition-all cursor-pointer " +
              (isAgentSigningIn
                ? "bg-blue-600/70 cursor-not-allowed"
                : "bg-blue-600 hover:bg-blue-500 shadow-blue-500/20")
            }
          >
            {isAgentSigningIn ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Agent Signing In...</span>
              </>
            ) : (
              <>
                <PlayCircle className="w-4 h-4" />
                <span>Sign In with Browser Agent</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Live Agent Telemetry & Log Terminal */}
      {isAgentSigningIn || agentLogsList.length > 0 ? (
        <div className="p-4 rounded-xl bg-card border border-border space-y-3 shadow-sm animate-in fade-in-50 duration-200">
          <div className="flex items-center justify-between pb-2 border-b border-border/60">
            <div className="flex items-center gap-2">
              <span className="relative flex h-2 w-2">
                {isAgentSigningIn ? (
                  <>
                    <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-blue-400 opacity-75"></span>
                    <span className="relative inline-flex rounded-full h-2 w-2 bg-blue-500"></span>
                  </>
                ) : (
                  <span className="relative inline-flex rounded-full h-2 w-2 bg-zinc-500"></span>
                )}
              </span>
              <h4 className="text-xs font-bold text-foreground uppercase tracking-wider">
                Live Agent Execution Telemetry
              </h4>
            </div>

            {currentStepPhase ? (
              <span className="text-[10px] font-mono font-semibold px-2 py-0.5 rounded bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20">
                {currentStepPhase}
              </span>
            ) : null}
          </div>

          {currentStepMessage ? (
            <div className="p-2.5 rounded-lg bg-blue-500/10 border border-blue-500/20 text-xs text-blue-600 dark:text-blue-300 font-medium">
              {currentStepMessage}
            </div>
          ) : null}

          <div className="max-h-56 overflow-y-auto space-y-1 pr-1 bg-black/10 dark:bg-black/30 p-2.5 rounded-lg border border-border/40">
            {renderedLogEntries.length === 0 ? (
              <p className="text-xs text-muted-foreground font-mono">Waiting for agent output...</p>
            ) : (
              renderedLogEntries
            )}
          </div>
        </div>
      ) : null}

      {/* Manual Login Reference Card */}
      <div className="p-4 rounded-xl bg-muted/20 border border-border/60 flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-muted-foreground">
        <div>
          <span className="font-semibold text-foreground">Prefer to log in manually yourself?</span>
          <p className="text-[11px] mt-0.5">
            The manual <strong>"Add X Account"</strong> interactive browser login remains completely separate and available in Settings.
          </p>
        </div>
        <button
          onClick={function () {
            props.onSelectTab("settings");
          }}
          className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-md bg-muted hover:bg-muted/80 text-foreground border border-border text-xs font-medium transition-colors cursor-pointer shrink-0"
        >
          <span>Open Settings</span>
          <ExternalLink className="w-3 h-3" />
        </button>
      </div>
    </div>
  );
}
