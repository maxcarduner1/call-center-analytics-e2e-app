"""
Router for Databricks Agent Assistant integration.
Streams responses from a Databricks Model Serving agent endpoint using SSE.
"""
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import List, Optional
import os
import requests
import logging

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/agent", tags=["agent"])


class Message(BaseModel):
    role: str
    content: str


class AgentRequest(BaseModel):
    messages: List[Message]


def _get_databricks_token() -> str:
    """
    Return a bearer token for the Databricks agent endpoint.
    Prefers an explicit DATABRICKS_TOKEN env var; otherwise performs an
    OAuth client-credentials flow with the configured service principal.
    """
    token = os.getenv("DATABRICKS_TOKEN")
    if token:
        return token

    client_id = os.getenv("DATABRICKS_CLIENT_ID")
    client_secret = os.getenv("DATABRICKS_CLIENT_SECRET")
    databricks_host = os.getenv("DATABRICKS_HOST")

    if not all([client_id, client_secret, databricks_host]):
        raise HTTPException(
            status_code=500,
            detail="Databricks credentials not configured",
        )

    token_url = f"{databricks_host}/oidc/v1/token"
    token_response = requests.post(
        token_url,
        data={"grant_type": "client_credentials", "scope": "all-apis"},
        auth=(client_id, client_secret),
    )

    if token_response.status_code != 200:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to get auth token: {token_response.text}",
        )

    return token_response.json()["access_token"]


@router.post("/chat")
async def chat_with_agent(request: AgentRequest):
    """
    Stream responses from the Databricks Agent endpoint back to the client
    using Server-Sent Events (SSE).

    Reference: https://docs.databricks.com/aws/en/generative-ai/agent-framework/query-agent
    """
    try:
        agent_endpoint = os.getenv("DATABRICKS_AGENT_ENDPOINT")
        if not agent_endpoint:
            raise HTTPException(
                status_code=500,
                detail="DATABRICKS_AGENT_ENDPOINT not configured",
            )

        databricks_token = _get_databricks_token()

        # Build request in Databricks ResponsesAgent format with streaming enabled
        agent_request = {
            "input": [
                {"role": msg.role, "content": msg.content}
                for msg in request.messages
            ],
            "stream": True,
        }

        logger.info(f"Sending streaming request to agent: {agent_endpoint}")

        headers = {
            "Authorization": f"Bearer {databricks_token}",
            "Content-Type": "application/json",
        }

        # Open a streaming connection to the Databricks endpoint
        upstream = requests.post(
            agent_endpoint,
            headers=headers,
            json=agent_request,
            stream=True,
            timeout=120,
        )

        if upstream.status_code != 200:
            error_body = upstream.text
            logger.error(
                f"Agent request failed: {upstream.status_code} - {error_body}"
            )
            raise HTTPException(
                status_code=upstream.status_code,
                detail=f"Agent request failed: {error_body}",
            )

        # Forward the SSE stream from Databricks to the client
        def event_stream():
            try:
                for line in upstream.iter_lines(decode_unicode=True):
                    if line is not None:
                        yield line + "\n"
            finally:
                upstream.close()

        return StreamingResponse(
            event_stream(),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "X-Accel-Buffering": "no",
            },
        )

    except HTTPException:
        raise
    except Exception as e:
        logger.exception("Unexpected error in agent chat")
        raise HTTPException(status_code=500, detail=str(e))
