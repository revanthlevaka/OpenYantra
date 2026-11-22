"""
proxy.py -- OpenYantra Transparent Local Memory Gateway (v6.3.0)
Universal zero-friction reverse proxy for AI coding tools and LLMs.
Intercepts OpenAI-compatible completions, performs sub-millisecond
Just-In-Time (JIT) memory injection via VidyaKosha centroid routing,
and asynchronously harvests conversational insights into OpenYantra.
"""

from __future__ import annotations

import asyncio
import json
import logging
import os
import re
import sys
import time
from typing import Any, AsyncGenerator, Dict, List, Optional, Tuple
from pathlib import Path

try:
    from fastapi import FastAPI, Request, Response, HTTPException
    from fastapi.responses import StreamingResponse, JSONResponse, HTMLResponse
    import httpx
    import uvicorn
    _GATEWAY_AVAILABLE = True
except ImportError:
    _GATEWAY_AVAILABLE = False

from openyantra.core import OpenYantra, detect_active_project
from openyantra.yantra_sutra import estimate_tokens

logger = logging.getLogger("openyantra.gateway")
VERSION = "6.3.0"

# Architectural decision indicators for passive harvesting
DECISION_PATTERNS = [
    re.compile(r"(?:we (?:will|have|should|must|agreed to|decided to)|decided to|switching to|switched to|chosen to|rule:|architecture decision:?)\s+([^\n.]+)", re.IGNORECASE),
    re.compile(r"(?:created task|todo|open loop:?)\s+([^\n.]+)", re.IGNORECASE),
]


def extract_user_prompt(messages: List[Dict[str, Any]]) -> str:
    """Extracts the most recent user turn from a messages list."""
    if not messages:
        return ""
    for msg in reversed(messages):
        if msg.get("role") == "user":
            content = msg.get("content")
            if isinstance(content, str):
                return content.strip()
            elif isinstance(content, list):
                # Handle multimodal content blocks
                text_parts = [
                    part.get("text", "").strip() for part in content
                    if isinstance(part, dict) and part.get("type") == "text"
                ]
                return " ".join(p for p in text_parts if p).strip()
    return ""


def inject_memory_context(
    messages: List[Dict[str, Any]],
    memory_markdown: str,
    marker_tag: str = "yantra_memory"
) -> List[Dict[str, Any]]:
    """
    Injects compiled memory context into the messages array.
    If a system prompt exists, injects into it; otherwise prepends a system message.
    """
    if not memory_markdown or not memory_markdown.strip():
        return messages

    block = (
        f"\n\n<{marker_tag}>\n"
        f"<!-- OpenYantra Persistent Ground Truth Memory -->\n"
        f"{memory_markdown.strip()}\n"
        f"</{marker_tag}>\n"
    )

    enriched = [dict(m) for m in messages]
    system_idx = -1
    for idx, msg in enumerate(enriched):
        if msg.get("role") == "system":
            system_idx = idx
            break

    if system_idx >= 0:
        existing_content = enriched[system_idx].get("content", "")
        if isinstance(existing_content, str):
            enriched[system_idx]["content"] = existing_content + block
        elif isinstance(existing_content, list):
            enriched[system_idx]["content"] = list(existing_content) + [{"type": "text", "text": block}]
    else:
        enriched.insert(0, {
            "role": "system",
            "content": f"You are equipped with local-first persistent memory.\n{block}"
        })

    return enriched


class YantraGateway:
    """
    Universal OpenAI-compatible Local Reverse Proxy Gateway.
    Sits between client IDEs (Cursor, Claude Code, Cline, Aider) and upstream LLM providers.
    """

    def __init__(
        self,
        oy: OpenYantra,
        upstream_url: Optional[str] = None,
        default_budget: int = 512,
        enable_harvesting: bool = True,
        host: str = "127.0.0.1",
        port: int = 7332,
    ):
        if not _GATEWAY_AVAILABLE:
            raise ImportError(
                "OpenYantra Gateway requires fastapi, uvicorn, and httpx: "
                "pip install openyantra[ui,full]"
            )
        self.oy = oy
        self.host = host
        self.port = port
        self.default_budget = default_budget
        self.enable_harvesting = enable_harvesting
        self.upstream_url = (
            upstream_url
            or os.environ.get("OPENYANTRA_UPSTREAM_URL")
            or "https://api.openai.com/v1"
        ).rstrip("/")

        self.app = FastAPI(
            title="OpenYantra Memory Gateway",
            description="Transparent local memory injection and harvesting proxy",
            version=VERSION,
            docs_url=None,
            redoc_url=None,
        )
        self._setup_routes()

    def _setup_routes(self):
        @self.app.get("/")
        async def root():
            return HTMLResponse(content=self._get_landing_html())

        @self.app.get("/health")
        @self.app.get("/v1/health")
        async def health():
            active_proj = detect_active_project() or "General"
            h = self.oy.health_check()
            return {
                "status": "healthy",
                "service": "openyantra-gateway",
                "version": VERSION,
                "upstream": self.upstream_url,
                "chitrapat": str(self.oy.path),
                "active_project": active_proj,
                "open_loops_count": h.get("open_loops", 0),
                "inbox_pending": h.get("inbox_pending", 0),
                "budget_tokens": self.default_budget,
            }

        @self.app.get("/models")
        @self.app.get("/v1/models")
        async def get_models(request: Request):
            return await self._proxy_models(request)

        @self.app.post("/chat/completions")
        @self.app.post("/v1/chat/completions")
        async def chat_completions(request: Request):
            return await self._handle_chat_completions(request)

    async def _proxy_models(self, request: Request) -> JSONResponse:
        """Proxies /v1/models to upstream or returns OpenYantra model manifest."""
        headers = dict(request.headers)
        headers.pop("host", None)

        try:
            async with httpx.AsyncClient(timeout=4.0) as client:
                resp = await client.get(f"{self.upstream_url}/models", headers=headers)
                if resp.status_code == 200:
                    data = resp.json()
                    # Inject OpenYantra virtual models
                    models_list = data.get("data", [])
                    models_list.insert(0, {
                        "id": "openyantra-memory-proxy",
                        "object": "model",
                        "owned_by": "openyantra",
                        "permission": []
                    })
                    return JSONResponse(content=data)
        except Exception:
            logger.debug("Upstream /models query failed or timed out; returning fallback.")

        # Fallback manifest
        return JSONResponse(content={
            "object": "list",
            "data": [
                {"id": "openyantra-memory-proxy", "object": "model", "owned_by": "openyantra"},
                {"id": "claude-3-5-sonnet", "object": "model", "owned_by": "anthropic"},
                {"id": "gpt-4o", "object": "model", "owned_by": "openai"},
                {"id": "apple-fm", "object": "model", "owned_by": "apple"},
            ]
        })

    async def _handle_chat_completions(self, request: Request) -> Response:
        """Main chat completion interception and streaming proxy."""
        body_bytes = await request.body()
        try:
            payload = json.loads(body_bytes.decode("utf-8"))
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"Invalid JSON payload: {e}")

        # Check bypass header
        bypass = request.headers.get("X-Yantra-Bypass", "").lower() in ("true", "1", "yes")
        budget = int(request.headers.get("X-Yantra-Budget", self.default_budget))
        project_scope = request.headers.get("X-Project-Scope") or detect_active_project()

        messages = payload.get("messages", [])
        user_prompt = extract_user_prompt(messages)

        memory_injected = False
        injected_tokens = 0

        # Perform Just-In-Time memory routing and injection
        if not bypass and user_prompt and hasattr(self.oy, "compile_context"):
            try:
                start_t = time.perf_counter()
                compiled = self.oy.compile_context(
                    query_text=user_prompt,
                    budget=budget,
                    auto_route=True,
                    top_k_routes=2,
                    project_scope=project_scope
                )
                elapsed_ms = (time.perf_counter() - start_t) * 1000
                markdown_ctx = compiled.get("markdown", "")
                if markdown_ctx:
                    payload["messages"] = inject_memory_context(messages, markdown_ctx)
                    memory_injected = True
                    injected_tokens = compiled.get("tokens", 0)
                    logger.info(
                        f"[Gateway] JIT memory injected ({injected_tokens} tokens, {elapsed_ms:.1f}ms) "
                        f"for query: {user_prompt[:50]!r}"
                    )
            except Exception as e:
                logger.warning(f"[Gateway] JIT context injection failed: {e}")

        # Forward to upstream
        is_stream = payload.get("stream", False)
        headers = dict(request.headers)
        headers.pop("host", None)
        headers.pop("content-length", None)

        upstream_endpoint = f"{self.upstream_url}/chat/completions"

        if is_stream:
            return await self._stream_upstream(
                upstream_endpoint, payload, headers, user_prompt, project_scope
            )
        else:
            return await self._call_upstream_unary(
                upstream_endpoint, payload, headers, user_prompt, project_scope
            )

    async def _stream_upstream(
        self,
        endpoint: str,
        payload: dict,
        headers: dict,
        user_prompt: str,
        project_scope: Optional[str]
    ) -> StreamingResponse:
        """Streams response tokens transparently and collects turn text for async harvesting."""
        client = httpx.AsyncClient(timeout=120.0)
        req = client.build_request("POST", endpoint, json=payload, headers=headers)
        r = await client.send(req, stream=True)

        if r.status_code != 200:
            error_body = await r.aread()
            await r.aclose()
            await client.aclose()
            return Response(content=error_body, status_code=r.status_code, media_type="application/json")

        collected_chunks: List[str] = []

        async def token_generator() -> AsyncGenerator[bytes, None]:
            try:
                async for chunk in r.aiter_bytes():
                    collected_chunks.append(chunk.decode("utf-8", errors="ignore"))
                    yield chunk
            finally:
                await r.aclose()
                await client.aclose()
                # Run harvesting in background
                if self.enable_harvesting:
                    asyncio.create_task(
                        self._async_harvest_streamed_turn(
                            user_prompt, "".join(collected_chunks), project_scope
                        )
                    )

        resp_headers = {
            "Content-Type": "text/event-stream",
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Yantra-Injected": "true",
        }
        return StreamingResponse(token_generator(), headers=resp_headers)

    async def _call_upstream_unary(
        self,
        endpoint: str,
        payload: dict,
        headers: dict,
        user_prompt: str,
        project_scope: Optional[str]
    ) -> Response:
        """Executes unary request and harvests response."""
        async with httpx.AsyncClient(timeout=120.0) as client:
            resp = await client.post(endpoint, json=payload, headers=headers)
            body = resp.content

            if resp.status_code == 200 and self.enable_harvesting:
                try:
                    res_json = resp.json()
                    choices = res_json.get("choices", [])
                    if choices:
                        assistant_msg = choices[0].get("message", {}).get("content", "")
                        asyncio.create_task(
                            self._async_harvest_turn(user_prompt, assistant_msg, project_scope)
                        )
                except Exception:
                    pass

            return Response(
                content=body,
                status_code=resp.status_code,
                headers={"Content-Type": resp.headers.get("Content-Type", "application/json")},
            )

    async def _async_harvest_streamed_turn(
        self, user_prompt: str, raw_stream: str, project_scope: Optional[str]
    ):
        """Extracts assistant text from raw SSE stream and harvests insights."""
        assistant_text = ""
        for line in raw_stream.split("\n"):
            line = line.strip()
            if line.startswith("data: ") and line != "data: [DONE]":
                try:
                    chunk_json = json.loads(line[6:])
                    choices = chunk_json.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            assistant_text += content
                except Exception:
                    continue

        if assistant_text:
            await self._async_harvest_turn(user_prompt, assistant_text, project_scope)

    async def _async_harvest_turn(
        self, user_prompt: str, assistant_response: str, project_scope: Optional[str]
    ):
        """Passively extracts decisions and updates Session Log."""
        if not user_prompt or not assistant_response:
            return

        decisions_found: List[str] = []
        combined_text = f"User: {user_prompt}\nAssistant: {assistant_response}"

        for pattern in DECISION_PATTERNS:
            for match in pattern.finditer(combined_text):
                clean_decision = match.group(1).strip()
                if len(clean_decision) >= 6:
                    decisions_found.append(clean_decision)

        if decisions_found:
            try:
                # Log to session log via OpenYantra
                proj_tag = f"Project: {project_scope}" if project_scope else ""
                self.oy.log_session(
                    topics=[user_prompt[:80]],
                    decisions=decisions_found[:3],
                    notes=f"Passively harvested by YantraGateway. {proj_tag}".strip()
                )
                logger.info(f"[Gateway] Harvested {len(decisions_found)} decision(s) into Session Log")
            except Exception as e:
                logger.debug(f"[Gateway] Passive harvest logging failed: {e}")

    def _get_landing_html(self) -> str:
        """HTML Dashboard for Yantra Gateway."""
        active_proj = detect_active_project() or "General"
        return f"""<!DOCTYPE html>
<html>
<head>
    <title>OpenYantra Gateway (:7332)</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; background: #0f111a; color: #f0f0f0; margin: 0; padding: 40px; line-height: 1.6; }}
        .card {{ background: #1a1c29; border: 1px solid #2d3148; border-radius: 12px; padding: 24px; max-width: 720px; margin: 0 auto; box-shadow: 0 8px 24px rgba(0,0,0,0.4); }}
        h1 {{ color: #a78bfa; margin-top: 0; display: flex; align-items: center; gap: 10px; font-size: 24px; }}
        .status {{ display: inline-block; padding: 4px 10px; border-radius: 6px; background: #064e3b; color: #34d399; font-weight: bold; font-size: 13px; margin-bottom: 16px; }}
        code {{ background: #0b0c13; padding: 2px 6px; border-radius: 4px; color: #f472b6; font-family: ui-monospace, Menlo, Consolas, monospace; }}
        pre {{ background: #0b0c13; padding: 14px; border-radius: 8px; border: 1px solid #222538; overflow-x: auto; color: #93c5fd; }}
        .badge {{ background: #374151; color: #e5e7eb; padding: 2px 8px; border-radius: 12px; font-size: 12px; }}
    </style>
</head>
<body>
    <div class="card">
        <h1>⚡ OpenYantra Memory Gateway <span class="badge">v{VERSION}</span></h1>
        <div class="status">● OPERATIONAL & LISTENING ON :{self.port}</div>
        <p>Your local zero-friction cognitive memory proxy. Automatically injects pertinent active context and harvests decisions with <strong>sub-millisecond routing</strong>.</p>
        
        <h3>🔌 1-Minute Setup for Cursor, Claude Code & Cline</h3>
        <p>In your AI client's model settings, configure the custom OpenAI Base URL:</p>
        <pre>Base URL: http://127.0.0.1:{self.port}/v1
API Key:  (Any string, e.g. "yantra")</pre>

        <h3>Active State</h3>
        <ul>
            <li><strong>Chitrapat:</strong> <code>{self.oy.path}</code></li>
            <li><strong>Active Workspace Project:</strong> <code>{active_proj}</code></li>
            <li><strong>Upstream Provider:</strong> <code>{self.upstream_url}</code></li>
            <li><strong>Default Budget:</strong> <code>{self.default_budget} tokens</code></li>
        </ul>
    </div>
</body>
</html>"""

    def run(self):
        """Runs the Uvicorn gateway server synchronously."""
        uvicorn.run(self.app, host=self.host, port=self.port, log_level="info")
