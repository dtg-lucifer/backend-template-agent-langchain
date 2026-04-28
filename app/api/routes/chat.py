"""
Chat routes — the main agent interaction endpoint.

POST /api/v1/chat          — send a message, get an agent response
GET  /api/v1/chat/history  — get rolling chat history from Redis
DELETE /api/v1/chat/history — clear chat history
"""

from fastapi import APIRouter, Depends, HTTPException
from app.core.auth import get_backend_client, get_current_user_id
from app.services.backend_client import BackendClient
from app.services.context_builder import build_user_context
from app.services.chat_history import load_history, save_message, clear_history
from app.agent.executor import run_agent
from app.prompts.system_prompt import build_system_prompt
from app.schemas.requests import SendMessageRequest, SendMessageResponse
from app.core.logger import logger

router = APIRouter(prefix="/chat", tags=["Chat"])


@router.post("", response_model=SendMessageResponse)
async def chat(
    body: SendMessageRequest,
    client: BackendClient = Depends(get_backend_client),
):
    """
    Main agent chat endpoint.

    Flow:
      1. Resolve user ID from Bearer token (via backend GET /auth/me)
      2. Fetch live user context in parallel (profile, state, etc.)
      3. Load rolling chat history from Redis
      4. Build dynamic system prompt with injected context
      5. Run LangChain agent (may call tools)
      6. Save both messages to Redis history
      7. Return agent response

    Extend the context fetching in context_builder.py and the
    system prompt in prompts/system_prompt.py for your use case.
    """
    # 1. Resolve user
    user_id = await get_current_user_id(client)
    logger.info("Chat request", user_id=user_id, preview=body.message[:80])

    # 2. Build context (parallel fetches from backend)
    ctx = await build_user_context(client)

    # 3. Load history
    history = await load_history(user_id)

    # 4. Build system prompt
    system_prompt = build_system_prompt(ctx)

    # 5. Run agent
    try:
        response = await run_agent(
            client=client,
            system_prompt=system_prompt,
            user_message=body.message,
            chat_history=history,
        )
    except Exception as e:
        logger.error("Agent run failed", user_id=user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Agent encountered an error. Please try again.")

    # 6. Persist to Redis
    await save_message(user_id, "human", body.message)
    await save_message(user_id, "ai", response)

    logger.info("Chat response sent", user_id=user_id, preview=response[:80])

    return SendMessageResponse(data={
        "message": response,
        "userId": user_id,
    })


@router.get("/history")
async def get_chat_history(
    client: BackendClient = Depends(get_backend_client),
):
    """
    Returns the user's recent chat history from Redis.
    Messages are returned in chronological order (oldest first).
    """
    user_id = await get_current_user_id(client)
    history = await load_history(user_id)

    messages = [
        {
            "role": "user" if msg.__class__.__name__ == "HumanMessage" else "assistant",
            "content": msg.content,
        }
        for msg in history
    ]

    return {"success": True, "data": {"messages": messages}}


@router.delete("/history")
async def delete_chat_history(
    client: BackendClient = Depends(get_backend_client),
):
    """Clears the user's chat history from Redis."""
    user_id = await get_current_user_id(client)
    await clear_history(user_id)
    return {"success": True, "message": "Chat history cleared."}
