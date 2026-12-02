
import logging

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import get_current_user
from app.schemas.conversation import (
    ConversationCreateRequest,
    ConversationResponse,
    ConversationDetailResponse,
    ConversationRenameRequest,
)
from app.services.conversation_service import (
    create_conversation,
    get_conversation,
    list_conversations,
    get_conversation_messages,
    delete_conversation,
    rename_conversation,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/conversations",
    tags=["Conversations"],
)


@router.post(
    "/",
    response_model=ConversationResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_new_conversation(
    request: ConversationCreateRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        return create_conversation(
            user_id=current_user["id"],
            video_id=request.video_id,
            response_language=request.response_language,
            title=request.title,
        )

    except ValueError as error:
        message = str(error)

        if "not found" in message.lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )

    except Exception:
        logger.exception(
            "Conversation creation failed for user %s",
            current_user["id"],
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to create conversation.",
        )


@router.get(
    "/",
    response_model=list[ConversationResponse],
)
def get_user_conversations(
    current_user: dict = Depends(get_current_user),
):
    try:
        return list_conversations(
            user_id=current_user["id"],
        )

    except Exception:
        logger.exception(
            "Failed to list conversations for user %s",
            current_user["id"],
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve conversations.",
        )


@router.get(
    "/{conversation_id}",
    response_model=ConversationDetailResponse,
)
def get_conversation_details(
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
):
    try:
        conversation = get_conversation(
            conversation_id=conversation_id,
            user_id=current_user["id"],
        )

        if not conversation:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found or expired.",
            )

        # Ownership has already been verified above.
        messages = get_conversation_messages(
            conversation_id=conversation_id,
        )

        return {
            "conversation": conversation,
            "messages": messages,
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Failed to retrieve conversation %s",
            conversation_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to retrieve conversation.",
        )


@router.patch(
    "/{conversation_id}/title",
    response_model=ConversationResponse,
)
def update_conversation_title(
    conversation_id: str,
    request: ConversationRenameRequest,
    current_user: dict = Depends(get_current_user),
):
    try:
        return rename_conversation(
            conversation_id=conversation_id,
            user_id=current_user["id"],
            title=request.title.strip(),
        )

    except ValueError as error:
        message = str(error)

        if "not found" in message.lower() or "expired" in message.lower():
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=message,
            )

        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message,
        )

    except Exception:
        logger.exception(
            "Failed to rename conversation %s",
            conversation_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to rename conversation.",
        )


@router.delete(
    "/{conversation_id}",
    status_code=status.HTTP_200_OK,
)
def remove_conversation(
    conversation_id: str,
    current_user: dict = Depends(get_current_user),
):
    try:
        deleted = delete_conversation(
            conversation_id=conversation_id,
            user_id=current_user["id"],
        )

        if not deleted:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Conversation not found.",
            )

        return {
            "message": "Conversation deleted successfully.",
        }

    except HTTPException:
        raise

    except Exception:
        logger.exception(
            "Failed to delete conversation %s",
            conversation_id,
        )

        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Unable to delete conversation.",
        )
