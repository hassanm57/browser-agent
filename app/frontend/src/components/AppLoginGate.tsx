import { useState } from "react";
import {
  ShieldCheck,
  Lock,
  User,
  Eye,
  EyeOff,
  AlertCircle,
  CheckCircle2,
  HelpCircle,
  KeyRound,
  LogIn,
  RefreshCw,
  ChevronDown,
  ChevronUp
} from "lucide-react";

interface AppLoginGateProps {
  backendApiBaseUrl: string;
  onLoginSuccessful: (username: string, sessionToken: string) => void;
}

export function AppLoginGate(props: AppLoginGateProps) {
  // Login input states
  const [usernameInput, setUsernameInput] = useState<string>("");
  const [passwordInput, setPasswordInput] = useState<string>("");
  const [isPasswordVisible, setIsPasswordVisible] = useState<boolean>(false);
  const [isSubmittingLogin, setIsSubmittingLogin] = useState<boolean>(false);
  const [loginErrorMessage, setLoginErrorMessage] = useState<string | null>(null);

  // Forgot password & recovery state
  const [isRecoverySectionOpen, setIsRecoverySectionOpen] = useState<boolean>(false);
  const [recoveryPinInput, setRecoveryPinInput] = useState<string>("");
  const [isRecoveryPinVisible, setIsRecoveryPinVisible] = useState<boolean>(false);
  const [isCheckingRecovery, setIsCheckingRecovery] = useState<boolean>(false);
  const [recoveryFeedbackMessage, setRecoveryFeedbackMessage] = useState<string | null>(null);
  const [recoveryIsSuccess, setRecoveryIsSuccess] = useState<boolean>(false);
  const [recoveredUsernamesList, setRecoveredUsernamesList] = useState<string[]>([]);
  const [isMasterPinVerified, setIsMasterPinVerified] = useState<boolean>(false);

  // Reset password collapsible dropdown state (initially closed)
  const [isResetPasswordSectionOpen, setIsResetPasswordSectionOpen] = useState<boolean>(false);
  const [resetTargetUsername, setResetTargetUsername] = useState<string>("");
  const [resetNewPassword, setResetNewPassword] = useState<string>("");
  const [isResetPasswordVisible, setIsResetPasswordVisible] = useState<boolean>(false);

  // Handles standard sign-in attempt
  function handleSubmitLogin(event: React.FormEvent) {
    event.preventDefault();
    setLoginErrorMessage(null);

    const cleanUsername = usernameInput.trim();
    const cleanPassword = passwordInput.trim();

    if (cleanUsername.length === 0 || cleanPassword.length === 0) {
      setLoginErrorMessage("Please enter both username and password.");
      return;
    }

    setIsSubmittingLogin(true);
    const loginEndpointUrl = props.backendApiBaseUrl + "/api/auth/app-login";

    fetch(loginEndpointUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        username: cleanUsername,
        password: cleanPassword
      })
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Invalid username or password.");
        }
        return response.json();
      })
      .then(function (responsePayload) {
        setIsSubmittingLogin(false);
        if (responsePayload && responsePayload.success && responsePayload.token) {
          props.onLoginSuccessful(responsePayload.username || cleanUsername, responsePayload.token);
        } else {
          setLoginErrorMessage("Login failed. Please check your credentials.");
        }
      })
      .catch(function (error: Error) {
        setIsSubmittingLogin(false);
        setLoginErrorMessage(error.message || "Invalid credentials.");
      });
  }

  // Handles querying configured usernames with master recovery PIN
  function handleQueryUsernamesWithPin() {
    setRecoveryFeedbackMessage(null);
    setRecoveredUsernamesList([]);

    const cleanPin = recoveryPinInput.trim();
    if (cleanPin.length === 0) {
      setRecoveryFeedbackMessage("Please enter the Master Recovery PIN.");
      setRecoveryIsSuccess(false);
      return;
    }

    setIsCheckingRecovery(true);
    const recoveryEndpointUrl = props.backendApiBaseUrl + "/api/auth/app-recovery";

    fetch(recoveryEndpointUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        recovery_pin: cleanPin,
        action: "list_users"
      })
    })
      .then(function (response) {
        if (!response.ok) {
          throw new Error("Invalid Master Recovery PIN.");
        }
        return response.json();
      })
      .then(function (payload) {
        setIsCheckingRecovery(false);
        if (payload && payload.usernames && payload.usernames.length > 0) {
          setIsMasterPinVerified(true);
          setRecoveredUsernamesList(payload.usernames);
          setRecoveryIsSuccess(true);
          setRecoveryFeedbackMessage("Authorized! Master Recovery PIN verified.");
          setResetTargetUsername(payload.usernames[0]);
          setUsernameInput(payload.usernames[0]);
          setIsResetPasswordSectionOpen(true);
        } else {
          setIsMasterPinVerified(false);
          setRecoveryFeedbackMessage("No users found.");
          setRecoveryIsSuccess(false);
        }
      })
      .catch(function (error: Error) {
        setIsCheckingRecovery(false);
        setIsMasterPinVerified(false);
        setRecoveryFeedbackMessage(error.message || "Invalid Recovery PIN.");
        setRecoveryIsSuccess(false);
      });
  }

  // Handles resetting account password using Master Recovery PIN
  function handleResetPasswordWithPin() {
    setRecoveryFeedbackMessage(null);

    const cleanPin = recoveryPinInput.trim();
    const cleanTargetUser = resetTargetUsername.trim();
    const cleanNewPassword = resetNewPassword.trim();

    if (cleanPin.length === 0) {
      setRecoveryFeedbackMessage("Please enter your Master Recovery PIN in the recovery PIN bar above.");
      setRecoveryIsSuccess(false);
      return;
    }

    if (cleanTargetUser.length === 0) {
      setRecoveryFeedbackMessage("Please enter the target username to reset.");
      setRecoveryIsSuccess(false);
      return;
    }

    if (cleanNewPassword.length === 0) {
      setRecoveryFeedbackMessage("Please enter a new password.");
      setRecoveryIsSuccess(false);
      return;
    }

    setIsCheckingRecovery(true);
    const recoveryEndpointUrl = props.backendApiBaseUrl + "/api/auth/app-recovery";

    fetch(recoveryEndpointUrl, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        recovery_pin: cleanPin,
        action: "reset_password",
        target_username: cleanTargetUser,
        new_password: cleanNewPassword
      })
    })
      .then(async function (response) {
        let responseJsonData = null;
        try {
          responseJsonData = await response.json();
        } catch {
          responseJsonData = null;
        }

        if (!response.ok) {
          const detailMessage = responseJsonData && responseJsonData.detail ? responseJsonData.detail : "Failed to reset password. Check your recovery PIN.";
          throw new Error(detailMessage);
        }

        return responseJsonData;
      })
      .then(function (payload) {
        setIsCheckingRecovery(false);
        setRecoveryIsSuccess(true);
        const successMessage = payload && payload.message ? payload.message : "Password reset successfully! Credentials filled into login form.";
        setRecoveryFeedbackMessage(successMessage);
        // Fill credentials into main login form so the user can immediately log in
        setUsernameInput(cleanTargetUser);
        setPasswordInput(cleanNewPassword);
        setResetNewPassword("");
        setLoginErrorMessage(null);
      })
      .catch(function (error: Error) {
        setIsCheckingRecovery(false);
        setRecoveryFeedbackMessage(error.message || "Failed to reset password.");
        setRecoveryIsSuccess(false);
      });
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-background/95 backdrop-blur-md">
      <div className="w-full max-w-md p-6 sm:p-8 rounded-2xl bg-card border border-border shadow-2xl space-y-6 animate-in fade-in-50 zoom-in-95 duration-200">
        
        {/* Brand Header */}
        <div className="text-center space-y-2">
          <div className="inline-flex p-3 rounded-2xl bg-blue-500/10 text-blue-600 dark:text-blue-400 border border-blue-500/20 mb-1 shadow-xs">
            <ShieldCheck className="w-8 h-8" />
          </div>
          <h1 className="text-xl font-bold tracking-tight text-foreground">
            Sign-In
          </h1>
        </div>

        {/* Error Notice */}
        {loginErrorMessage ? (
          <div className="p-3 rounded-lg bg-rose-500/10 border border-rose-500/30 text-rose-500 text-xs flex items-center gap-2">
            <AlertCircle className="w-4 h-4 shrink-0" />
            <span className="font-medium">{loginErrorMessage}</span>
          </div>
        ) : null}

        {/* Login Form */}
        <form onSubmit={handleSubmitLogin} className="space-y-4">
          {/* Username Field */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-foreground flex items-center gap-1.5">
              <User className="w-3.5 h-3.5 text-muted-foreground" />
              <span>Username</span>
            </label>
            <input
              type="text"
              autoComplete="username"
              placeholder="Enter username"
              value={usernameInput}
              onChange={function (event) {
                setUsernameInput(event.target.value);
              }}
              className="w-full px-3.5 py-2.5 rounded-xl bg-muted/40 border border-border text-xs text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all font-medium"
            />
          </div>

          {/* Password Field */}
          <div className="space-y-1.5">
            <label className="text-xs font-semibold text-foreground flex items-center gap-1.5">
              <Lock className="w-3.5 h-3.5 text-muted-foreground" />
              <span>Password</span>
            </label>
            <div className="relative">
              <input
                type={isPasswordVisible ? "text" : "password"}
                autoComplete="current-password"
                placeholder="••••••••••••"
                value={passwordInput}
                onChange={function (event) {
                  setPasswordInput(event.target.value);
                }}
                className="w-full pl-3.5 pr-10 py-2.5 rounded-xl bg-muted/40 border border-border text-xs font-mono text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500 focus:ring-2 focus:ring-blue-500/20 transition-all"
              />
              <button
                type="button"
                onClick={function () {
                  setIsPasswordVisible(!isPasswordVisible);
                }}
                className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground cursor-pointer"
                title={isPasswordVisible ? "Hide password" : "Show password"}
                aria-label={isPasswordVisible ? "Hide password" : "Show password"}
              >
                {isPasswordVisible ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
              </button>
            </div>
          </div>

          {/* Submit Sign In Button */}
          <button
            type="submit"
            disabled={isSubmittingLogin}
            className={
              "w-full py-2.5 rounded-xl text-xs font-bold text-white shadow-md flex items-center justify-center gap-2 cursor-pointer transition-all " +
              (isSubmittingLogin
                ? "bg-blue-600/70 cursor-not-allowed"
                : "bg-blue-600 hover:bg-blue-500 shadow-blue-500/25 active:scale-[0.99]")
            }
          >
            {isSubmittingLogin ? (
              <>
                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                <span>Verifying...</span>
              </>
            ) : (
              <>
                <LogIn className="w-3.5 h-3.5" />
                <span>Log In</span>
              </>
            )}
          </button>
        </form>

        {/* Forgot Credentials Toggle */}
        <div className="pt-2 border-t border-border/60">
          <button
            type="button"
            onClick={function () {
              const nextIsOpenState = !isRecoverySectionOpen;
              setIsRecoverySectionOpen(nextIsOpenState);
              setRecoveryFeedbackMessage(null);
              if (!nextIsOpenState) {
                setIsResetPasswordSectionOpen(false);
              }
            }}
            className="w-full text-center text-xs text-muted-foreground hover:text-blue-500 transition-colors inline-flex items-center justify-center gap-1.5 cursor-pointer select-none"
          >
            <HelpCircle className="w-3.5 h-3.5" />
            <span>{isRecoverySectionOpen ? "Close Recovery" : "Forgot Login Username or Password?"}</span>
          </button>

          {/* Local Recovery Drawer */}
          {isRecoverySectionOpen ? (
            <div className="mt-3.5 p-4 rounded-xl bg-muted/30 border border-border/80 space-y-3 animate-in fade-in-50 duration-150">
              <div className="flex items-center gap-1.5 pb-2 border-b border-border/60 text-xs font-bold text-foreground">
                <KeyRound className="w-3.5 h-3.5 text-amber-500" />
                <span>Creator Local Recovery</span>
              </div>

              {/* Master Recovery PIN Input */}
              <div className="space-y-1">
                <div className="flex items-center justify-between">
                  <label className="text-[11px] font-semibold text-foreground">Master Recovery PIN</label>
                  <button
                    type="button"
                    onClick={function () {
                      setIsRecoveryPinVisible(!isRecoveryPinVisible);
                    }}
                    className="text-[10px] text-muted-foreground hover:text-foreground cursor-pointer"
                    title={isRecoveryPinVisible ? "Hide recovery PIN" : "Reveal recovery PIN"}
                    aria-label={isRecoveryPinVisible ? "Hide recovery PIN" : "Reveal recovery PIN"}
                  >
                    {isRecoveryPinVisible ? "Hide" : "Reveal"}
                  </button>
                </div>
                <input
                  type={isRecoveryPinVisible ? "text" : "password"}
                  placeholder=""
                  value={recoveryPinInput}
                  onChange={function (event) {
                    setRecoveryPinInput(event.target.value);
                    if (isMasterPinVerified) {
                      setIsMasterPinVerified(false);
                      setRecoveredUsernamesList([]);
                      setIsResetPasswordSectionOpen(false);
                    }
                  }}
                  onKeyDown={function (event) {
                    if (event.key === "Enter") {
                      event.preventDefault();
                      handleQueryUsernamesWithPin();
                    }
                  }}
                  className="w-full px-3 py-1.5 rounded-lg bg-card border border-border text-xs font-mono text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500"
                />
              </div>

              {/* Recovery Feedback Alert */}
              {recoveryFeedbackMessage ? (
                <div
                  className={
                    "p-2.5 rounded-lg text-[11px] border flex items-center gap-2 " +
                    (recoveryIsSuccess
                      ? "bg-emerald-500/10 border-emerald-500/30 text-emerald-600 dark:text-emerald-400"
                      : "bg-rose-500/10 border-rose-500/30 text-rose-500")
                  }
                >
                  {recoveryIsSuccess ? (
                    <CheckCircle2 className="w-3.5 h-3.5 shrink-0" />
                  ) : (
                    <AlertCircle className="w-3.5 h-3.5 shrink-0" />
                  )}
                  <span>{recoveryFeedbackMessage}</span>
                </div>
              ) : null}

              {/* Recovery Actions */}
              <div className="flex items-center gap-2 pt-1">
                <button
                  type="button"
                  onClick={handleQueryUsernamesWithPin}
                  disabled={isCheckingRecovery}
                  className="flex-1 py-1.5 px-2.5 rounded-lg text-[11px] font-semibold bg-muted hover:bg-muted/80 text-foreground border border-border cursor-pointer transition-colors"
                >
                  {isCheckingRecovery ? "Verifying PIN..." : "Verify PIN & Show Accounts"}
                </button>
              </div>

              {/* Recovered Usernames List */}
              {recoveredUsernamesList.length > 0 ? (
                <div className="p-2.5 rounded-lg bg-background border border-border/80 space-y-1.5 animate-in fade-in-50 duration-150">
                  <span className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider block">
                    Registered Accounts:
                  </span>
                  <div className="flex flex-wrap gap-1.5">
                    {(() => {
                      const badgeElements = [];
                      for (let userIndex = 0; userIndex < recoveredUsernamesList.length; userIndex++) {
                        const userItem = recoveredUsernamesList[userIndex];
                        const isSelectedAccount = userItem === resetTargetUsername;
                        badgeElements.push(
                          <button
                            key={userItem}
                            type="button"
                            onClick={function () {
                              setUsernameInput(userItem);
                              setResetTargetUsername(userItem);
                              setIsResetPasswordSectionOpen(true);
                            }}
                            className={
                              "px-2.5 py-1 rounded-md text-xs font-mono cursor-pointer transition-all flex items-center gap-1.5 " +
                              (isSelectedAccount
                                ? "bg-blue-600 text-white font-bold shadow-xs border border-blue-500 ring-2 ring-blue-500/20"
                                : "bg-muted/80 text-foreground border border-border/80 hover:bg-muted")
                            }
                            title="Click to select this username for password reset"
                          >
                            <span>{userItem}</span>
                            {isSelectedAccount ? <CheckCircle2 className="w-3 h-3 text-white" /> : null}
                          </button>
                        );
                      }
                      return badgeElements;
                    })()}
                  </div>
                </div>
              ) : null}

              {/* Reset Account Password Collapsible Dropdown Section (Only visible when Master Recovery PIN is verified) */}
              {isMasterPinVerified ? (
                <div className="pt-2 border-t border-border/60 space-y-2 animate-in fade-in-50 duration-200">
                  <button
                    type="button"
                    onClick={function () {
                      setIsResetPasswordSectionOpen(!isResetPasswordSectionOpen);
                    }}
                    className="w-full flex items-center justify-between py-1 text-[11px] font-semibold text-foreground hover:text-blue-500 cursor-pointer select-none transition-colors"
                    aria-expanded={isResetPasswordSectionOpen}
                  >
                    <span className="flex items-center gap-1.5">
                      <KeyRound className="w-3 h-3 text-amber-500" />
                      <span>Reset Account Password</span>
                    </span>
                    {isResetPasswordSectionOpen ? (
                      <ChevronUp className="w-3.5 h-3.5 text-muted-foreground" />
                    ) : (
                      <ChevronDown className="w-3.5 h-3.5 text-muted-foreground" />
                    )}
                  </button>

                  {isResetPasswordSectionOpen ? (
                    <div className="space-y-2.5 pt-1 animate-in fade-in-50 duration-150">
                      <div className="space-y-2">
                        {/* Selected Username (Locked Bar) */}
                        <div>
                          <div className="flex items-center justify-between mb-1">
                            <label className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">
                              Selected Username
                            </label>
                            <span className="text-[9px] uppercase px-1.5 py-0.5 rounded bg-amber-500/15 border border-amber-500/30 text-amber-600 dark:text-amber-400 font-bold flex items-center gap-1 select-none">
                              <Lock className="w-2.5 h-2.5" />
                              <span>Locked</span>
                            </span>
                          </div>
                          <input
                            type="text"
                            value={resetTargetUsername}
                            readOnly={true}
                            disabled={true}
                            className="w-full px-2.5 py-1.5 rounded-lg bg-muted/60 border border-border text-xs font-mono font-semibold text-foreground select-none cursor-not-allowed"
                            title="Username is locked to the selected account from above"
                          />
                        </div>

                        {/* New Password Input */}
                        <div>
                          <div className="flex items-center justify-between mb-1">
                            <label className="text-[10px] font-semibold text-muted-foreground uppercase tracking-wider">
                              New Password
                            </label>
                            <button
                              type="button"
                              onClick={function () {
                                setIsResetPasswordVisible(!isResetPasswordVisible);
                              }}
                              className="text-[10px] text-muted-foreground hover:text-foreground cursor-pointer"
                              title={isResetPasswordVisible ? "Hide password" : "Show password"}
                            >
                              {isResetPasswordVisible ? "Hide" : "Show"}
                            </button>
                          </div>
                          <input
                            type={isResetPasswordVisible ? "text" : "password"}
                            placeholder=""
                            value={resetNewPassword}
                            onChange={function (event) {
                              setResetNewPassword(event.target.value);
                            }}
                            className="w-full px-2.5 py-1.5 rounded-lg bg-card border border-border text-xs font-mono text-foreground placeholder:text-muted-foreground outline-none focus:border-blue-500"
                          />
                        </div>
                      </div>

                      <button
                        type="button"
                        onClick={handleResetPasswordWithPin}
                        disabled={isCheckingRecovery}
                        className={
                          "w-full py-2 rounded-lg text-[11px] font-bold text-white shadow-xs cursor-pointer transition-all flex items-center justify-center gap-1.5 " +
                          (isCheckingRecovery
                            ? "bg-amber-600/70 cursor-not-allowed"
                            : "bg-amber-600 hover:bg-amber-500 active:scale-[0.99]")
                        }
                      >
                        {isCheckingRecovery ? (
                          <>
                            <RefreshCw className="w-3 h-3 animate-spin" />
                            <span>Updating Password...</span>
                          </>
                        ) : (
                          <span>Update Password for {resetTargetUsername || "Account"}</span>
                        )}
                      </button>
                    </div>
                  ) : null}
                </div>
              ) : null}
            </div>
          ) : null}
        </div>
      </div>
    </div>
  );
}
