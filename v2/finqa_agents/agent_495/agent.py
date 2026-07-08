"""agent.py

Fixed version – removes inadvertent duplicate / unrelated code and
ensures that the verbose trace written to JSON is **serialisable**.
The agent is able to answer the Humana dividend question by utilising
`tools_augmented.py` through the *smolagents* framework.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – `smolagents`
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this agent. "
        "Install it with `pip install smolagents` before execution."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_number_of_stockholders,
    get_company_id,
    get_declaration_ids,
    get_payment_info,
    get_per_share_from_declaration,
    list_recent_record_dates,
)

###############################################################################
# Tool wrappers – each one has a detailed doc-string so smolagents can create
# a JSON schema automatically.
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the *company_id* for a given company name.

    Args:
        company_name: Exact company name as stored in the database, for example
            "Humana Inc.".

    Returns:
        The internal integer company identifier if the company exists, or
        ``None`` if the name cannot be found.
    """

    return get_company_id(company_name)


@_make_tool
def get_declaration_ids_tool(company_id: int, record_date: str) -> List[int]:
    """Return all dividend declaration IDs for a company on a given record date.

    Args:
        company_id: Internal identifier of the company (see
            `get_company_id_tool`).
        record_date: Stockholders-of-record date in ISO-8601 format
            (``YYYY-MM-DD``).

    Returns:
        A list of integer *declaration_id* values (may be empty).
    """

    return get_declaration_ids(company_id, record_date)


@_make_tool
def get_per_share_from_declaration_tool(declaration_id: int) -> Optional[float]:
    """Return the dividend *per-share* amount for a declaration.

    Args:
        declaration_id: Identifier obtained via `get_declaration_ids_tool`.

    Returns:
        The dividend per share in US-dollars, or ``None`` if the ID is
        invalid.
    """

    return get_per_share_from_declaration(declaration_id)


@_make_tool
def get_payment_info_tool(declaration_id: int) -> Optional[Dict[str, Any]]:
    """Return payment information for a dividend declaration.

    Args:
        declaration_id: Identifier obtained via `get_declaration_ids_tool`.

    Returns:
        A dictionary with two keys – ``payment_date`` (``str``) and
        ``aggregate_million`` (``float``) – or ``None`` if no payment data is
        linked to the declaration.
    """

    return get_payment_info(declaration_id)


@_make_tool
def calculate_number_of_stockholders_tool(per_share_usd: float, aggregate_million_usd: float) -> int:
    """Convert monetary figures into the number of shares (in millions).

    Args:
        per_share_usd: Dividend declared per common share in US-dollars.
        aggregate_million_usd: Aggregate dividend amount in **millions** of
            US-dollars.

    Returns:
        The number of shares rounded to the nearest million (integer).
    """

    return calculate_number_of_stockholders(per_share_usd, aggregate_million_usd)


@_make_tool
def list_recent_record_dates_tool(company_id: int, limit: int = 10) -> List[str]:
    """Return recently used record dates for a company.

    This convenience helper is *not required* for the optimal plan but may aid
    exploration.

    Args:
        company_id: Internal identifier of the company.
        limit: Maximum number of dates to return, sorted descending.

    Returns:
        A list of ISO-8601 dates (strings).
    """

    return list_recent_record_dates(company_id, limit)


###############################################################################
# Helper – construct a ToolCallingAgent wired with the above tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a `ToolCallingAgent` instance."""

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        get_company_id_tool,
        get_declaration_ids_tool,
        get_per_share_from_declaration_tool,
        get_payment_info_tool,
        calculate_number_of_stockholders_tool,
        list_recent_record_dates_tool,
    ]

    return ToolCallingAgent(
        model=llm,
        tools=tools,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[str]:
    """Convert *smolagents* ChatMessage objects to plain strings for JSON."""

    return [str(m) for m in messages]


def main() -> None:  # noqa: D401
    """Run the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-question agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call trace is stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key, if required by the provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # Extract final answer & verbose trace safely
    if hasattr(agent_result, "output"):
        final_answer = str(agent_result.output).strip()
        messages_trace = _serialise_messages(agent_result.messages)  # type: ignore[attr-defined]
    else:  # Fallback – shouldn't happen but guard anyway
        final_answer = str(agent_result).strip()
        messages_trace = []

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": messages_trace,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
