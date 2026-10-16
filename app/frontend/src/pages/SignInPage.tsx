import { useState, useEffect } from "react";
import type { NavigationTabType, XAccountCredentials } from "../types";
import {
  LogIn,
  CheckCircle2,
  AlertCircle,
  Eye,
  EyeOff,
  User,
  RefreshCw,
  PlayCircle,
  ArrowRight,
  Check,
  X,
  LogOut,
  KeyRound,
  Shield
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
  // Input fields
  const [usernameOrEmail, setUsernameOrEmail] = useState<string>("");
  const [accountPassword, setAccountPassword] = useState<string>("");
  const [totpSecretKey, setTotpSecretKey] = useState<string>("");
  const [showBrowserWindow, setShowBrowserWindow] = useState<boolean>(true);

  // Click to reveal toggles
  const [isPasswordVisible, setIsPasswordVisible] = useState<boolean>(false);
  const [isTotpSecretVisible, setIsTotpSecretVisible] = useState<boolean>(false);
  const [isTotpExpanded, setIsTotpExpanded] = useState<boolean>(false);

  // Backend state
  const [loadedCredentials, setLoadedCredentials] = useState<XAccountCredentials | null>(null);
  const [isLoadingCredentials, setIsLoadingCredentials] = useState<boolean>(true);

  // Agent execution state
  const [isAgentSigningIn, setIsAgentSigningIn] = useState<boolean>(false);
  const [currentStepMessage, setCurrentStepMessage] = useState<string>("");
  const [agentLogsList, setAgentLogsList] = useState<TelemetryLogEntry[]>([]);

  // Feedback banner
  const [statusNotificationMessage, setStatusNotificationMessage] = useState<string | null>(null);
  const [isSuccessNotification, setIsSuccessNotification] = useState<boolean>(false);
  const [isVerifyingSession, setIsVerifyingSession] = useState<boolean>(false);

  function displayFeedbackNotice(messageText: string, isSuccessful: boolean) {
    setStatusNotificationMessage(messageText);
    setIsSuccessNotification(isSuccessful);
    setTimeout(function () {
      setStatusNotificationMessage(null);
    }, 5000);
  }

  // Load saved credentials and status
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
            setIsTotpExpanded(true);
          }
        }
        setIsLoadingCredentials(false);
      })
      .catch(function () {
        setIsLoadingCredentials(false);
      });
  }

  useEffect(function () {
    fetchCurrentCredentialsAndStatus();
  }, [props.backendApiBaseUrl]);

  // Connect to pipeline WebSocket for live progress
  useEffect(function () {
    const wsUrl = props.backendApiBaseUrl.replace(/^http/, "ws") + "/ws/pipeline";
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
              phase: parsedMessage.phase || "STEP",
              message: parsedMessage.message || ""
            };
            setCurrentStepMessage(parsedMessage.message || "");
            setAgentLogsList(function (previousLogs) {
              return [...previousLogs, newLogEntry];
            });
          } else if (parsedMessage.type === "x_auth_status") {
            if (parsedMessage.status === "authenticated") {
              setIsAgentSigningIn(false);
              displayFeedbackNotice("Signed in as " + (parsedMessage.detected_account || "user") + "!", true);
              fetchCurrentCredentialsAndStatus();
            } else if (parsedMessage.status === "failed") {
              setIsAgentSigningIn(false);
              displayFeedbackNotice(parsedMessage.error || "Sign-in could not be completed.", false);
            }
          }
        } catch {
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

  // Save credentials without opening browser
  function handleSaveCredentialsOnly() {
    if (!usernameOrEmail.trim() || !accountPassword.trim()) {
      displayFeedbackNotice("Please enter your username and password.", false);
      return;
    }

    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-credentials";
    const payload = {
      username_or_email: usernameOrEmail.trim(),
      password: accountPassword.trim(),
      totp_secret: totpSecretKey.trim(),
      account_name: "account_default"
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
        displayFeedbackNotice("Credentials saved.", true);
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        displayFeedbackNotice("Failed to save: " + error.message, false);
      });
  }

  // Start autonomous login
  function handleStartAutonomousAgentLogin() {
    if (!usernameOrEmail.trim() || !accountPassword.trim()) {
      displayFeedbackNotice("Please enter your username and password.", false);
      return;
    }

    setIsAgentSigningIn(true);
    setAgentLogsList([]);
    setCurrentStepMessage("Starting browser agent...");

    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-agent-login";
    const payload = {
      username_or_email: usernameOrEmail.trim(),
      password: accountPassword.trim(),
      totp_secret: totpSecretKey.trim(),
      account_name: "account_default",
      headless: !showBrowserWindow
    };

    fetch(apiUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload)
    })
      .then(function (response) {
        if (!response.ok) {
          return response.json().then(function (errorBody) {
            throw new Error(errorBody.detail || "Sign-in failed with status " + response.status);
          });
        }
        return response.json();
      })
      .then(function (responseData) {
        setIsAgentSigningIn(false);
        displayFeedbackNotice(responseData.message || "Signed in successfully!", true);
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        setIsAgentSigningIn(false);
        displayFeedbackNotice(error.message || "Sign-in failed.", false);
      });
  }

  // Verify existing cookies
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
          displayFeedbackNotice("Session is valid (@" + (payload.result.detected_handle || "user") + ")", true);
        } else {
          displayFeedbackNotice("Session expired. Please sign in again.", false);
        }
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        setIsVerifyingSession(false);
        displayFeedbackNotice("Verification error: " + error.message, false);
      });
  }

  // Sign out / clear cookies
  function handleSignOut() {
    if (!confirm("Sign out and clear saved session cookies?")) {
      return;
    }

    const apiUrl = props.backendApiBaseUrl + "/api/auth/x-signout";
    fetch(apiUrl, { method: "POST" })
      .then(function () {
        displayFeedbackNotice("Signed out.", true);
        fetchCurrentCredentialsAndStatus();
      })
      .catch(function (error: Error) {
        displayFeedbackNotice("Sign-out failed: " + error.message, false);
      });
  }

  const isAuthenticated = loadedCredentials !== null && loadedCredentials.is_authenticated === true;
  const detectedHandle = loadedCredentials?.detected_handle || "";

  // Procedural loop for logs
  const renderedLogEntries = [];
  for (let logIndex = 0; logIndex < agentLogsList.length; logIndex++) {
    const logItem = agentLogsList[logIndex];
    const isSuccess = logItem.phase === "SUCCESS";
    const isError = logItem.phase === "ERROR" || logItem.phase === "FATAL_ERROR";

    renderedLogEntries.push(
      <div
        key={logItem.id}
        className={
          "font-mono text-xs py-1 px-2 rounded " +
          (isSuccess
            ? "text-emerald-500 font-semibold"
            : isError
            ? "text-rose-400 font-semibold"
            : "text-muted-foreground")
        }
      >
        <span className="text-[10px] text-zinc-500 mr-2">[{logItem.timestamp}]</span>
        <span>{logItem.message}</span>
      </div>
    );
  }

  return (
    <div className="space-y-5 max-w-2xl pb-10">
      {/* Clean Header */}
      <div className="flex items-center justify-between pb-3 border-b border-border">
        <h2 className="text-lg font-bold text-foreground flex items-center gap-2">
          <LogIn className="w-5 h-5 text-blue-500" />
          <span>Sign In to X</span>
        </h2>

        {isAuthenticated ? (
          <button
            onClick={function () {
              props.onSelectTab("pipeline");
            }}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-semibold bg-emerald-600 hover:bg-emerald-500 text-white cursor-pointer transition-colors"
          >
            <span>Run Pipeline</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </button>
        ) : null}
      </div>

      {/* Status Notice Banner */}
      {statusNotificationMessage ? (
        <div
          className={
            "p-3 rounded-lg border text-xs flex items-center justify-between gap-3 " +
            (isSuccessNotification
              ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-600 dark:text-emerald-400"
              : "bg-rose-500/10 border-rose-500/30 text-rose-600 dark:text-rose-400")
          }
        >
          <div className="flex items-center gap-2">
            {isSuccessNotification ? (
              <CheckCircle2 className="w-4 h-4 shrink-0" />
            ) : (
              <AlertCircle className="w-4 h-4 shrink-0" />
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

      {/* Account Status Card */}
      <div
        className={
          "p-4 rounded-xl border flex items-center justify-between gap-4 " +
          (isAuthenticated
            ? "bg-emerald-500/[0.04] border-emerald-500/30"
            : "bg-card border-border")
        }
      >
        <div className="flex items-center gap-3">
          <div
            className={
              "w-9 h-9 rounded-full flex items-center justify-center shrink-0 " +
              (isAuthenticated
                ? "bg-emerald-500/15 text-emerald-500"
                : "bg-muted text-muted-foreground")
            }
          >
            <User className="w-4 h-4" />
          </div>

          <div>
            <div className="flex items-center gap-2">
              <span className="text-sm font-semibold text-foreground">
                {isAuthenticated
                  ? detectedHandle
                    ? "@" + detectedHandle.replace(/^@/, "")
                    : usernameOrEmail || "Authenticated Account"
                  : "Not Signed In"}
              </span>

              {isLoadingCredentials ? (
                <RefreshCw className="w-3 h-3 animate-spin text-muted-foreground" />
              ) : isAuthenticated ? (
                <span className="inline-flex items-center gap-1 text-[10px] font-bold uppercase tracking-wider text-emerald-600 dark:text-emerald-400 bg-emerald-500/15 border border-emerald-500/30 px-2 py-0.5 rounded-full">
                  <CheckCircle2 className="w-3 h-3" />
                  Signed In
                </span>
              ) : null}
            </div>
          </div>
        </div>

        {isAuthenticated ? (
          <div className="flex items-center gap-2">
            <button
              onClick={handleReVerifySession}
              disabled={isVerifyingSession}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs font-medium bg-muted hover:bg-muted/80 text-foreground border border-border cursor-pointer transition-colors"
              title="Verify session"
            >
              <RefreshCw className={"w-3 h-3 " + (isVerifyingSession ? "animate-spin" : "")} />
              <span>Verify</span>
            </button>

            <button
              onClick={handleSignOut}
              className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-md text-xs font-medium text-muted-foreground hover:text-rose-500 hover:bg-muted cursor-pointer transition-colors"
              title="Sign Out"
            >
              <LogOut className="w-3 h-3" />
              <span>Sign Out</span>
            </button>
          </div>
        ) : null}
      </div>

      {/* Credentials Form */}
      <div className="p-5 rounded-xl bg-card border border-border space-y-4">
        <div className="flex items-center gap-2 pb-2 border-b border-border/60">
          <KeyRound className="w-4 h-4 text-blue-500" />
          <h3 className="text-xs font-bold text-foreground uppercase tracking-wider">
            Account Credentials
          </h3>
        </div>

        <div className="space-y-3.5">
          {/* Username */}
          <div className="space-y-1">
            <label className="text-xs font-medium text-foreground">
              Username, phone, or email
            </label>
            <input
              type="text"
              placeholder="Username or email"
              value={usernameOrEmail}
              onChange={function (event) {
                setUsernameOrEmail(event.target.value);
              }}
              className="w-full px-3 py-2 rounded-lg bg-muted/40 border border-border text-xs text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 transition-colors"
            />
          </div>

          {/* Password with Click to Reveal */}
          <div className="space-y-1">
            <div className="flex items-center justify-between">
              <label className="text-xs font-medium text-foreground">Password</label>
              <button
                type="button"
                onClick={function () {
                  setIsPasswordVisible(!isPasswordVisible);
                }}
                className="text-[11px] text-muted-foreground hover:text-foreground inline-flex items-center gap-1 cursor-pointer select-none"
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
            </div>
            <div className="relative">
              <input
                type={isPasswordVisible ? "text" : "password"}
                placeholder="••••••••••••"
                value={accountPassword}
                onChange={function (event) {
                  setAccountPassword(event.target.value);
                }}
                className="w-full pl-3 pr-10 py-2 rounded-lg bg-muted/40 border border-border text-xs font-mono text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 transition-colors"
              />
              <button
                type="button"
                onClick={function () {
                  setIsPasswordVisible(!isPasswordVisible);
                }}
                className="absolute right-2.5 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground cursor-pointer"
              >
                {isPasswordVisible ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
              </button>
            </div>
          </div>

          {/* Optional 2FA Secret Key */}
          <div className="pt-1">
            <button
              type="button"
              onClick={function () {
                setIsTotpExpanded(!isTotpExpanded);
              }}
              className="text-xs font-medium text-blue-500 hover:text-blue-400 inline-flex items-center gap-1 cursor-pointer select-none"
            >
              <Shield className="w-3 h-3" />
              <span>{isTotpExpanded ? "− Remove 2FA key" : "+ Add 2FA authenticator key (optional)"}</span>
            </button>

            {isTotpExpanded ? (
              <div className="mt-2 space-y-1">
                <div className="flex items-center justify-between">
                  <label className="text-[11px] text-muted-foreground">
                    TOTP Secret Key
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
                <input
                  type={isTotpSecretVisible ? "text" : "password"}
                  placeholder="e.g. JBSWY3DPEHPK3PXP"
                  value={totpSecretKey}
                  onChange={function (event) {
                    setTotpSecretKey(event.target.value);
                  }}
                  className="w-full px-3 py-1.5 rounded-lg bg-muted/40 border border-border text-xs font-mono text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 transition-colors"
                />
              </div>
            ) : null}
          </div>

          {/* Execution Option */}
          <div className="pt-2">
            <label className="inline-flex items-center gap-2 cursor-pointer select-none text-xs text-foreground">
              <input
                type="checkbox"
                checked={showBrowserWindow}
                onChange={function (event) {
                  setShowBrowserWindow(event.target.checked);
                }}
                className="w-3.5 h-3.5 rounded accent-blue-600"
              />
              <span>Open visible browser window</span>
            </label>
          </div>
        </div>

        {/* Buttons */}
        <div className="pt-3 border-t border-border flex items-center justify-between gap-3">
          <button
            type="button"
            onClick={handleSaveCredentialsOnly}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg text-xs font-medium bg-muted hover:bg-muted/80 text-foreground border border-border cursor-pointer transition-colors"
          >
            <Check className="w-3.5 h-3.5" />
            <span>Save Credentials</span>
          </button>

          <button
            type="button"
            onClick={handleStartAutonomousAgentLogin}
            disabled={isAgentSigningIn}
            className={
              "inline-flex items-center gap-2 px-4 py-2 rounded-lg text-xs font-bold text-white shadow-xs cursor-pointer transition-colors " +
              (isAgentSigningIn
                ? "bg-blue-600/70 cursor-not-allowed"
                : "bg-blue-600 hover:bg-blue-500")
            }
          >
            {isAgentSigningIn ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                <span>Signing In...</span>
              </>
            ) : (
              <>
                <PlayCircle className="w-3.5 h-3.5" />
                <span>Sign In with Browser Agent</span>
              </>
            )}
          </button>
        </div>
      </div>

      {/* Progress & Log Console (Only visible when signing in or logs exist) */}
      {isAgentSigningIn || agentLogsList.length > 0 ? (
        <div className="p-3.5 rounded-xl bg-card border border-border space-y-2.5 animate-in fade-in-50 duration-150">
          <div className="flex items-center justify-between">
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
              <span className="text-xs font-semibold text-foreground">
                {isAgentSigningIn ? "Agent Progress" : "Recent Log"}
              </span>
            </div>

            {currentStepMessage ? (
              <span className="text-xs text-blue-500 font-medium truncate max-w-xs">
                {currentStepMessage}
              </span>
            ) : null}
          </div>

          <div className="max-h-48 overflow-y-auto space-y-1 p-2 rounded-lg bg-black/5 dark:bg-black/30 border border-border/40 font-mono text-xs">
            {renderedLogEntries.length === 0 ? (
              <p className="text-zinc-500">Waiting for agent steps...</p>
            ) : (
              renderedLogEntries
            )}
          </div>
        </div>
      ) : null}
    </div>
  );
}
