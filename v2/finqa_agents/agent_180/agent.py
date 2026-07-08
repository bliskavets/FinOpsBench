#!/usr/bin/env python3
"""
agent.py (fixed)

Minimal LLM-powered agent that answers the question contained in
``agent_system_prompt.txt`` by invoking the *augmented* tool layer defined in
``tools_augmented.py``.

Fixes vs. previous revision
---------------------------
`smolagents` parses each tool's docstring to build the JSON schema required for
function calling.  All public tools must therefore provide **arg/return
annotations** in the docstring.  The earlier version lacked these sections for
several functions, causing a ``DocstringParsingException``.  This revision adds
proper ``Args`` / ``Returns`` sections to every tool wrapper so that schema
generation succeeds.

No other behavioural changes were made.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Optional, List, Tuple, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The ‘smolagents’ package is required in the evaluation environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_firms,
    get_firm_id,
    list_conduits,
    count_conduits,
    get_latest_year_with_metric,
    get_reported_metric,
    count_self_sponsored_multi_seller_conduits,
    get_reported_assets,
)

# ---------------------------------------------------------------------------
# Expose each helper as a *tool* with a fully-specified docstring.
# ---------------------------------------------------------------------------


@_make_tool
def list_firms_tool() -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Return information on every firm stored in the database.

    Returns:
        List[Tuple[int, str]]: A list where each element is ``(firm_id, firm_name)``.
    """
    return list_firms()


@_make_tool
def get_firm_id_tool(firm_name: str) -> int:
    """Return the unique identifier for *firm_name*.

    Args:
        firm_name (str): Exact name of the firm to look up (case-sensitive).

    Returns:
        int: Primary-key value corresponding to the requested firm.
    """
    return get_firm_id(firm_name)


@_make_tool
def list_conduits_tool(
    firm_id: int,
    sponsor_type: Optional[str] = None,
    conduit_type: Optional[str] = None,
) -> List[Tuple[int, str, str]]:  # type: ignore[type-var]
    """List conduits belonging to *firm_id* with optional filters.

    Args:
        firm_id (int): Primary-key of the target firm.
        sponsor_type (str, optional): ``"self"`` or ``"third-party"`` to filter by
            sponsorship.  If *None* no sponsor filter is applied.
        conduit_type (str, optional): Human name of the conduit type (e.g.
            ``"multi-seller"``).  If *None* all types are included.

    Returns:
        List[Tuple[int, str, str]]: Each tuple is
            ``(conduit_id, conduit_name, sponsor_type)``.
    """
    return list_conduits(firm_id, sponsor_type=sponsor_type, conduit_type=conduit_type)


@_make_tool
def count_conduits_tool(
    firm_id: int,
    sponsor_type: Optional[str] = None,
    conduit_type: Optional[str] = None,
) -> int:
    """Count conduits satisfying the specified filters.

    Args:
        firm_id (int): Firm identifier.
        sponsor_type (str, optional): Sponsorship filter (``"self"`` / ``"third-party"``).
        conduit_type (str, optional): Conduit-type filter (e.g. ``"multi-seller"``).

    Returns:
        int: Number of conduits that match the criteria.
    """
    return count_conduits(firm_id, sponsor_type=sponsor_type, conduit_type=conduit_type)


@_make_tool
def get_latest_year_with_metric_tool(firm_id: int, metric_name: str) -> int:
    """Return the most recent fiscal year for which *metric_name* exists.

    Args:
        firm_id (int): Firm identifier.
        metric_name (str): Metric label – e.g. ``"assets"`` or ``"net income"``.

    Returns:
        int: Latest fiscal year containing the requested metric.
    """
    return get_latest_year_with_metric(firm_id, metric_name)


@_make_tool
def get_reported_metric_tool(
    firm_id: int,
    metric_name: str,
    year: Optional[int] = None,
    reported: bool = True,
) -> float:
    """Retrieve a numeric metric (reported or pro-forma).

    Args:
        firm_id (int): Firm identifier.
        metric_name (str): Name of the metric (e.g. ``"assets"``).
        year (int, optional): Fiscal year.  If *None* the latest year is used.
        reported (bool): ``True`` → reported figure; ``False`` → pro-forma.

    Returns:
        float: Metric amount expressed in the unit stored in the DB (billions).
    """
    return get_reported_metric(firm_id, metric_name, year, reported=reported)


@_make_tool
def count_self_sponsored_multi_seller_conduits_tool(firm_id: int) -> int:
    """Return the number of **self-sponsored multi-seller** conduits for *firm_id*.

    Args:
        firm_id (int): Firm identifier.

    Returns:
        int: Count of qualifying conduits.
    """
    return count_self_sponsored_multi_seller_conduits(firm_id)


@_make_tool
def get_reported_assets_tool(firm_id: int, year: Optional[int] = None) -> float:
    """Return the firm's *reported* total assets (in billions).

    Args:
        firm_id (int): Firm identifier.
        year (int, optional): Fiscal year.  If *None* the latest year is used.

    Returns:
        float: Reported assets measured in billions of USD.
    """
    return get_reported_assets(firm_id, year)


# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent with the above tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return an agent wired with all declared tools.

    Args:
        model_name (str): OpenAI-compatible chat-model identifier.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Alternate base URL for the model.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """
    tool_objs = [
        list_firms_tool,
        get_firm_id_tool,
        list_conduits_tool,
        count_conduits_tool,
        get_latest_year_with_metric_tool,
        get_reported_metric_tool,
        count_self_sponsored_multi_seller_conduits_tool,
        get_reported_assets_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the QA agent and write outputs to specified files."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent’s reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload: dict[str, Any] = {
        "output": result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
