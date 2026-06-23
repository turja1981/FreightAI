"""
MCP client bridge — connects FreightAI agents to the ERP MCP server.

The ERP MCP server (erp_service.mcp_server) exposes 10 tools across 4 domains:
  Claims    : submit_freight_claim, get_claim_by_id, list_erp_claims, update_claim_status
  SLA       : lookup_vendor_sla, search_sla_policies, check_claim_eligibility
  Inventory : get_inventory_by_sku, search_inventory_by_name, list_inventory
  POs       : get_purchase_order, list_purchase_orders

Public interface (sync wrappers — safe to call from LangGraph sync nodes):
  run_mcp_tool_loop(messages, model_alias, system_prompt, max_tokens)
    → (final_text, input_tokens, output_tokens)
  call_mcp_tool(tool_name, arguments) → str | None

Both raise RuntimeError on failure. Callers should catch and fall back.

Async-sync bridge: asyncio.run() is called in a ThreadPoolExecutor to avoid
conflicting with the FastAPI event loop that may be running in the outer frame.
"""
import asyncio
import concurrent.futures
import json
import os
import sys
from typing import Any, Optional

import litellm

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

from backend.core.llm import _call_kwargs, _resolve_model

litellm.suppress_debug_info = True


def _server_params() -> StdioServerParameters:
    return StdioServerParameters(
        command=sys.executable,
        args=["-m", "erp_service.mcp_server"],
        env={**os.environ},
    )


def _tools_to_litellm(tools: list) -> list[dict]:
    """Convert MCP tool descriptors to LiteLLM/OpenAI function-calling format."""
    result = []
    for t in tools:
        schema = t.inputSchema if isinstance(t.inputSchema, dict) else {"type": "object", "properties": {}}
        result.append({
            "type": "function",
            "function": {
                "name": t.name,
                "description": t.description or "",
                "parameters": schema,
            },
        })
    return result


def _extract_text(content: list) -> str:
    """Join all TextContent blocks from an MCP tool result."""
    parts = []
    for block in content or []:
        if hasattr(block, "text"):
            parts.append(block.text)
        else:
            parts.append(str(block))
    return " ".join(parts)


async def _async_run_tool_loop(
    messages: list[dict],
    model: str,
    extra_kwargs: dict,
    max_tokens: int,
) -> tuple[str, int, int]:
    """Core async LLM→tool→LLM loop over MCP stdio transport."""
    total_in = 0
    total_out = 0

    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            tools_result = await session.list_tools()
            tools = _tools_to_litellm(tools_result.tools)

            # Cap iterations to prevent runaway loops
            for _ in range(10):
                response = await litellm.acompletion(
                    model=model,
                    messages=messages,
                    tools=tools,
                    tool_choice="auto",
                    max_tokens=max_tokens,
                    **extra_kwargs,
                )
                usage = response.usage or {}
                total_in += getattr(usage, "prompt_tokens", 0) or 0
                total_out += getattr(usage, "completion_tokens", 0) or 0

                choice = response.choices[0]
                assistant_msg = choice.message
                tool_calls = assistant_msg.tool_calls or []

                # Append assistant turn (preserve tool_calls for tracking)
                messages.append({
                    "role": "assistant",
                    "content": assistant_msg.content,
                    "tool_calls": [tc.model_dump() for tc in tool_calls],
                })

                if not tool_calls:
                    return (assistant_msg.content or "").strip(), total_in, total_out

                for tc in tool_calls:
                    fn = tc.function
                    try:
                        args = json.loads(fn.arguments) if isinstance(fn.arguments, str) else (fn.arguments or {})
                    except (json.JSONDecodeError, TypeError):
                        args = {}
                    tool_result = await session.call_tool(fn.name, args)
                    messages.append({
                        "role": "tool",
                        "tool_call_id": tc.id,
                        "content": _extract_text(tool_result.content),
                    })

    return "", total_in, total_out


async def _async_call_tool(tool_name: str, arguments: dict) -> Optional[str]:
    """Single direct MCP tool call — no LLM involved."""
    async with stdio_client(_server_params()) as (read, write):
        async with ClientSession(read, write) as session:
            await session.initialize()
            result = await session.call_tool(tool_name, arguments)
            text = _extract_text(result.content)
            return text or None


def _run_in_thread(coro: Any) -> Any:
    """Execute an async coroutine in a fresh event loop inside a thread pool."""
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        future = pool.submit(asyncio.run, coro)
        return future.result()


def run_mcp_tool_loop(
    messages: list[dict],
    model_alias: str = "light",
    system_prompt: str = "",
    max_tokens: int = 1024,
) -> tuple[str, int, int]:
    """
    Sync entry point: run a full LLM + MCP tool-use loop.

    The ERP MCP server is spawned as a subprocess via stdio. The LLM calls
    tools until it produces a final text response, which is returned.

    Args:
        messages: List of user/assistant/tool messages (role+content dicts)
        model_alias: 'heavy' | 'light' or explicit LiteLLM model string
        system_prompt: Optional system message prepended to messages
        max_tokens: Max tokens for each LLM call in the loop

    Returns:
        (final_text, total_input_tokens, total_output_tokens)

    Raises:
        RuntimeError: on subprocess failure or MCP protocol error — callers should catch
    """
    model = _resolve_model(model_alias)
    extra_kwargs = _call_kwargs()

    full_messages: list[dict] = []
    if system_prompt:
        full_messages.append({"role": "system", "content": system_prompt})
    full_messages.extend(messages)

    return _run_in_thread(
        _async_run_tool_loop(full_messages, model, extra_kwargs, max_tokens)
    )


def call_mcp_tool(tool_name: str, arguments: dict) -> Optional[str]:
    """
    Sync entry point: invoke a single ERP MCP tool directly (no LLM).

    Used by GovernanceAgent to submit claims via MCP protocol rather than
    raw HTTP — maintaining the same transport as the LLM-driven agents.

    Args:
        tool_name: ERP MCP tool name (e.g. 'submit_freight_claim')
        arguments: Dict matching the tool's input schema

    Returns:
        Tool result as string (JSON-serialized for dict/list returns), or None

    Raises:
        RuntimeError: on failure — caller should catch and fall back
    """
    return _run_in_thread(_async_call_tool(tool_name, arguments))
