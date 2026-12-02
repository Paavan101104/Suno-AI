
import re
from urllib.parse import urlparse, parse_qs

from youtube_transcript_api import YouTubeTranscriptApi
from app.services.transcript_cleaner import clean_transcript_segments


class InvalidYouTubeURLError(Exception):
    pass


class TranscriptNotAvailableError(Exception):
    pass


def extract_video_id(youtube_url: str) -> str:

    youtube_url = youtube_url.strip()

    # Accept a direct 11-character video ID
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", youtube_url):
        return youtube_url

    if "://" not in youtube_url:
        youtube_url = "https://" + youtube_url

    parsed_url = urlparse(youtube_url)

    hostname = parsed_url.hostname

    if not hostname:
        raise InvalidYouTubeURLError("Invalid YouTube URL")

    hostname = hostname.lower()

    allowed_domains = {
        "youtube.com",
        "www.youtube.com",
        "m.youtube.com",
        "music.youtube.com",
        "youtu.be",
        "www.youtu.be"
    }

    if hostname not in allowed_domains:
        raise InvalidYouTubeURLError("Unsupported video URL")

    video_id = None

    if hostname.endswith("youtu.be"):
        video_id = parsed_url.path.strip("/").split("/")[0]

    elif parsed_url.path == "/watch":
        video_id = parse_qs(parsed_url.query).get("v", [None])[0]

    else:
        path_parts = parsed_url.path.strip("/").split("/")

        if len(path_parts) >= 2 and path_parts[0] in {
            "shorts", "embed", "live"
        }:
            video_id = path_parts[1]

    if not video_id or not re.fullmatch(
        r"[A-Za-z0-9_-]{11}", video_id
    ):
        raise InvalidYouTubeURLError("Invalid YouTube video ID")

    return video_id


def get_video_transcript(
    youtube_url: str,
    language_code: str | None = None
):

    video_id = extract_video_id(youtube_url)

    youtube_api = YouTubeTranscriptApi()

    # Fetch all available caption tracks
    transcript_list = youtube_api.list(video_id)

    available_transcripts = list(transcript_list)

    if not available_transcripts:
        raise TranscriptNotAvailableError(
            "No captions are available for this video"
        )

    # Prefer manually created captions
    manual_transcripts = [
        transcript
        for transcript in available_transcripts
        if not transcript.is_generated
    ]

    # Fall back to auto-generated captions
    generated_transcripts = [
        transcript
        for transcript in available_transcripts
        if transcript.is_generated
    ]

    preferred_transcripts = (
        manual_transcripts + generated_transcripts
    )

    # Select a requested language if provided
    if language_code:
        selected_transcripts = [
            transcript
            for transcript in preferred_transcripts
            if transcript.language_code.lower()
            == language_code.lower()
        ]

        if not selected_transcripts:
            raise TranscriptNotAvailableError(
                f"Caption language '{language_code}' is unavailable"
            )

        selected_transcript = selected_transcripts[0]

    else:
        # Automatically select the best available caption track
        selected_transcript = preferred_transcripts[0]

    # Fetch the selected transcript
    fetched_transcript = selected_transcript.fetch()

    raw_segments = [
        {
            "text": snippet.text,
            "start": snippet.start,
            "duration": snippet.duration
        }
        for snippet in fetched_transcript
    ]
    segments = clean_transcript_segments(raw_segments)

    languages = [
        {
            "language": transcript.language,
            "language_code": transcript.language_code,
            "is_generated": transcript.is_generated,
            "is_translatable": transcript.is_translatable
        }
        for transcript in available_transcripts
    ]

    return {
        "video_id": video_id,
        "language": fetched_transcript.language,
        "language_code": fetched_transcript.language_code,
        "is_generated": fetched_transcript.is_generated,
        "available_languages": languages,
        "transcript": segments,
        "total_segments": len(segments)
    }
