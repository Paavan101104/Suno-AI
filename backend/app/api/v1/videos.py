
from fastapi import (
    APIRouter,
    HTTPException,
    BackgroundTasks,
    Depends
)

from app.core.security import get_current_user

from app.database.connection import get_supabase_client
from app.database.repository import create_video,update_video_status

from app.schemas.video import (
    VideoTranscriptRequest,
    VideoTranscriptResponse,
    VideoIngestionRequest,
    VideoIngestionResponse,
    VideoStatusResponse
)

from app.services.chunking_service import chunk_transcript

from app.services.transcript_service import (
    get_video_transcript,
    extract_video_id,
    InvalidYouTubeURLError,
    TranscriptNotAvailableError
)

from app.workers.video_ingestion import process_video_ingestion


router = APIRouter(
    prefix="/videos",
    tags=["Videos"]
)


# --------------------------------------------------
# 1. TRANSCRIPT PREVIEW ENDPOINT
# --------------------------------------------------

@router.post(
    "/transcript",
    response_model=VideoTranscriptResponse
)
def extract_transcript(
    request: VideoTranscriptRequest
):
    try:
        result = get_video_transcript(
            youtube_url=request.youtube_url,
            language_code=request.language_code
        )

        chunks = chunk_transcript(
            segments=result["transcript"],
            video_id=result["video_id"],
            language_code=result["language_code"],
            chunk_size=400,
            chunk_overlap=80
        )

        result["chunks"] = chunks

        return result

    except InvalidYouTubeURLError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except TranscriptNotAvailableError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail="Transcript extraction failed."
        )


# --------------------------------------------------
# 2. VIDEO INGESTION ENDPOINT
# --------------------------------------------------


@router.post(
    "/",
    response_model=VideoIngestionResponse,
    status_code=202
)
def ingest_video(
    request: VideoIngestionRequest,
    background_tasks: BackgroundTasks,
    current_user: dict = Depends(get_current_user)
):
    try:
        youtube_video_id = extract_video_id(request.youtube_url)

        if not youtube_video_id:
            raise HTTPException(
                status_code=400,
                detail="Invalid YouTube URL."
            )

        client = get_supabase_client()
        user_id = current_user["id"]

        # Check whether this user has already submitted this video.
        existing_response = (
            client.table("videos")
            .select("*")
            .eq("user_id", user_id)
            .eq("youtube_video_id", youtube_video_id)
            .limit(1)
            .execute()
        )

        if existing_response.data:
            video = existing_response.data[0]
            video_id = video["id"]
            current_status = video["status"]

            # Reuse an already processed video.
            if current_status == "ready":
                return {
                    "video_id": video_id,
                    "youtube_video_id": youtube_video_id,
                    "status": "ready",
                    "message": "Video already processed. Reusing existing transcript."
                }

            # Don't start duplicate background ingestion.
            if current_status in ["pending", "extracting", "chunking", "embedding"]:
                return {
                    "video_id": video_id,
                    "youtube_video_id": youtube_video_id,
                    "status": current_status,
                    "message": "Video processing is already in progress."
                }

            # Retry a previously failed ingestion.
            if current_status == "failed":
                update_video_status(
                    video_id=video_id,
                    status="pending",
                    error_message=None
                )

        else:
            # Create a new video record.
            video = create_video(
                user_id=user_id,
                video_data={
                    "video_id": youtube_video_id,
                    "youtube_url": request.youtube_url,
                }
            )

            video_id = video["id"]

        # Start ingestion only for a new or previously failed video.
        background_tasks.add_task(
            process_video_ingestion,
            video_id,
            request.youtube_url,
            request.language_code
        )

        return {
            "video_id": video_id,
            "youtube_video_id": youtube_video_id,
            "status": "pending",
            "message": "Video ingestion started successfully."
        }

    except HTTPException:
        raise

    except Exception as error:
        import logging
        logging.exception("Video ingestion request failed")

        raise HTTPException(
            status_code=500,
            detail=f"Unable to start video ingestion: {str(error)}"
        )



# --------------------------------------------------
# 3. VIDEO INGESTION STATUS ENDPOINT
# --------------------------------------------------

@router.get(
    "/{video_id}/status",
    response_model=VideoStatusResponse
)
def get_video_status(
    video_id: str,
    current_user: dict = Depends(get_current_user)
):
    client = get_supabase_client()

    response = (
        client.table("videos")
        .select(
            "id, user_id, youtube_video_id, status, error_message"
        )
        .eq("id", video_id)
        .eq("user_id", current_user["id"])
        .limit(1)
        .execute()
    )

    video = response.data[0] if response.data else None

    if not video:
        raise HTTPException(
            status_code=404,
            detail="Video not found."
        )

    return {
        "video_id": video["id"],
        "youtube_video_id": video["youtube_video_id"],
        "status": video["status"],
        "error_message": video.get("error_message")
    }
