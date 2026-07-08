#!/usr/bin/env python3
"""
agent.py

A streamlined wrapper around *smolagents* that connects a language-model agent
with the high-level utilities declared in **tools_augmented.py**.

All tools are exported via thin wrapper functions whose doc-strings follow the
Google-style docformat that `smolagents` uses to auto-generate JSON schemas.  A
complete *Args* / *Returns* section is therefore mandatory for every tool – the
absence of such a section caused the previous runtime failure.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (must be available in the execution environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_metric_id,
    get_metric_value,
    compute_delta,
    list_metric_synonyms,
    list_metrics_by_category,
    year_over_year_growth,
)

###############################################################################
# TOOL WRAPPERS – each function is exposed to the LLM as a callable tool
###############################################################################


@_make_tool
def find_metric_id_tool(metric_name_or_synonym: str) -> int:
    """Resolve the internal *metric_id* for a given metric name or synonym.

    Args:
        metric_name_or_synonym: Either the canonical metric name (e.g.,
            "total trade receivables net") or any registered synonym (case-
            insensitive).

    Returns:
        The unique integer identifier associated with the metric.
    """
    return find_metric_id(metric_name_or_synonym)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Retrieve the recorded amount (in millions) for a metric and fiscal year.

    Args:
        metric_id: Internal identifier obtained from ``find_metric_id_tool``.
        year: Fiscal year to query (e.g., ``2016``).

    Returns:
        Amount expressed in millions of dollars.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def compute_delta_tool(current: float, prior: float) -> float:
    """Compute the arithmetic difference *current − prior* (in millions).

    Args:
        current: The current-period amount.
        prior:  The prior-period amount for comparison.

    Returns:
        ``current - prior`` expressed in millions (positive ⇒ increase, negative ⇒ decrease).
    """
    return compute_delta(current, prior)


# ---------------------------------------------------------------------------
# Supplementary / distractor tools – not needed for the optimal plan
# ---------------------------------------------------------------------------


@_make_tool
def list_metric_synonyms_tool(metric_name: str) -> List[str]:
    """Return all registered synonyms for a canonical metric name.

    Args:
        metric_name: The canonical metric name whose synonyms should be listed.

    Returns:
        A list of synonym strings sorted alphabetically.
    """
    return list_metric_synonyms(metric_name)


@_make_tool
def list_metrics_by_category_tool(category: str) -> List[str]:
    """List all canonical metric names that belong to a financial-statement category.

    Args:
        category: Category label (e.g., ``"balance sheet"``).

    Returns:
        A list of metric names that fall under the specified category.
    """
    return list_metrics_by_category(category)


@_make_tool
def year_over_year_growth_tool(metric_name: str, start_year: int, end_year: int) -> float:
    """Convenience helper that returns the change in a metric between two years.

    Args:
        metric_name: Canonical name (or synonym) of the metric.
        start_year: Fiscal year considered the *prior* period.
        end_year:   Fiscal year considered the *current* period.

    Returns:
        The difference ``value(end_year) - value(start_year)`` expressed in millions.
    """
    return year_over_year_growth(metric_name, start_year, end_year)

###############################################################################
# AGENT FACTORY
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired to every exported tool.

    Args:
        model_name:    Identifier of the chat model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key:       API key for the model provider (OpenAI-compatible).
        api_base:      Optional custom base URL for the API.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance.
    """

    tool_objects = [
        find_metric_id_tool,
        get_metric_value_tool,
        compute_delta_tool,
        # Supplementary tools below
        list_metric_synonyms_tool,
        list_metrics_by_category_tool,
        year_over_year_growth_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=0,  # keep console noise low; full trace is saved separately
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI ENTRY-POINT
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the LLM agent for the financial Q&A task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's short answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key (env var preferred)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")

    verbose_payload = {
        "answer": answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
