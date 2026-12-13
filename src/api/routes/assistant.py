from __future__ import annotations

import time
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request, status

from src.agent.graph import run_agent
from src.api import auth, storage
from src.api.schemas import AskRequest, NewConversationRequest
from src.config import get_settings
from src.permissions.db import log_audit_event
from src.permissions.rbac import UserContext
from src.schemas import AgentResult

router = APIRouter(prefix="/assistant", tags=["assistant"])


def _result_payload(result: AgentResult, elapsed: float) -> dict[str, Any]:
    payload = result.model_dump()
    payload["latency_seconds"] = round(elapsed, 3)
    return payload


@router.get("/conversations")
def conversations(user: UserContext = Depends(auth.current_user)) -> list[dict[str, Any]]:
    return storage.list_conversations(user.user_id)


@router.post("/conversations", status_code=status.HTTP_201_CREATED)
def create_conversation(
    payload: NewConversationRequest,
    user: UserContext = Depends(auth.current_user),
) -> dict[str, Any]:
    return storage.create_conversation(user.user_id, payload.title)


@router.delete("/conversations/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_conversation(
    conversation_id: str,
    user: UserContext = Depends(auth.current_user),
) -> None:
    settings = get_settings()
    if storage.get_conversation(user.user_id, conversation_id, settings) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation introuvable")
    storage.delete_conversation(conversation_id, settings)


@router.get("/conversations/{conversation_id}/messages")
def messages(
    conversation_id: str,
    user: UserContext = Depends(auth.current_user),
) -> list[dict[str, Any]]:
    settings = get_settings()
    if storage.get_conversation(user.user_id, conversation_id, settings) is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation introuvable")
    return storage.list_messages(conversation_id, settings)


@router.post("/ask")
def ask(
    payload: AskRequest,
    request: Request,
    user: UserContext = Depends(auth.current_user),
) -> dict[str, Any]:
    settings = get_settings()
    question = payload.question.strip()
    if not question:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Question vide")
    conversation_id = payload.conversation_id
    if conversation_id:
        if storage.get_conversation(user.user_id, conversation_id, settings) is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Conversation introuvable")
    else:
        conversation = storage.create_conversation(user.user_id, question[:70])
        conversation_id = conversation["id"]
    started = time.perf_counter()
    try:
        result = run_agent(user.user_id, question, settings=settings)
    except Exception as exc:
        log_audit_event(
            user_id=user.user_id,
            action="question_asked",
            detail=question[:500],
            allowed=False,
            metadata={"error": str(exc)[:300], "ip": auth.client_ip(request)},
            settings=settings,
        )
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="Le service RAG est indisponible") from exc
    elapsed = time.perf_counter() - started
    storage.add_message(conversation_id, "user", question, {}, settings)
    response_payload = _result_payload(result, elapsed)
    storage.add_message(conversation_id, "assistant", result.answer, response_payload, settings)
    storage.touch_conversation(conversation_id, settings)
    log_audit_event(
        user_id=user.user_id,
        action="question_asked",
        detail=question[:500],
        allowed=not result.refused,
        metadata={
            "conversation_id": conversation_id,
            "citations": len(result.citations),
            "refused": result.refused,
            "latency_seconds": round(elapsed, 3),
            "ip": auth.client_ip(request),
        },
        settings=settings,
    )
    return {"conversation_id": conversation_id, "result": response_payload}
