#!/usr/bin/env python
"""
agent.py (patched)
=================
Fixed version that works with the *smolagents* library.  The previous revision
failed because the dynamically-generated wrappers had no docstrings after the
`@tool` decorator was applied, causing `smolagents` to raise a
`DocstringParsingException`.

Strategy
--------
1.  We create **hand-written thin wrappers** around every public function from
    `tools_augmented` that we want to expose to the language-model agent.
2.  Each wrapper contains an explicit, well-formed Google-style docstring with
    clear *Args* and *Returns* sections so that `smolagents` can derive a JSON
    schema without issues.
3.  The wrappers simply forward the call to the underlying implementation.
4.  A helper `build_agent()` instantiates a `ToolCallingAgent` wired to these
    wrappers.

Usage (CLI)
-----------
python agent.py \
    --system_prompt_file agent_system_prompt.txt \
    --output answer.txt \
    --output_verbose trace.json \
    --model_name gpt-3.5-turbo-0613 \
    --api_key $OPENAI_API_KEY
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party deps (provided by the evaluation harness)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool  # decorator helper
except ImportError as exc:  # pragma: no cover – the harness guarantees presence
    raise ImportError(
        "The 'smolagents' package is required to run this agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool implementations (import originals, then wrap)
# ---------------------------------------------------------------------------
import tools_augmented as _t

###############################################################################
#                         THIN  WRAPPER  DEFINITIONS                          #
###############################################################################
# We expose a subset of tools that are sufficient to answer the task, plus a
# couple of distractors to keep the environment non-trivial.
###############################################################################

@_make_tool
def list_metric_names() -> List[str]:
    """Return all metric names available in the database.

    Returns:
        List[str]: Sorted list of metric names.
    """
    return _t.list_metric_names()


@_make_tool
def get_metric_id(metric_name: str) -> int:
    """Resolve a *metric_name* to its internal identifier.

    Args:
        metric_name (str): The human-readable metric name (e.g., ``"balance_end"``).

    Returns:
        int: Surrogate key corresponding to *metric_name*.
    """
    return _t.get_metric_id(metric_name)


@_make_tool
def list_years_for_metric(metric_name: str, unit: Optional[str] = None) -> List[int]:
    """List fiscal years that have data for the given metric.

    Args:
        metric_name (str): Metric of interest.
        unit (str, optional): Unit filter (e.g., ``"million"``).  Defaults to ``None``.

    Returns:
        List[int]: Sorted list of fiscal years.
    """
    return _t.list_years_for_metric(metric_name, unit)


@_make_tool
def get_yearly_metric_amount(year: int, metric_name: str, unit: str = "million") -> float:
    """Return the numeric *amount* for (*year*, *metric_name*).

    Args:
        year (int): Fiscal year (e.g., ``2016``).
        metric_name (str): Metric identifier (e.g., ``"balance_end"``).
        unit (str, optional): Unit of measure to filter on.  Defaults to ``"million"``.

    Returns:
        float: The requested amount.
    """
    return _t.get_yearly_metric_amount(year, metric_name, unit)


@_make_tool
def calculate_percentage_change(initial_value: float, final_value: float, decimals: int = 2) -> float:
    """Compute percentage change from *initial_value* to *final_value*.

    Args:
        initial_value (float): Starting value.
        final_value (float): Ending value.
        decimals (int, optional): Decimal precision. Defaults to ``2``.

    Returns:
        float: Percentage change rounded to *decimals* places.
    """
    return _t.calculate_percentage_change(initial_value, final_value, decimals)

###############################################################################
# Distractor tools – available but not needed for the optimal reasoning path
###############################################################################

@_make_tool
def get_quarterly_metric_amount(year: int, quarter: int, metric_name: str, unit: str = "million") -> float:
    """Return quarterly data for a given metric (provided as a distraction).

    Args:
        year (int): Fiscal year.
        quarter (int): Quarter (1-4).
        metric_name (str): Metric name.
        unit (str, optional): Unit of measure. Defaults to ``"million"``.

    Returns:
        float: Quarterly amount.
    """
    return _t.get_quarterly_metric_amount(year, quarter, metric_name, unit)


@_make_tool
def list_acquisitions() -> List[tuple]:
    """List acquisition transactions recorded in the database.

    Returns:
        List[tuple]: ``(target_name, closing_date, purchase_price)`` per acquisition.
    """
    return _t.list_acquisitions()


# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent wired to our wrapped tools
# ---------------------------------------------------------------------------

_ALL_TOOLS: List[Any] = [
    list_metric_names,
    get_metric_id,
    list_years_for_metric,
    get_yearly_metric_amount,
    calculate_percentage_change,
    # distractors
    get_quarterly_metric_amount,
    list_acquisitions,
]


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent bound to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        model=model,
        tools=_ALL_TOOLS,
        max_steps=12,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent and save both the final answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env fallback supported)")
    parser.add_argument("--api_base", default=None, help="Alternate OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output if hasattr(agent_result, "output") else str(agent_result)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer.strip())

    trace = {
        "output": final_answer,
        "messages": [
            m.dict() if hasattr(m, "dict") else str(m) for m in getattr(agent_result, "messages", [])
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2))


if __name__ == "__main__":
    main()
