
"use client";

import { useEffect, useState, useRef, FormEvent } from "react";
import { useRouter } from "next/navigation";
import { apiRequest } from "../../../lib/api";
import { logout } from "../../../lib/auth";
import {
  Send,
  ArrowLeft,
  Loader2,
  LogOut,
  Video,
  ExternalLink,
} from "lucide-react";

interface Source {
  source_id: string;
  timestamp?: string;
  start_time?: number;
  end_time?: number;
  content?: string;
  youtube_url?: string;
}

interface Message {
  id: string;
  role: "user" | "assistant";
  content: string;
  sources?: Source[];
  created_at?: string;
}

interface ConversationDetail {
  conversation: {
    id: string;
    title?: string;
    response_language: string;
    video_id: string;
  };
  messages: Message[];
}

interface ChatResult {
  conversation_id: string;
  user_message: Message;
  answer: string;
  sources: Source[];
  model: string;
  token_usage?: Record<string, unknown>;
}

export default function ChatClient({
  conversationId,
}: {
  conversationId: string;
}) {
  const router = useRouter();

  const [messages, setMessages] = useState<Message[]>([]);
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [initialLoading, setInitialLoading] = useState(true);
  const [error, setError] = useState("");

  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let active = true;

    async function loadConversation() {
      try {
        const data = await apiRequest<ConversationDetail>(
          `/conversations/${conversationId}`
        );

        if (active) {
          setMessages(data.messages || []);
        }
      } catch (err) {
        if (active) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load conversation."
          );
        }
      } finally {
        if (active) setInitialLoading(false);
      }
    }

    loadConversation();

    return () => {
      active = false;
    };
  }, [conversationId]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  async function sendMessage(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const text = question.trim();
    if (!text || loading) return;

    setError("");
    setQuestion("");
    setLoading(true);

    try {
      const result = await apiRequest<ChatResult>("/chat/", {
        method: "POST",
        body: JSON.stringify({
          conversation_id: conversationId,
          question: text,
        }),
      });

      setMessages((previous) => [
        ...previous,
        result.user_message,
        {
          id: `assistant-${Date.now()}`,
          role: "assistant",
          content: result.answer,
          sources: result.sources,
        },
      ]);
    } catch (err) {
      setQuestion(text);
      setError(
        err instanceof Error ? err.message : "Unable to send message."
      );
    } finally {
      setLoading(false);
    }
  }

  async function handleLogout() {
    await logout();
    router.push("/login");
    router.refresh();
  }

  if (initialLoading) {
    return (
      <main className="flex min-h-screen items-center justify-center bg-[#09090b] text-zinc-300">
        <Loader2 className="mr-3 animate-spin" />
        Loading conversation...
      </main>
    );
  }

  return (
    <main className="flex h-screen flex-col bg-[#09090b] text-white">
      <header className="flex items-center justify-between border-b border-zinc-800 px-5 py-4">
        <div className="flex items-center gap-4">
          <button
            onClick={() => router.push("/dashboard")}
            className="text-zinc-400 hover:text-white"
            aria-label="Back to dashboard"
          >
            <ArrowLeft size={21} />
          </button>

          <h1 className="text-xl font-bold">
            Suno<span className="text-violet-400">AI</span>
          </h1>
        </div>

        <button
          onClick={handleLogout}
          className="flex items-center gap-2 text-sm text-zinc-400 hover:text-white"
        >
          <LogOut size={17} />
          Logout
        </button>
      </header>

      <section className="flex-1 overflow-y-auto px-4 py-8">
        <div className="mx-auto max-w-3xl space-y-8">
          {messages.length === 0 && (
            <div className="py-20 text-center">
              <Video size={35} className="mx-auto mb-5 text-red-500" />
              <h2 className="text-2xl font-semibold">
                Ask anything about this video
              </h2>
              <p className="mt-3 text-sm text-zinc-400">
                Your answers will be grounded in the video transcript.
              </p>
            </div>
          )}

          {messages.map((message) => (
            <div
              key={message.id}
              className={`flex ${
                message.role === "user" ? "justify-end" : "justify-start"
              }`}
            >
              <div className="max-w-[90%] sm:max-w-[85%]">
                <div
                  className={`whitespace-pre-wrap rounded-2xl px-5 py-4 text-sm leading-7 ${
                    message.role === "user"
                      ? "bg-violet-600 text-white"
                      : "border border-zinc-800 bg-zinc-900 text-zinc-200"
                  }`}
                >
                  {message.content}
                </div>

                {message.role === "assistant" &&
                  message.sources?.length ? (
                    <div className="mt-3 space-y-2">
                      <p className="text-xs font-semibold uppercase tracking-wider text-zinc-500">
                        Transcript sources
                      </p>

                      {message.sources.map((source) => (
                        <div
                          key={source.source_id}
                          className="rounded-lg border border-zinc-800 bg-zinc-950 p-3"
                        >
                          <div className="flex items-center justify-between gap-3">
                            <span className="text-xs font-semibold text-violet-400">
                              {source.source_id}
                            </span>

                            {source.youtube_url && (
                              <a
                                href={source.youtube_url}
                                target="_blank"
                                rel="noopener noreferrer"
                                className="flex items-center gap-1 text-xs text-zinc-400 hover:text-white"
                              >
                                {source.timestamp || "Watch source"}
                                <ExternalLink size={13} />
                              </a>
                            )}
                          </div>

                          {source.content && (
                            <p className="mt-2 text-xs leading-6 text-zinc-400">
                              {source.content}
                            </p>
                          )}
                        </div>
                      ))}
                    </div>
                  ) : null}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex items-center gap-3 text-sm text-zinc-400">
              <Loader2 size={18} className="animate-spin text-violet-400" />
              SunoAI is thinking...
            </div>
          )}

          <div ref={bottomRef} />
        </div>
      </section>

      <footer className="border-t border-zinc-800 bg-zinc-950 px-4 py-5">
        <div className="mx-auto max-w-3xl">
          {error && (
            <p role="alert" className="mb-3 rounded-lg bg-red-500/10 p-3 text-sm text-red-400">
              {error}
            </p>
          )}

          <form
            onSubmit={sendMessage}
            className="flex items-center gap-3 rounded-xl border border-zinc-700 bg-zinc-900 p-2"
          >
            <input
              value={question}
              onChange={(event) => setQuestion(event.target.value)}
              placeholder="Ask a question about your video..."
              className="min-w-0 flex-1 bg-transparent px-3 py-3 text-sm outline-none placeholder:text-zinc-500"
              disabled={loading}
            />

            <button
              type="submit"
              disabled={loading || !question.trim()}
              className="rounded-lg bg-violet-600 p-3 text-white hover:bg-violet-500 disabled:opacity-40"
              aria-label="Send message"
            >
              <Send size={18} />
            </button>
          </form>

          <p className="mt-3 text-center text-xs text-zinc-600">
            SunoAI answers using your video's transcript.
          </p>
        </div>
      </footer>
    </main>
  );
}
