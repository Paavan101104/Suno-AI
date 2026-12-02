
import { Suspense } from "react";
import ChatClient from "./chat-client";

interface ChatPageProps {
  params: Promise<{
    conversationId: string;
  }>;
}

async function ChatContent({ params }: ChatPageProps) {
  // Runtime params are accessed inside the Suspense boundary.
  const { conversationId } = await params;

  return <ChatClient conversationId={conversationId} />;
}

export default function ChatPage({ params }: ChatPageProps) {
  return (
    <Suspense
      fallback={
        <main className="flex min-h-screen items-center justify-center bg-[#09090b] text-zinc-300">
          Loading your conversation...
        </main>
      }
    >
      <ChatContent params={params} />
    </Suspense>
  );
}
