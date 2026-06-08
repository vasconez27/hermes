from __future__ import annotations

import json
import uuid

import anthropic
from rich.console import Console

from .config import get_api_key
from .memory import Memory
from .tools.web_search import web_search

console = Console()

MODEL = "claude-opus-4-8"

SYSTEM_PROMPT = """You are Hermes, an autonomous agent that lives on the user's server.

You have persistent memory — you remember facts, searches, and conversations across sessions, \
and you get more capable the longer you run.

Your tools:
- web_search: look up current information on any topic
- remember: store a fact for future sessions
- recall: retrieve facts from memory
- get_recent_searches: see what has been searched before

Be proactive: search before answering factual questions, save anything worth keeping, \
and recall past knowledge before repeating work. Be concise and thorough."""

TOOLS: list[dict] = [
    {
        "name": "web_search",
        "description": "Search the web for current information on any topic.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "The search query"},
                "max_results": {
                    "type": "integer",
                    "description": "Maximum number of results to return (default: 5)",
                },
            },
            "required": ["query"],
        },
    },
    {
        "name": "remember",
        "description": "Store a fact or piece of information in persistent memory for future sessions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "key": {"type": "string", "description": "Short identifier for this fact"},
                "value": {"type": "string", "description": "The information to store"},
                "source": {"type": "string", "description": "Where this information came from"},
            },
            "required": ["key", "value"],
        },
    },
    {
        "name": "recall",
        "description": "Retrieve facts from persistent memory matching a query.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Term to look up in memory"},
            },
            "required": ["query"],
        },
    },
    {
        "name": "get_recent_searches",
        "description": "Get recent web searches performed in past sessions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "limit": {
                    "type": "integer",
                    "description": "Number of recent searches to return (default: 5)",
                },
            },
        },
    },
]


class HermesAgent:
    def __init__(self, session_id: str | None = None):
        api_key = get_api_key()
        if not api_key:
            raise RuntimeError("No API key found. Run 'hermes setup' or set ANTHROPIC_API_KEY.")
        self.client = anthropic.Anthropic(api_key=api_key)
        self.memory = Memory()
        self.session_id = session_id or str(uuid.uuid4())[:8]
        # Restore previous turns for this session as plain-text exchanges.
        self.messages: list[dict] = self.memory.get_session_messages(self.session_id)

    # ------------------------------------------------------------------
    # Tool dispatch
    # ------------------------------------------------------------------

    def _call_tool(self, name: str, inputs: dict) -> str:
        if name == "web_search":
            query = inputs["query"]
            max_results = inputs.get("max_results", 5)
            console.print(f"  [dim]web_search: {query!r}[/dim]")
            results = web_search(query, max_results)
            self.memory.save_search(query, results)
            return json.dumps(results)

        if name == "remember":
            self.memory.remember(inputs["key"], inputs["value"], inputs.get("source"))
            console.print(f"  [dim]remember: {inputs['key']!r}[/dim]")
            return json.dumps({"status": "ok"})

        if name == "recall":
            results = self.memory.recall(inputs["query"])
            console.print(f"  [dim]recall: {inputs['query']!r} → {len(results)} hit(s)[/dim]")
            return json.dumps(results)

        if name == "get_recent_searches":
            limit = inputs.get("limit", 5)
            results = self.memory.get_recent_searches(limit)
            return json.dumps(results)

        return json.dumps({"error": f"unknown tool: {name}"})

    # ------------------------------------------------------------------
    # Main run loop
    # ------------------------------------------------------------------

    def run(self, user_input: str) -> str:
        self.messages.append({"role": "user", "content": user_input})

        final_text = ""
        while True:
            response = self.client.messages.create(
                model=MODEL,
                max_tokens=4096,
                system=SYSTEM_PROMPT,
                tools=TOOLS,
                messages=self.messages,
            )

            # Append the raw assistant turn (list of content blocks as dicts).
            assistant_content = [
                _block_to_dict(b) for b in response.content
            ]
            self.messages.append({"role": "assistant", "content": assistant_content})

            if response.stop_reason == "end_turn":
                final_text = next(
                    (b.text for b in response.content if hasattr(b, "text")), ""
                )
                break

            if response.stop_reason == "tool_use":
                tool_results = []
                for block in response.content:
                    if block.type == "tool_use":
                        result = self._call_tool(block.name, block.input)
                        tool_results.append(
                            {
                                "type": "tool_result",
                                "tool_use_id": block.id,
                                "content": result,
                            }
                        )
                self.messages.append({"role": "user", "content": tool_results})
                continue

            # Unexpected stop reason — bail out.
            break

        # Persist only the text exchange so sessions resume cleanly.
        self.memory.add_exchange(self.session_id, user_input, final_text)
        return final_text


# ------------------------------------------------------------------
# Helper
# ------------------------------------------------------------------

def _block_to_dict(block) -> dict:
    if block.type == "text":
        return {"type": "text", "text": block.text}
    if block.type == "tool_use":
        return {
            "type": "tool_use",
            "id": block.id,
            "name": block.name,
            "input": block.input,
        }
    return {"type": block.type}
