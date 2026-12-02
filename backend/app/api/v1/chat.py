
import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import process_chat_message


logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/chat",
    tags=["Chat"],
)


@router.post(
    "/",
    response_model=ChatResponse,
    status_code=status.HTTP_200_OK,
)
def send_message(
    request: ChatRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        result = process_chat_message(
            conversation_id=request.conversation_id,
            user_id=current_user["id"],
            question=request.question,
        )

        return result

    except ValueError as error:
        message = str(error)

        if "not found" in message.lower() or "expired" in message.lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            )

        if "not ready" in message.lower():
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail=message,
            )

        if "empty" in message.lower():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=message,
            )

        if "no relevant transcript" in message.lower() or "no transcript" in message.lower():
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )

    except HTTPException:
        raise

    except Exception:
        logger.exception("Unexpected error while processing chat message.")

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to process your message. Please try again.",
        )
