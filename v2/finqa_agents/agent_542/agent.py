#!/usr/bin/env python3
"""agent.py
====================================================================
LLM-powered agent that answers a question about the International
Television Networks scenario using a *tool-calling* approach.

Fixes over previous version
---------------------------
* Added complete Google-style docstrings for *all* exposed tool
  wrappers.  The `smolagents` library requires every parameter to be
  documented – otherwise it cannot build a JSON schema and raises
  `DocstringParsingException`.
* Removed unrelated / duplicate content that referred to LIBOR and FX –
  only the tools relevant to the TV-networks database are kept.
* Minor clean-ups (typing annotations, import grouping).
====================================================================
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ----------------------------------------------------------------------------
# External dependencies
# ----------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ----------------------------------------------------------------------------
# Import domain-specific logic (augmented tool layer)
# ----------------------------------------------------------------------------
from tools_augmented import (
    list_distribution_types,
    find_services_by_distribution,
    get_service_name,
    get_latest_subscribers,
    get_regions_for_service,
    sum_subscribers,
)

###############################################################################
# Tool wrappers – each decorated so that the agent can invoke them.  Every
# function now contains a fully-specified docstring with **Args** and
# **Returns** sections to satisfy *smolagents*' doc-parser.
###############################################################################


@_tool
def list_distribution_types_tool() -> List[str]:
    """Return all distribution categories present in the database.

    Useful to discover valid values for the *distribution_type* argument
    accepted by other tools.

    Returns:
        List[str]: A list of all distribution category names (e.g. "pay").
    """

    return list_distribution_types()


@_tool
def find_services_by_distribution_tool(distribution_type: str) -> List[int]:
    """Return service IDs for channels that match the given distribution.

    Args:
        distribution_type: The distribution category to filter by – e.g.
            "pay", "fta", or "broadcast" (case-insensitive).

    Returns:
        List[int]: Internal *service_id* integers for all matching services.
    """

    return find_services_by_distribution(distribution_type)


@_tool
def get_service_name_tool(service_id: int) -> str:  # noqa: D401
    """Convert a numeric service ID to its human-readable channel name.

    Args:
        service_id: The internal identifier of the service.

    Returns:
        str: The exact name of the television service (e.g. "Dkiss").
    """

    return get_service_name(service_id)


@_tool
def get_latest_subscribers_tool(service_id: int) -> int:  # noqa: D401
    """Return the most recent subscriber / viewer metric for a service.

    Args:
        service_id: The internal identifier of the service.

    Returns:
        int: Subscribers / viewers in **millions** for the latest reporting
            date available in the database.
    """

    return get_latest_subscribers(service_id)


@_tool
def get_regions_for_service_tool(service_id: int) -> List[str]:  # noqa: D401
    """List geographical regions linked to a service (usually not required).

    Args:
        service_id: The internal identifier of the service.

    Returns:
        List[str]: Zero or more region names in which the service is
            available.
    """

    return get_regions_for_service(service_id)


@_tool
def sum_subscribers_tool(service_ids: List[int]) -> int:  # noqa: D401
    """Return the combined subscriber total (in millions) for a list of IDs.

    Args:
        service_ids: A list of service identifiers whose subscriber
            metrics should be aggregated.

    Returns:
        int: The sum of the latest subscriber figures (in millions) for
            all provided services.
    """

    return sum_subscribers(service_ids)


# List of tool objects passed to the agent
_TOOL_OBJECTS = [
    list_distribution_types_tool,
    find_services_by_distribution_tool,
    get_service_name_tool,
    get_latest_subscribers_tool,
    get_regions_for_service_tool,  # decoy – still exposed
    sum_subscribers_tool,
]

# ----------------------------------------------------------------------------
# Agent factory
# ----------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure the *ToolCallingAgent*.

    Args:
        model_name: Name / ID of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key:    Provider API key (if required by the backend).
        api_base:   Optional custom API base URL.

    Returns:
        ToolCallingAgent: A fully-wired agent instance ready to run.
    """

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=llm,
        max_steps=12,      # plenty for this task (~4 steps are sufficient)
        verbosity_level=2, # low console noise
        return_full_result=True,
    )
    return agent


# ----------------------------------------------------------------------------
# CLI entry-point
# ----------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent with the given system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the TV-networks QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="Provider API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1) Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2) Build and execute agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    # 3) Extract final answer and full trace
    final_answer: str = str(getattr(agent_result, "output", agent_result)).strip()
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": getattr(agent_result, "messages", None),
        "tool_calls": getattr(agent_result, "tool_calls", None),
    }

    # 4) Persist to disk
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()