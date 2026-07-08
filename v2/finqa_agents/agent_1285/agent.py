"""agent.py – Tool-calling LLM agent (fixed version)

This file exposes the augmented tool-set to a smolagents `ToolCallingAgent`.
All @tool-wrapped functions provide *explicit* type hints, as required by
smolagents ≥ 0.6.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "`pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (import from augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_discovery_series_info,
    get_security_id,
    get_latest_observation_date,
    get_cumulative_total_return,
    calculate_percent_outperformance,
    get_daily_closing_price,
    list_corporate_actions,
)

###############################################################################
# Tool wrappers – **all** now include explicit return-type annotations
###############################################################################


@_tool
def get_discovery_series_info_tool() -> List[Dict[str, str]]:
    """Return meta-data for Discovery share-class series.

    Returns:
        list of dicts: each with keys ``letter`` and ``ticker``.
    """

    return get_discovery_series_info()


@_tool
def get_security_id_tool(ticker: str) -> int:
    """Translate a ticker (e.g. ``"disck"``) to the internal ``security_id``.

    Args:
        ticker: Security ticker symbol.
    Returns:
        Integer ``security_id``.
    """

    return get_security_id(ticker)


@_tool
def get_latest_observation_date_tool(metric: str = "cumulative_total_return") -> str:
    """Return the latest date for which *metric* observations exist.

    Args:
        metric: Metric name (default ``"cumulative_total_return"``).
    Returns:
        ISO-formatted date string ``YYYY-MM-DD``.
    """

    return get_latest_observation_date(metric)


@_tool
def get_cumulative_total_return_tool(security_id: int, as_of: str) -> float:
    """Fetch the cumulative total return for ``security_id`` at ``as_of`` date.

    Args:
        security_id: Internal security identifier.
        as_of: ISO date string.
    Returns:
        Cumulative total return value.
    """

    return get_cumulative_total_return(security_id, as_of)


@_tool
def calculate_percent_outperformance_tool(subject_value: float, baseline_value: float) -> float:
    """Compute (subject − baseline) / baseline * 100.

    Args:
        subject_value: Subject metric value.
        baseline_value: Baseline metric value.
    Returns:
        Raw percentage out-performance.
    """

    return calculate_percent_outperformance(subject_value, baseline_value)


###############################################################################
# Additional / distracting tools
###############################################################################


@_tool
def get_daily_closing_price_tool(security_id: int, date: str) -> float:
    """Return the daily closing price (decoy).

    Args:
        security_id: Internal security id.
        date: ISO date.
    Returns:
        Daily closing price.
    """

    return get_daily_closing_price(security_id, date)


@_tool
def list_corporate_actions_tool(security_id: int) -> List[Tuple[str, str]]:
    """List corporate actions (decoy).

    Args:
        security_id: Internal security id.
    Returns:
        List of (action_date, action_type) tuples.
    """

    return list_corporate_actions(security_id)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to all available tools."""

    tool_objs: List[Tool] = [
        get_discovery_series_info_tool,
        get_security_id_tool,
        get_latest_observation_date_tool,
        get_cumulative_total_return_tool,
        calculate_percent_outperformance_tool,
        # Decoy tools
        get_daily_closing_price_tool,
        list_corporate_actions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the given system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's messages & reasoning steps",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key (if required)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs (plain answer + verbose JSON trace)
    Path(args.output).write_text(final_answer)

    # serialise messages (handle Pydantic models)
    serialisable_msgs: List = []
    for m in result.messages:
        if hasattr(m, "model_dump"):
            serialisable_msgs.append(m.model_dump())
        else:
            serialisable_msgs.append(str(m))

    verbose_payload = {
        "answer": final_answer,
        "messages": serialisable_msgs,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
