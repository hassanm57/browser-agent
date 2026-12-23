import React, { useEffect, useRef, useState } from "react";
import {
  CheckCircle2,
  RefreshCw,
  AlertCircle,
  ExternalLink,
  KeyRound,
  Send,
  ShieldCheck,
  FolderOpen,
  FileCode2,
  ArrowUp,
  Upload,
  X
} from "lucide-react";

interface LiveXLoginTabProps {
  accountName: string;
  apiBaseUrl: string;
  wsOriginBaseUrl: string;
}

interface BrowseDirectoryEntry {
  name: string;
  path: string;
}

interface BrowseCookieFileEntry {
  name: string;
  path: string;
  kind: string;
  size_bytes: number;
}

interface QuickPathShortcut {
  label: string;
  path: string;
}

export function LiveXLoginTab(props: LiveXLoginTabProps) {
  const [statusKind, setStatusKind] = useState<string>("launching");
  const [statusMessage, setStatusMessage] = useState<string>(
    "Starting interactive X.com sign-in browser..."
  );
  const [frameDataUrl, setFrameDataUrl] = useState<string>("");
  const [currentRemoteUrl, setCurrentRemoteUrl] = useState<string>(
    "https://x.com/i/flow/login"
  );
  const [viewportWidth, setViewportWidth] = useState<number>(1080);
  const [viewportHeight, setViewportHeight] = useState<number>(760);
  const [successDetails, setSuccessDetails] = useState<any>(null);
  const [pasteInputText, setPasteInputText] = useState<string>("");

  // Optional fallback panel for signing in directly on a regular Firefox tab and pasting auth_token + ct0
  const [isFallbackOpen, setIsFallbackOpen] = useState<boolean>(false);
  const [authTokenInput, setAuthTokenInput] = useState<string>("");
  const [ct0Input, setCt0Input] = useState<string>("");
  const [isSavingTokens, setIsSavingTokens] = useState<boolean>(false);
  const [tokenErrorMessage, setTokenErrorMessage] = useState<string>("");

  // Custom Linux Cookie File Browser panel state (supports both native file upload and server directory browsing)
  const [isFileBrowserOpen, setIsFileBrowserOpen] = useState<boolean>(false);
  const [browseCurrentPath, setBrowseCurrentPath] = useState<string>("");
  const [browseParentPath, setBrowseParentPath] = useState<string>("");
  const [browsePathInput, setBrowsePathInput] = useState<string>("");
  const [browseDirectories, setBrowseDirectories] = useState<BrowseDirectoryEntry[]>([]);
  const [browseCookieFiles, setBrowseCookieFiles] = useState<BrowseCookieFileEntry[]>([]);
  const [browseQuickPaths, setBrowseQuickPaths] = useState<QuickPathShortcut[]>([]);
  const [isLoadingDirectory, setIsLoadingDirectory] = useState<boolean>(false);
  const [isImportingSelectedFile, setIsImportingSelectedFile] = useState<boolean>(false);
  const [browseFeedbackMessage, setBrowseFeedbackMessage] = useState<string>("");

  const websocketRef = useRef<WebSocket | null>(null);
  const frameImageRef = useRef<HTMLImageElement | null>(null);
  const frameStageRef = useRef<HTMLDivElement | null>(null);
  const nativeFileInputRef = useRef<HTMLInputElement | null>(null);
  const lastMoveSentAtRef = useRef<number>(0);

  function notifyParentTabOfSuccess(resultPayload: any, settingsPayload: any) {
    try {
      if (window.opener && !window.opener.closed) {
        window.opener.postMessage(
          {
            type: "x_account_added",
            result: resultPayload,
            settings: settingsPayload
          },
          window.location.origin
        );
      }
    } catch (_err) {
      // Ignore cross-window errors if opener was closed
    }
    try {
      localStorage.setItem("x_account_last_saved_ts", String(Date.now()));
    } catch (_err) {
      // Ignore storage errors
    }
  }

  function sendWsCommand(payload: Record<string, any>) {
    if (
      websocketRef.current &&
      websocketRef.current.readyState === WebSocket.OPEN
    ) {
      websocketRef.current.send(JSON.stringify(payload));
    }
  }

  useEffect(
    function () {
      const wsUrl =
        props.wsOriginBaseUrl +
        "/ws/cookies/live-login?account_name=" +
        encodeURIComponent(props.accountName);

      const ws = new WebSocket(wsUrl);
      websocketRef.current = ws;

      ws.onopen = function () {
        setStatusKind("launching");
        setStatusMessage("Connected. Launching X.com sign-in page...");
      };

      ws.onmessage = function (event: MessageEvent) {
        try {
          const parsed = JSON.parse(event.data);
          if (parsed.type === "frame" && parsed.data) {
            setFrameDataUrl("data:image/jpeg;base64," + parsed.data);
            if (parsed.width) {
              setViewportWidth(parsed.width);
            }
            if (parsed.height) {
              setViewportHeight(parsed.height);
            }
            if (parsed.url) {
              setCurrentRemoteUrl(parsed.url);
            }
          } else if (parsed.type === "status") {
            setStatusKind(parsed.status || "ready");
            if (parsed.message) {
              setStatusMessage(parsed.message);
            }
          } else if (parsed.type === "login_success") {
            setStatusKind("success");
            setStatusMessage(
              parsed.message || "Signed in! Long-lived X.com cookies saved."
            );
            setSuccessDetails(parsed.result || null);
            notifyParentTabOfSuccess(parsed.result, parsed.settings);
          } else if (parsed.type === "error") {
            setStatusKind("error");
            setStatusMessage(
              parsed.message || "Error during interactive X.com sign-in."
            );
          }
        } catch (_err) {
          // Ignore malformed message
        }
      };

      ws.onerror = function () {
        setStatusKind("error");
        setStatusMessage(
          "WebSocket connection failed. Check that the backend container is running, or browse to your cookie file below."
        );
      };

      return function () {
        try {
          if (ws.readyState === WebSocket.OPEN) {
            ws.send(JSON.stringify({ type: "close" }));
          }
          ws.close();
        } catch (_err) {
          // Ignore close errors
        }
      };
    },
    [props.accountName, props.wsOriginBaseUrl]
  );

  function loadLinuxDirectory(targetPath: string) {
    setIsLoadingDirectory(true);
    setBrowseFeedbackMessage("");
    const querySuffix = targetPath ? "?path=" + encodeURIComponent(targetPath) : "";
    fetch(props.apiBaseUrl + "/api/cookies/browse-files" + querySuffix)
      .then(function (response) {
        return response.json();
      })
      .then(function (data) {
        setIsLoadingDirectory(false);
        if (data && data.success) {
          setBrowseCurrentPath(data.current_path || "");
          setBrowseParentPath(data.parent_path || "");
          setBrowsePathInput(data.current_path || "");
          setBrowseDirectories(Array.isArray(data.directories) ? data.directories : []);
          setBrowseCookieFiles(Array.isArray(data.cookie_files) ? data.cookie_files : []);
          setBrowseQuickPaths(Array.isArray(data.quick_paths) ? data.quick_paths : []);
        } else {
          setBrowseFeedbackMessage((data && data.error) || "Unable to browse that directory.");
        }
      })
      .catch(function (err) {
        setIsLoadingDirectory(false);
        setBrowseFeedbackMessage("Browse error: " + String(err));
      });
  }

  function handleToggleFileBrowser() {
    const nextOpenState = !isFileBrowserOpen;
    setIsFileBrowserOpen(nextOpenState);
    if (nextOpenState) {
      setIsFallbackOpen(false);
      loadLinuxDirectory(browseCurrentPath);
    }
  }

  function handleImportServerPathFile(fullFilePath: string) {
    setIsImportingSelectedFile(true);
    setBrowseFeedbackMessage("Importing cookies from " + fullFilePath + "...");

    fetch(props.apiBaseUrl + "/api/cookies/import-path", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        account_name: props.accountName,
        file_path: fullFilePath
      })
    })
      .then(function (response) {
        return response.json().then(function (body) {
          return { ok: response.ok, body: body };
        });
      })
      .then(function (outcome) {
        setIsImportingSelectedFile(false);
        if (outcome.ok && outcome.body && outcome.body.result && outcome.body.result.success) {
          setStatusKind("success");
          setStatusMessage(
            outcome.body.message || "Cookies imported and activated!"
          );
          setSuccessDetails(outcome.body.result);
          notifyParentTabOfSuccess(outcome.body.result, outcome.body.settings);
        } else {
          setBrowseFeedbackMessage(
            (outcome.body && outcome.body.detail) ||
              "Could not import cookies from the selected file."
          );
        }
      })
      .catch(function (err) {
        setIsImportingSelectedFile(false);
        setBrowseFeedbackMessage("Import error: " + String(err));
      });
  }

  function handleNativeFileSelected(event: React.ChangeEvent<HTMLInputElement>) {
    const selectedFiles = event.target.files;
    if (!selectedFiles || selectedFiles.length === 0) {
      return;
    }
    const chosenFile = selectedFiles[0];
    setIsImportingSelectedFile(true);
    setBrowseFeedbackMessage("Reading " + chosenFile.name + "...");

    const reader = new FileReader();
    reader.onload = function () {
      const dataUrlString = typeof reader.result === "string" ? reader.result : "";
      const commaIndex = dataUrlString.indexOf(",");
      const base64Payload = commaIndex >= 0 ? dataUrlString.slice(commaIndex + 1) : dataUrlString;

      fetch(props.apiBaseUrl + "/api/cookies/import-file", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          account_name: props.accountName,
          file_name: chosenFile.name,
          content_base64: base64Payload
        })
      })
        .then(function (response) {
          return response.json().then(function (body) {
            return { ok: response.ok, body: body };
          });
        })
        .then(function (outcome) {
          setIsImportingSelectedFile(false);
          if (outcome.ok && outcome.body && outcome.body.result && outcome.body.result.success) {
            setStatusKind("success");
            setStatusMessage(
              outcome.body.message || "Cookies uploaded and activated!"
            );
            setSuccessDetails(outcome.body.result);
            notifyParentTabOfSuccess(outcome.body.result, outcome.body.settings);
          } else {
            setBrowseFeedbackMessage(
              (outcome.body && outcome.body.detail) ||
                "Failed to import selected file."
            );
          }
        })
        .catch(function (err) {
          setIsImportingSelectedFile(false);
          setBrowseFeedbackMessage("Upload error: " + String(err));
        });
    };
    reader.onerror = function () {
      setIsImportingSelectedFile(false);
      setBrowseFeedbackMessage("Could not read file from browser.");
    };
    reader.readAsDataURL(chosenFile);
    event.target.value = "";
  }

  function mapClientPointToRemoteViewport(
    clientX: number,
    clientY: number
  ): { x: number; y: number } | null {
    const imgElement = frameImageRef.current;
    if (!imgElement) {
      return null;
    }
    const rect = imgElement.getBoundingClientRect();
    if (rect.width <= 0 || rect.height <= 0) {
      return null;
    }
    const normalizedX = (clientX - rect.left) / rect.width;
    const normalizedY = (clientY - rect.top) / rect.height;
    const clampedX = Math.max(0, Math.min(1, normalizedX));
    const clampedY = Math.max(0, Math.min(1, normalizedY));
    return {
      x: Math.round(clampedX * viewportWidth),
      y: Math.round(clampedY * viewportHeight)
    };
  }

  function handleMouseMove(event: React.MouseEvent<HTMLImageElement>) {
    const nowMs = Date.now();
    if (nowMs - lastMoveSentAtRef.current < 60) {
      return;
    }
    lastMoveSentAtRef.current = nowMs;
    const mapped = mapClientPointToRemoteViewport(event.clientX, event.clientY);
    if (mapped) {
      sendWsCommand({ type: "mouse_move", x: mapped.x, y: mapped.y });
    }
  }

  function handleMouseDown(event: React.MouseEvent<HTMLImageElement>) {
    event.preventDefault();
    if (frameStageRef.current) {
      frameStageRef.current.focus();
    }
    const mapped = mapClientPointToRemoteViewport(event.clientX, event.clientY);
    if (mapped) {
      const buttonLabel =
        event.button === 2 ? "right" : event.button === 1 ? "middle" : "left";
      sendWsCommand({
        type: "mouse_down",
        x: mapped.x,
        y: mapped.y,
        button: buttonLabel,
        clickCount: event.detail || 1
      });
    }
  }

  function handleMouseUp(event: React.MouseEvent<HTMLImageElement>) {
    event.preventDefault();
    const mapped = mapClientPointToRemoteViewport(event.clientX, event.clientY);
    if (mapped) {
      const buttonLabel =
        event.button === 2 ? "right" : event.button === 1 ? "middle" : "left";
      sendWsCommand({
        type: "mouse_up",
        x: mapped.x,
        y: mapped.y,
        button: buttonLabel,
        clickCount: event.detail || 1
      });
    }
  }

  function handleWheel(event: React.WheelEvent<HTMLDivElement>) {
    const mapped = mapClientPointToRemoteViewport(event.clientX, event.clientY);
    sendWsCommand({
      type: "wheel",
      x: mapped ? mapped.x : Math.round(viewportWidth / 2),
      y: mapped ? mapped.y : Math.round(viewportHeight / 2),
      deltaX: event.deltaX,
      deltaY: event.deltaY
    });
  }

  function handleStageKeyDown(event: React.KeyboardEvent<HTMLDivElement>) {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "v") {
      return;
    }
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "a") {
      event.preventDefault();
      sendWsCommand({ type: "select_all" });
      return;
    }
    if (event.ctrlKey || event.metaKey || event.altKey) {
      return;
    }
    if (
      event.key === "Shift" ||
      event.key === "Control" ||
      event.key === "Alt" ||
      event.key === "Meta" ||
      event.key === "CapsLock"
    ) {
      return;
    }
    event.preventDefault();
    sendWsCommand({ type: "key_down", key: event.key });
  }

  function handleStagePaste(event: React.ClipboardEvent<HTMLDivElement>) {
    const pastedText = event.clipboardData.getData("text");
    if (pastedText && pastedText.length > 0) {
      event.preventDefault();
      sendWsCommand({ type: "insert_text", text: pastedText });
    }
  }

  function handleSendHelperText(event: React.FormEvent) {
    event.preventDefault();
    if (pasteInputText.length > 0) {
      sendWsCommand({ type: "insert_text", text: pasteInputText });
      setPasteInputText("");
      if (frameStageRef.current) {
        frameStageRef.current.focus();
      }
    }
  }

  function handleDirectTokenSubmit(event: React.FormEvent) {
    event.preventDefault();
    setIsSavingTokens(true);
    setTokenErrorMessage("");

    fetch(props.apiBaseUrl + "/api/cookies/import-tokens", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        account_name: props.accountName,
        auth_token: authTokenInput.trim(),
        ct0: ct0Input.trim()
      })
    })
      .then(function (response) {
        return response.json().then(function (body) {
          return { ok: response.ok, body: body };
        });
      })
      .then(function (outcome) {
        setIsSavingTokens(false);
        if (outcome.ok && outcome.body && outcome.body.result && outcome.body.result.success) {
          setStatusKind("success");
          setStatusMessage(
            outcome.body.message || "Long-lived X.com session cookies saved!"
          );
          setSuccessDetails(outcome.body.result);
          notifyParentTabOfSuccess(outcome.body.result, outcome.body.settings);
        } else {
          setTokenErrorMessage(
            (outcome.body && outcome.body.detail) ||
              "Could not save tokens. Please verify both auth_token and ct0."
          );
        }
      })
      .catch(function (err) {
        setIsSavingTokens(false);
        setTokenErrorMessage("Network error: " + String(err));
      });
  }

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100 flex flex-col">
      {/* Hidden native browser file input for picking .json or cookies.sqlite directly */}
      <input
        ref={nativeFileInputRef}
        type="file"
        accept=".json,.sqlite,application/json"
        onChange={handleNativeFileSelected}
        className="hidden"
      />

      {/* Top Toolbar */}
      <div className="border-b border-zinc-800 bg-zinc-900/90 px-4 py-3 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-8 h-8 rounded-lg bg-blue-500/20 border border-blue-500/30 text-blue-400 flex items-center justify-center shrink-0">
            <ShieldCheck className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="flex items-center gap-2">
              <h1 className="text-sm font-bold text-white truncate">
                Stream X Window ({props.accountName})
              </h1>
              <span className="px-2 py-0.5 rounded text-[10px] font-mono bg-zinc-800 text-zinc-300 border border-zinc-700 truncate max-w-[260px]">
                {currentRemoteUrl}
              </span>
            </div>
            <p className="text-xs text-zinc-400 truncate mt-0.5">{statusMessage}</p>
          </div>
        </div>

        <div className="flex items-center gap-2 flex-wrap">
          <form onSubmit={handleSendHelperText} className="flex items-center gap-1.5">
            <input
              type="text"
              value={pasteInputText}
              onChange={function (e) {
                setPasteInputText(e.target.value);
              }}
              placeholder="Paste/type text to send to active X field..."
              className="w-52 px-2.5 py-1.5 rounded bg-zinc-950 border border-zinc-700 text-xs text-zinc-100 outline-none focus:border-blue-500"
            />
            <button
              type="submit"
              className="flex items-center gap-1 px-2.5 py-1.5 rounded bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold cursor-pointer"
              title="Send typed or pasted text directly into the focused input box on X.com"
            >
              <Send className="w-3 h-3" />
              <span>Send</span>
            </button>
          </form>

          <button
            type="button"
            onClick={function () {
              sendWsCommand({ type: "reload" });
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-100 text-xs font-medium border border-zinc-700 cursor-pointer"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span>Reload X Login</span>
          </button>

          <button
            type="button"
            onClick={handleToggleFileBrowser}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-emerald-600/20 hover:bg-emerald-600/30 text-emerald-300 text-xs font-semibold border border-emerald-500/40 cursor-pointer"
            title="Browse Linux folders or select a cookie file (.json or Firefox cookies.sqlite) manually"
          >
            <FolderOpen className="w-3.5 h-3.5" />
            <span>Browse Linux Cookies</span>
          </button>

          <button
            type="button"
            onClick={function () {
              setIsFallbackOpen(!isFallbackOpen);
              setIsFileBrowserOpen(false);
            }}
            className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-amber-300 text-xs font-medium border border-amber-500/30 cursor-pointer"
          >
            <KeyRound className="w-3.5 h-3.5" />
            <span>Paste Tokens</span>
          </button>

          <button
            type="button"
            onClick={function () {
              window.close();
            }}
            className="p-1.5 rounded bg-zinc-800 hover:bg-zinc-700 text-zinc-300 border border-zinc-700 cursor-pointer"
            title="Close tab"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Custom Linux Cookie File Browser Panel */}
      {isFileBrowserOpen && (
        <div className="border-b border-zinc-800 bg-zinc-900/90 px-4 py-4">
          <div className="max-w-5xl mx-auto space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <h2 className="text-xs font-bold text-emerald-300 uppercase tracking-wider">
                  Browse Linux Files for Cookies (.json or Firefox cookies.sqlite)
                </h2>
                <p className="text-[11px] text-zinc-400 mt-0.5">
                  Pick a file from your computer or navigate your Linux filesystem (e.g.{" "}
                  <code>/host_home/&lt;user&gt;/.mozilla/firefox/.../cookies.sqlite</code> or any exported <code>.json</code>).
                </p>
              </div>
              <button
                type="button"
                onClick={function () {
                  if (nativeFileInputRef.current) {
                    nativeFileInputRef.current.click();
                  }
                }}
                disabled={isImportingSelectedFile}
                className="flex items-center gap-1.5 px-3 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
              >
                <Upload className="w-3.5 h-3.5" />
                <span>Choose File from Computer...</span>
              </button>
            </div>

            {/* Quick Jump Buttons */}
            {browseQuickPaths.length > 0 && (
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="text-[10px] text-zinc-400 mr-1">Quick Jump:</span>
                {browseQuickPaths.map(function (shortcutItem) {
                  return (
                    <button
                      key={shortcutItem.path}
                      type="button"
                      onClick={function () {
                        loadLinuxDirectory(shortcutItem.path);
                      }}
                      className="px-2 py-1 rounded bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-[11px] text-zinc-200 cursor-pointer"
                    >
                      {shortcutItem.label}
                    </button>
                  );
                })}
              </div>
            )}

            {/* Path Navigation Bar */}
            <form
              onSubmit={function (e) {
                e.preventDefault();
                loadLinuxDirectory(browsePathInput.trim());
              }}
              className="flex items-center gap-2"
            >
              <button
                type="button"
                onClick={function () {
                  if (browseParentPath) {
                    loadLinuxDirectory(browseParentPath);
                  }
                }}
                disabled={!browseParentPath || isLoadingDirectory}
                className="flex items-center gap-1 px-2.5 py-1.5 rounded bg-zinc-800 hover:bg-zinc-700 border border-zinc-700 text-xs text-zinc-200 cursor-pointer disabled:opacity-40"
                title="Go up one folder"
              >
                <ArrowUp className="w-3.5 h-3.5" />
                <span>Up</span>
              </button>
              <input
                type="text"
                value={browsePathInput}
                onChange={function (e) {
                  setBrowsePathInput(e.target.value);
                }}
                placeholder="/host_home/user/.mozilla/firefox"
                className="flex-1 px-3 py-1.5 rounded bg-zinc-950 border border-zinc-700 text-xs font-mono text-zinc-100 outline-none focus:border-emerald-500"
              />
              <button
                type="submit"
                disabled={isLoadingDirectory}
                className="px-3 py-1.5 rounded bg-blue-600 hover:bg-blue-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
              >
                {isLoadingDirectory ? "Loading..." : "Go"}
              </button>
            </form>

            {browseFeedbackMessage && (
              <div className="p-2.5 rounded bg-zinc-950 border border-zinc-700 text-xs text-amber-300">
                {browseFeedbackMessage}
              </div>
            )}

            {/* Directories and Cookie Files List */}
            <div className="grid grid-cols-1 md:grid-cols-2 gap-3 max-h-60 overflow-y-auto pr-1">
              {/* Subfolders */}
              <div className="rounded-lg bg-zinc-950 border border-zinc-800 p-2 space-y-1">
                <div className="text-[10px] font-bold uppercase tracking-wider text-zinc-400 px-2 py-1">
                  Folders ({browseDirectories.length})
                </div>
                {browseDirectories.length === 0 ? (
                  <p className="text-[11px] text-zinc-500 px-2 py-2 italic">No subfolders here.</p>
                ) : (
                  browseDirectories.map(function (dirEntry) {
                    return (
                      <button
                        key={dirEntry.path}
                        type="button"
                        onClick={function () {
                          loadLinuxDirectory(dirEntry.path);
                        }}
                        className="w-full text-left flex items-center gap-2 px-2 py-1.5 rounded hover:bg-zinc-800 text-xs text-zinc-200 cursor-pointer"
                      >
                        <FolderOpen className="w-3.5 h-3.5 text-amber-400 shrink-0" />
                        <span className="truncate font-mono">{dirEntry.name}</span>
                      </button>
                    );
                  })
                )}
              </div>

              {/* Matching Cookie Files (.sqlite / .json) */}
              <div className="rounded-lg bg-zinc-950 border border-zinc-800 p-2 space-y-1">
                <div className="text-[10px] font-bold uppercase tracking-wider text-zinc-400 px-2 py-1">
                  Cookie Files (.sqlite / .json) ({browseCookieFiles.length})
                </div>
                {browseCookieFiles.length === 0 ? (
                  <p className="text-[11px] text-zinc-500 px-2 py-2 italic">
                    No .json or .sqlite files in this folder. Navigate into a Firefox profile folder or cookies folder.
                  </p>
                ) : (
                  browseCookieFiles.map(function (fileEntry) {
                    return (
                      <div
                        key={fileEntry.path}
                        className="flex items-center justify-between gap-2 px-2 py-1.5 rounded hover:bg-zinc-800/80 text-xs"
                      >
                        <div className="flex items-center gap-2 min-w-0">
                          <FileCode2 className="w-3.5 h-3.5 text-emerald-400 shrink-0" />
                          <span className="truncate font-mono text-zinc-100">{fileEntry.name}</span>
                        </div>
                        <button
                          type="button"
                          onClick={function () {
                            handleImportServerPathFile(fileEntry.path);
                          }}
                          disabled={isImportingSelectedFile}
                          className="px-2.5 py-1 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-[11px] font-semibold shrink-0 cursor-pointer disabled:opacity-50"
                        >
                          Select & Import
                        </button>
                      </div>
                    );
                  })
                )}
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Optional Direct Firefox Tab + 2-Token Fallback */}
      {isFallbackOpen && (
        <div className="border-b border-zinc-800 bg-zinc-900/70 px-4 py-3">
          <div className="max-w-5xl mx-auto flex flex-col md:flex-row md:items-end justify-between gap-4">
            <div className="space-y-1.5">
              <div className="flex items-center gap-2">
                <span className="text-xs font-bold text-amber-300">
                  Paste auth_token &amp; ct0 directly from Firefox DevTools
                </span>
                <button
                  type="button"
                  onClick={function () {
                    window.open("https://x.com/i/flow/login", "_blank");
                  }}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-blue-600 hover:bg-blue-500 text-white text-[11px] font-semibold cursor-pointer"
                >
                  <ExternalLink className="w-3 h-3" />
                  <span>Open x.com Tab</span>
                </button>
              </div>
              <p className="text-[11px] text-zinc-400">
                On x.com press <strong>F12</strong> → <strong>Storage</strong> →{" "}
                <strong>Cookies</strong> → <code>https://x.com</code> and paste{" "}
                <code>auth_token</code> and <code>ct0</code> below (saved with 180-day persistence).
              </p>
            </div>

            <form
              onSubmit={handleDirectTokenSubmit}
              className="flex flex-wrap items-end gap-2"
            >
              <div>
                <label className="block text-[10px] text-zinc-400 mb-1">
                  auth_token
                </label>
                <input
                  type="password"
                  value={authTokenInput}
                  onChange={function (e) {
                    setAuthTokenInput(e.target.value);
                  }}
                  required
                  placeholder="Paste auth_token"
                  className="w-44 px-2.5 py-1.5 rounded bg-zinc-950 border border-zinc-700 text-xs font-mono text-white outline-none focus:border-emerald-500"
                />
              </div>
              <div>
                <label className="block text-[10px] text-zinc-400 mb-1">ct0</label>
                <input
                  type="password"
                  value={ct0Input}
                  onChange={function (e) {
                    setCt0Input(e.target.value);
                  }}
                  required
                  placeholder="Paste ct0"
                  className="w-44 px-2.5 py-1.5 rounded bg-zinc-950 border border-zinc-700 text-xs font-mono text-white outline-none focus:border-emerald-500"
                />
              </div>
              <button
                type="submit"
                disabled={isSavingTokens}
                className="px-3.5 py-1.5 rounded bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer disabled:opacity-50"
              >
                {isSavingTokens ? "Saving..." : "Save & Activate"}
              </button>
            </form>
          </div>
          {tokenErrorMessage && (
            <p className="max-w-5xl mx-auto mt-2 text-xs text-red-400">
              {tokenErrorMessage}
            </p>
          )}
        </div>
      )}

      {/* Main Interactive Stream Stage */}
      <div className="flex-1 flex flex-col items-center justify-center p-4">
        {statusKind === "success" ? (
          <div className="max-w-lg w-full rounded-2xl bg-emerald-950/40 border border-emerald-500/40 p-8 text-center space-y-4 shadow-2xl">
            <CheckCircle2 className="w-12 h-12 text-emerald-400 mx-auto" />
            <h2 className="text-lg font-bold text-white">
              X.com Account Connected &amp; Saved!
            </h2>
            <p className="text-sm text-emerald-200">{statusMessage}</p>
            {successDetails && (
              <div className="text-xs text-zinc-300 bg-zinc-900/80 border border-zinc-800 rounded-lg p-3 font-mono space-y-1">
                <div>Account: {successDetails.account_name}</div>
                {successDetails.detected_account && (
                  <div>Handle: {successDetails.detected_account}</div>
                )}
                <div>
                  Saved: {successDetails.x_cookies_count} X.com cookies (180-day
                  persistent, auto-refreshed each run)
                </div>
              </div>
            )}
            <div className="pt-2">
              <button
                type="button"
                onClick={function () {
                  window.close();
                }}
                className="px-5 py-2.5 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-bold cursor-pointer"
              >
                Close This Tab &amp; Return to Settings
              </button>
            </div>
          </div>
        ) : statusKind === "error" && !frameDataUrl ? (
          <div className="max-w-lg w-full rounded-2xl bg-red-950/30 border border-red-500/40 p-6 text-center space-y-3">
            <AlertCircle className="w-10 h-10 text-red-400 mx-auto" />
            <h2 className="text-base font-bold text-white">
              Could Not Start Interactive Stream
            </h2>
            <p className="text-xs text-red-200">{statusMessage}</p>
            <button
              type="button"
              onClick={handleToggleFileBrowser}
              className="px-4 py-2 rounded-lg bg-emerald-600 hover:bg-emerald-500 text-white text-xs font-semibold cursor-pointer"
            >
              Browse Linux Cookie File Instead
            </button>
          </div>
        ) : (
          <div
            ref={frameStageRef}
            tabIndex={0}
            onKeyDown={handleStageKeyDown}
            onPaste={handleStagePaste}
            onWheel={handleWheel}
            className="relative w-full max-w-[1080px] aspect-[1080/760] bg-black rounded-xl border border-zinc-800 overflow-hidden shadow-2xl outline-none focus:ring-2 focus:ring-blue-500/60"
          >
            {frameDataUrl ? (
              <img
                ref={frameImageRef}
                src={frameDataUrl}
                alt="Interactive X.com Sign-In"
                draggable={false}
                onMouseMove={handleMouseMove}
                onMouseDown={handleMouseDown}
                onMouseUp={handleMouseUp}
                onContextMenu={function (e) {
                  e.preventDefault();
                }}
                className="w-full h-full object-contain select-none cursor-pointer"
              />
            ) : (
              <div className="w-full h-full flex flex-col items-center justify-center gap-3 text-zinc-400">
                <RefreshCw className="w-8 h-8 animate-spin text-blue-400" />
                <p className="text-sm font-medium text-zinc-200">{statusMessage}</p>
                <p className="text-xs text-zinc-500">
                  Click inside the window once X.com loads to type your username and
                  password, or click <strong>Browse Linux Cookies</strong> above.
                </p>
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
