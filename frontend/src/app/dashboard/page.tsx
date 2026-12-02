
"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { apiRequest } from "../../lib/api";
import { logout } from "../../lib/auth";

import {
  Video,
  Plus,
  MessageSquare,
  LogOut,
  Sparkles,
  Loader2,
  Clock3,
  ChevronRight,
  RefreshCw,
  X,
  Pencil,
  Check,
  XCircle,
} from "lucide-react";

// --------------------------------------------------
// TYPES
// --------------------------------------------------

interface ConversationItem {
  id: string;
  title: string | null;
  response_language: string;
  last_message_at: string;
}

interface VideoResponse {
  video_id: string;
  youtube_video_id: string;
  status: string;
  message: string;
}

interface VideoStatus {
  video_id: string;
  youtube_video_id: string;
  status:
    | "pending"
    | "extracting"
    | "chunking"
    | "embedding"
    | "ready"
    | "failed";
  error_message?: string | null;
}

interface ConversationResponse {
  id: string;
}

// --------------------------------------------------
// DASHBOARD
// --------------------------------------------------

export default function DashboardPage() {
  const router = useRouter();

  const [youtubeUrl, setYoutubeUrl] = useState("");
  const [language, setLanguage] = useState("English");

  const [loading, setLoading] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  const [showHistory, setShowHistory] = useState(true);
  const [historyLoading, setHistoryLoading] = useState(false);
  const [conversations, setConversations] = useState<ConversationItem[]>([]);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editTitle, setEditTitle] = useState("");
  const [renaming, setRenaming] = useState(false);

  // --------------------------------------------------
  // LOAD CONVERSATION HISTORY
  // --------------------------------------------------

  async function loadHistory() {
    setHistoryLoading(true);

    try {
      const data = await apiRequest<ConversationItem[]>("/conversations/");
      setConversations(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load conversation history."
      );
    } finally {
      setHistoryLoading(false);
    }
  }

  useEffect(() => {
    loadHistory();
  }, []);

  // --------------------------------------------------
  // RENAME CONVERSATION
  // --------------------------------------------------

  async function handleRename(conversationId: string) {
    const title = editTitle.trim();

    if (!title || renaming) return;

    setRenaming(true);
    setError("");

    try {
      await apiRequest(`/conversations/${conversationId}/title`, {
        method: "PATCH",
        body: JSON.stringify({ title }),
      });

      setConversations((previous) =>
        previous.map((conversation) =>
          conversation.id === conversationId
            ? { ...conversation, title }
            : conversation
        )
      );

      setEditingId(null);
      setEditTitle("");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to rename conversation."
      );
    } finally {
      setRenaming(false);
    }
  }

  // --------------------------------------------------
  // CREATE / INGEST VIDEO
  // --------------------------------------------------

  async function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    setError("");
    setStatus("");
    setLoading(true);

    try {
      const video = await apiRequest<VideoResponse>("/videos/", {
        method: "POST",
        body: JSON.stringify({
          youtube_url: youtubeUrl,
        }),
      });

      let currentStatus = video.status;

      // Skip polling if the video is already processed.
      if (currentStatus !== "ready") {
        while (true) {
          await new Promise((resolve) => setTimeout(resolve, 3000));

          const videoStatus = await apiRequest<VideoStatus>(
            `/videos/${video.video_id}/status`
          );

          currentStatus = videoStatus.status;
          setStatus(currentStatus);

          if (currentStatus === "ready") break;

          if (currentStatus === "failed") {
            throw new Error(
              videoStatus.error_message || "Video processing failed."
            );
          }
        }
      }

      setStatus("ready");

      const conversation = await apiRequest<ConversationResponse>(
        "/conversations/",
        {
          method: "POST",
          body: JSON.stringify({
            video_id: video.video_id,
            response_language: language,
          }),
        }
      );

      router.push(`/chat/${conversation.id}`);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Something went wrong."
      );
    } finally {
      setLoading(false);
    }
  }

  // --------------------------------------------------
  // NEW VIDEO
  // --------------------------------------------------

  function handleNewVideo() {
    setYoutubeUrl("");
    setStatus("");
    setError("");
    setLanguage("English");

    window.scrollTo({
      top: 0,
      behavior: "smooth",
    });
  }

  // --------------------------------------------------
  // LOGOUT
  // --------------------------------------------------

  async function handleLogout() {
    try {
      await logout();
      router.push("/login");
      router.refresh();
    } catch {
      setError("Unable to log out. Please try again.");
    }
  }

  // --------------------------------------------------
  // HELPERS
  // --------------------------------------------------

  const statusLabels: Record<string, string> = {
    pending: "Waiting to start...",
    extracting: "Extracting YouTube transcript...",
    chunking: "Preparing transcript chunks...",
    embedding: "Creating AI embeddings...",
    ready: "Video is ready!",
    failed: "Processing failed.",
  };

  function formatDate(date: string) {
    return new Date(date).toLocaleDateString("en-IN", {
      day: "numeric",
      month: "short",
    });
  }

  // --------------------------------------------------
  // UI
  // --------------------------------------------------

  return (
    <main className="flex min-h-screen bg-[#09090b] text-white">

      {/* SIDEBAR */}

      <aside className="hidden w-72 shrink-0 flex-col border-r border-zinc-800 bg-[#0c0c0f] p-5 md:flex">

        <Link href="/dashboard" className="text-2xl font-bold tracking-tight">
          Suno<span className="text-violet-400">AI</span>
        </Link>

        <p className="mt-1 text-xs text-zinc-600">
          Your video knowledge workspace
        </p>

        {/* NEW VIDEO */}

        <button
          onClick={handleNewVideo}
          className="mt-10 flex items-center gap-3 rounded-xl bg-violet-600 px-4 py-3.5 text-sm font-semibold transition hover:bg-violet-500"
        >
          <Plus size={19} />
          New video
        </button>

        {/* WORKSPACE */}

        <div className="mt-10">
          <p className="mb-4 text-xs font-semibold uppercase tracking-widest text-zinc-500">
            Workspace
          </p>

          <button
            onClick={() => {
              if (showHistory) {
                setShowHistory(false);
              } else {
                setShowHistory(true);
                loadHistory();
              }
            }}
            className="flex w-full items-center justify-between rounded-lg px-3 py-3 text-sm text-zinc-300 transition hover:bg-zinc-900"
          >
            <span className="flex items-center gap-3">
              <MessageSquare size={18} />
              Conversation history
            </span>

            <ChevronRight
              size={16}
              className={`transition-transform ${
                showHistory ? "rotate-90" : ""
              }`}
            />
          </button>

          {/* CONVERSATION LIST */}

          {showHistory && (
            <div className="mt-3 space-y-2">

              <div className="flex items-center justify-between px-3">
                <span className="text-[10px] font-semibold uppercase tracking-widest text-zinc-600">
                  Recent conversations
                </span>

                <button
                  onClick={loadHistory}
                  disabled={historyLoading}
                  className="text-zinc-500 hover:text-white"
                  title="Refresh history"
                >
                  <RefreshCw
                    size={13}
                    className={historyLoading ? "animate-spin" : ""}
                  />
                </button>
              </div>

              {historyLoading && (
                <div className="flex items-center gap-2 px-3 py-4 text-xs text-zinc-500">
                  <Loader2 size={14} className="animate-spin" />
                  Loading conversations...
                </div>
              )}

              {!historyLoading && conversations.length === 0 && (
                <p className="px-3 py-4 text-xs leading-5 text-zinc-600">
                  No conversations yet. Start by adding a YouTube video.
                </p>
              )}

              {!historyLoading &&
                conversations.map((conversation) => (
                  <div
                    key={conversation.id}
                    className="group flex items-center gap-2 rounded-lg px-2 py-2 transition hover:bg-zinc-900"
                  >
                    <MessageSquare
                      size={16}
                      className="shrink-0 text-zinc-500"
                    />

                    {editingId === conversation.id ? (
                      <form
                        className="flex min-w-0 flex-1 items-center gap-1"
                        onSubmit={(event) => {
                          event.preventDefault();
                          handleRename(conversation.id);
                        }}
                      >
                        <input
                          autoFocus
                          value={editTitle}
                          maxLength={100}
                          onChange={(event) =>
                            setEditTitle(event.target.value)
                          }
                          className="min-w-0 flex-1 rounded-md border border-violet-500 bg-zinc-950 px-2 py-2 text-xs text-white outline-none"
                        />

                        <button
                          type="submit"
                          disabled={renaming || !editTitle.trim()}
                          className="p-1 text-green-400 hover:text-green-300 disabled:opacity-40"
                          title="Save title"
                        >
                          {renaming ? (
                            <Loader2 size={15} className="animate-spin" />
                          ) : (
                            <Check size={16} />
                          )}
                        </button>

                        <button
                          type="button"
                          onClick={() => {
                            setEditingId(null);
                            setEditTitle("");
                          }}
                          className="p-1 text-zinc-500 hover:text-white"
                          title="Cancel"
                        >
                          <XCircle size={16} />
                        </button>
                      </form>
                    ) : (
                      <>
                        <Link
                          href={`/chat/${conversation.id}`}
                          className="min-w-0 flex-1"
                        >
                          <p className="truncate text-xs font-medium text-zinc-300 group-hover:text-white">
                            {conversation.title || "New conversation"}
                          </p>

                          <p className="mt-1 text-[10px] text-zinc-600">
                            {formatDate(conversation.last_message_at)}
                            {" · "}
                            {conversation.response_language}
                          </p>
                        </Link>

                        <button
                          onClick={() => {
                            setEditingId(conversation.id);
                            setEditTitle(conversation.title || "");
                          }}
                          className="shrink-0 p-1 text-zinc-600 opacity-100 transition hover:text-violet-400 md:opacity-0 md:group-hover:opacity-100"
                          title="Rename conversation"
                        >
                          <Pencil size={14} />
                        </button>
                      </>
                    )}
                  </div>
                ))}
            </div>
          )}
        </div>

        {/* SIDEBAR FOOTER */}

        <div className="mt-auto border-t border-zinc-800 pt-4">
          <button
            onClick={handleLogout}
            className="flex w-full items-center gap-3 rounded-lg px-3 py-3 text-sm text-zinc-400 transition hover:bg-zinc-900 hover:text-white"
          >
            <LogOut size={18} />
            Log out
          </button>

          <p className="mt-3 px-3 text-[10px] text-zinc-700">
            SUNOAI · VIDEO INTELLIGENCE
          </p>
        </div>
      </aside>

      {/* MAIN WORKSPACE */}

      <section className="flex min-w-0 flex-1 flex-col">

        {/* HEADER */}

        <header className="flex items-center justify-between border-b border-zinc-800 px-5 py-5 sm:px-8">

          <div className="flex items-center gap-3">
            <div className="text-xl font-bold md:hidden">
              Suno<span className="text-violet-400">AI</span>
            </div>

            <div className="hidden md:block">
              <p className="text-sm font-medium text-zinc-200">
                Your personal video knowledge workspace
              </p>

              <p className="mt-1 text-xs text-zinc-600">
                Turn long-form videos into searchable knowledge
              </p>
            </div>
          </div>

          <button
            onClick={handleLogout}
            className="flex items-center gap-2 text-sm text-zinc-400 transition hover:text-white md:hidden"
          >
            <LogOut size={17} />
            Logout
          </button>

          <button
            onClick={() => {
              setShowHistory(true);
              loadHistory();
            }}
            className="flex items-center gap-2 rounded-lg border border-zinc-800 px-3 py-2 text-xs text-zinc-400 hover:bg-zinc-900 md:hidden"
          >
            <MessageSquare size={15} />
            History
          </button>
        </header>

        {/* CENTER CONTENT */}

        <div className="flex flex-1 items-center justify-center px-5 py-14 sm:px-8">
          <div className="w-full max-w-2xl">

            {/* HERO */}

            <div className="mb-10 text-center">
              <div className="mx-auto mb-6 flex size-16 items-center justify-center rounded-2xl border border-violet-500/20 bg-violet-500/10 text-violet-400">
                <Sparkles size={30} />
              </div>

              <p className="mb-3 text-xs font-semibold uppercase tracking-[0.25em] text-violet-400">
                Learn beyond watching
              </p>

              <h1 className="text-3xl font-semibold tracking-tight sm:text-4xl md:text-5xl">
                What do you want to
                <span className="mt-2 block text-violet-400">
                  understand?
                </span>
              </h1>

              <p className="mx-auto mt-5 max-w-xl text-sm leading-7 text-zinc-400 sm:text-base">
                Paste a YouTube video link. SunoAI transforms its transcript
                into a searchable knowledge base that you can question,
                explore and understand.
              </p>
            </div>

            {/* VIDEO FORM */}

            <form
              onSubmit={handleSubmit}
              className="rounded-2xl border border-zinc-800 bg-[#111114] p-5 shadow-2xl sm:p-8"
            >
              <div className="mb-3 flex items-center justify-between">
                <label className="text-sm font-medium text-zinc-200">
                  YouTube video URL
                </label>

                <span className="text-[10px] uppercase tracking-wider text-zinc-600">
                  Video source
                </span>
              </div>

              <div className="flex items-center gap-3 rounded-xl border border-zinc-700 bg-[#09090b] px-4 transition focus-within:border-violet-500">
                <Video className="shrink-0 text-red-500" size={21} />

                <input
                  type="url"
                  required
                  value={youtubeUrl}
                  onChange={(event) => setYoutubeUrl(event.target.value)}
                  placeholder="https://www.youtube.com/watch?v=..."
                  disabled={loading}
                  className="min-w-0 flex-1 bg-transparent py-4 text-sm outline-none placeholder:text-zinc-600 disabled:opacity-50"
                />

                {youtubeUrl && !loading && (
                  <button
                    type="button"
                    onClick={() => setYoutubeUrl("")}
                    className="text-zinc-500 hover:text-white"
                    aria-label="Clear URL"
                  >
                    <X size={17} />
                  </button>
                )}
              </div>

              {/* LANGUAGE */}

              <label className="mb-3 mt-7 block text-sm font-medium text-zinc-200">
                Preferred answer language
              </label>

              <select
                value={language}
                onChange={(event) => setLanguage(event.target.value)}
                disabled={loading}
                className="w-full rounded-xl border border-zinc-700 bg-[#09090b] px-4 py-3.5 text-sm outline-none transition focus:border-violet-500 disabled:opacity-50"
              >
                <option>English</option>
                <option>Hindi</option>
                <option>Hinglish</option>
                <option>Spanish</option>
                <option>French</option>
              </select>

              {/* ERROR */}

              {error && (
                <div
                  role="alert"
                  className="mt-5 rounded-xl border border-red-500/20 bg-red-500/10 p-4 text-sm text-red-400"
                >
                  {error}
                </div>
              )}

              {/* PROCESSING */}

              {loading && (
                <div className="mt-5 rounded-xl border border-violet-500/20 bg-violet-500/10 p-4">
                  <div className="flex items-center gap-3 text-sm text-violet-300">
                    <Loader2 size={18} className="animate-spin" />
                    {statusLabels[status] || "Starting video processing..."}
                  </div>

                  <div className="mt-4 h-1.5 overflow-hidden rounded-full bg-zinc-800">
                    <div className="h-full w-2/3 animate-pulse rounded-full bg-violet-500" />
                  </div>

                  <p className="mt-3 text-xs text-zinc-500">
                    Please keep this page open while your video is being processed.
                  </p>
                </div>
              )}

              {/* SUBMIT */}

              <button
                type="submit"
                disabled={loading || !youtubeUrl.trim()}
                className="mt-7 flex w-full items-center justify-center gap-3 rounded-xl bg-violet-600 py-4 text-sm font-semibold transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {loading ? (
                  <>
                    <Loader2 size={18} className="animate-spin" />
                    Processing video...
                  </>
                ) : (
                  <>
                    Start learning
                    <Sparkles size={18} />
                  </>
                )}
              </button>
            </form>

            {/* FOOTNOTE */}

            <div className="mt-7 flex flex-wrap items-center justify-center gap-x-6 gap-y-3 text-xs text-zinc-600">
              <span className="flex items-center gap-2">
                <Video size={14} />
                YouTube transcripts
              </span>

              <span className="flex items-center gap-2">
                <Sparkles size={14} />
                AI-powered answers
              </span>

              <span className="flex items-center gap-2">
                <Clock3 size={14} />
                Timestamped sources
              </span>
            </div>
          </div>
        </div>
      </section>
    </main>
  );
}
