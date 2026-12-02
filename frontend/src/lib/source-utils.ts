
export interface TranscriptSource {
  source_id: string;
  start_time: number;
  end_time: number;
  timestamp: string;
  youtube_url: string;
  content?: string;
}

export function formatTimestamp(seconds: number): string {
  const total = Math.floor(seconds);

  const hours = Math.floor(total / 3600);
  const minutes = Math.floor((total % 3600) / 60);
  const remainingSeconds = total % 60;

  const mm = String(minutes).padStart(2, "0");
  const ss = String(remainingSeconds).padStart(2, "0");

  return hours > 0
    ? `${String(hours).padStart(2, "0")}:${mm}:${ss}`
    : `${mm}:${ss}`;
}

export function getCleanAnswer(answer: string): string {
  return answer.replace(/\[S\d+\]/g, "").replace(/\s{2,}/g, " ").trim();
}

export function getCitedSources(
  answer: string,
  sources: TranscriptSource[]
): TranscriptSource[] {
  const citedIds = new Set(
    [...answer.matchAll(/\[(S\d+)\]/g)].map((match) => match[1])
  );

  return sources.filter((source) =>
    citedIds.has(source.source_id)
  );
}

export function getYouTubeTimestampUrl(
  source: TranscriptSource
): string {
  const url = new URL(source.youtube_url);
  url.searchParams.set("t", `${Math.floor(source.start_time)}s`);
  return url.toString();
}
