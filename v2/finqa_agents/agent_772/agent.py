#!/usr/bin/env python3
"""
agent.py
~~~~~~~~
A *smolagents*-compatible implementation of a tool-calling LLM agent that is
capable of answering the question

    "What percentage of total AFUDC in 2016 accounted for allowance for
     borrowed funds used during construction?"

The agent has access ONLY to the high-level helper functions exposed in
*tools_augmented.py*; direct SQL access is prohibited.  All helper functions
are re-exported here as JSON-schema–aware tools via the `@tool` decorator that
ships with *smolagents*.

Why does this file exist?
-------------------------
The previous revision failed because `smolagents` could not derive a JSON
schema for `get_metric_id_tool`: its doc-string lacked a Google-style *Args:*
section for the parameter *metric_name*.  This version fixes the issue by
providing fully-compliant Google-style doc-strings for **every** wrapper that
accepts parameters.

CLI arguments
-------------
--system_prompt_file   Path to the system-prompt text file.
--model_name           Chat model ID understood by the OpenAI-compatible back-end.
--api_key              API key (optional if set via environment variable).
--api_base             Custom base URL for OpenAI-compatible endpoint.
--output               Where ONLY the agent's final answer will be written.
--output_verbose       JSON file capturing full reasoning trace & tool calls.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' library is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolbox
# ---------------------------------------------------------------------------
import tools_augmented as _t

# ---------------------------------------------------------------------------
# Thin wrappers around each helper — with Google-style doc-strings!
# ---------------------------------------------------------------------------


@_tool
def list_years_tool() -> List[int]:
    """Return all calendar years stored in the internal DB.

    Returns:
        List[int]: A sorted list of distinct calendar years.
    """
    return _t.list_years()


@_tool
def list_afudc_metric_names_tool() -> List[str]:
    """Return every metric name that belongs to the *AFUDC* category.

    Returns:
        List[str]: A list of AFUDC-related metric names (both canonical and decoys).
    """
    return _t.list_afudc_metric_names()


@_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Translate a human-readable metric name into its internal ID.

    Args:
        metric_name (str): Exact metric name as returned by
            `list_afudc_metric_names_tool()`.

    Returns:
        int: Primary-key from the *metrics* table corresponding to *metric_name*.
    """
    return _t.get_metric_id(metric_name)


@_tool
def get_afudc_amount_tool(year: int, metric_id: int) -> float:
    """Return the AFUDC amount (USD, millions) for a given year/metric.

    Args:
        year (int): Calendar year (e.g., 2016).
        metric_id (int): Metric identifier obtained via `get_metric_id_tool()`.

    Returns:
        float: AFUDC amount expressed in **millions** of USD.
    """
    return _t.get_afudc_amount(year, metric_id)


# -------------------------   decoy wrappers   -----------------------------

@_tool
def get_environmental_reserve_tool(year: int) -> float:
    """(Decoy) Return the environmental reserve for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        float: Environmental reserve in millions USD.
    """
    return _t.get_environmental_reserve(year)


@_tool
def get_derivative_position_tool(as_of: str) -> float:
    """(Decoy) Return the derivative position value for a trade date.

    Args:
        as_of (str): ISO-formatted trade date (e.g., "2020-01-15").

    Returns:
        float: Position value in millions USD.
    """
    return _t.get_derivative_position(as_of)


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a `ToolCallingAgent` wired to the wrappers defined above.

    Args:
        model_name (str): Chat-model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key (Optional[str]): OpenAI-compatible API key.
        api_base (Optional[str]): Custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """
    tool_set = [
        list_years_tool,
        list_afudc_metric_names_tool,
        get_metric_id_tool,
        get_afudc_amount_tool,
        # decoys — included on purpose
        get_environmental_reserve_tool,
        get_derivative_position_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Parse CLI arguments, run the agent, and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the AFUDC reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning trace & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
