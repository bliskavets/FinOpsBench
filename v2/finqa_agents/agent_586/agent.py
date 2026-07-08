"""agent.py – Tool-calling LLM agent for the synthetic finance environment

This version FIXES the docstring-parsing error raised by *smolagents* and
removes an accidental second copy of the file that referred to non-existent
(decoy) helpers.  Every exposed tool wrapper now contains a Google-style
docstring with explicit *Args* / *Returns* sections so that a JSON schema can
be generated automatically.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – expected to be available in the evaluation runtime
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it via\n        `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Ensure the augmented database exists so that tool calls will succeed.
# ---------------------------------------------------------------------------
DB_PATH = "synthetic_finance.db"
if not Path(DB_PATH).exists():
    # Lazily create DB in case the orchestration layer has not done so yet.
    import synthetic_db_generator_augmented as _dbgen

    _dbgen.main()

# ---------------------------------------------------------------------------
# Domain-specific primitives (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    calculate_percentage,
    facility_overview,
    get_facility_metric,
    get_leverage_ratio,
    get_net_proceeds,
    list_use_of_proceeds,
    search_facilities,
    sum_use_by_category_keyword,
)

################################################################################
#                               TOOL WRAPPERS                                  #
################################################################################
# Each wrapper has a fully-fledged Google-style docstring so that *smolagents*
# can auto-generate function-calling JSON schemas without errors.
################################################################################


@_make_tool
def search_facilities_tool(keyword: str) -> List[Dict]:
    """Search credit facilities whose name contains a keyword.

    Args:
        keyword: Case-insensitive substring to look for inside *facility_name*.

    Returns:
        A list of dictionaries, each with keys: ``id``, ``facility_name``,
        ``closing_date``, and ``credit_type``.
    """

    return search_facilities(keyword)


@_make_tool
def get_facility_metric_tool(facility_id: int, metric_name: str) -> float:
    """Fetch a numeric metric for a specific facility.

    Args:
        facility_id: Primary-key identifier of the facility.
        metric_name: Name of the metric to retrieve (e.g. ``"net_proceeds"``).

    Returns:
        The metric value in **millions of USD**.
    """

    return get_facility_metric(facility_id, metric_name)


@_make_tool
def get_net_proceeds_tool(facility_id: int) -> float:
    """Return the *net proceeds* for a facility.

    Args:
        facility_id: Primary-key identifier of the facility.

    Returns:
        Net proceeds (millions of USD) received at closing.
    """

    return get_net_proceeds(facility_id)


@_make_tool
def list_use_of_proceeds_tool(facility_id: int) -> List[Dict]:
    """List every *use-of-proceeds* record for a facility.

    Args:
        facility_id: Primary-key identifier of the facility.

    Returns:
        A list where each element is a dict with keys ``category`` and
        ``amount_mn`` (millions USD).
    """

    return list_use_of_proceeds(facility_id)


@_make_tool
def sum_use_by_category_keyword_tool(facility_id: int, keyword: str) -> float:
    """Sum proceeds by category keyword.

    Args:
        facility_id: Primary-key identifier of the facility.
        keyword: Case-insensitive substring to match inside the *category* field.

    Returns:
        Total amount (millions USD) where the category contains the keyword.
    """

    return sum_use_by_category_keyword(facility_id, keyword)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Calculate ``part / whole * 100``.

    Args:
        part: Numerator value.
        whole: Denominator value (must not be zero).
        decimals: Number of decimal places to round the result to (default 1).

    Returns:
        The percentage value rounded to *decimals* decimal places.
    """

    return calculate_percentage(part, whole, decimals)

# --------------------- supplementary / distracting tools -------------------- #


@_make_tool
def get_leverage_ratio_tool(facility_id: int) -> float:
    """Retrieve the leverage ratio metric.

    Included as a red-herring; not required for the optimal plan.

    Args:
        facility_id: Primary-key identifier of the facility.

    Returns:
        Leverage ratio (unit-less).
    """

    return get_leverage_ratio(facility_id)


@_make_tool
def facility_overview_tool(facility_id: int) -> Dict:
    """Return static meta-data about a facility.

    Args:
        facility_id: Primary-key identifier of the facility.

    Returns:
        Dictionary containing ``facility_name``, ``closing_date``, and
        ``credit_type``.
    """

    return facility_overview(facility_id)


################################################################################
#                             AGENT CONSTRUCTION                               #
################################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate the *smolagents* ToolCallingAgent wired to our toolset.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key: Optional OpenAI API key.
        api_base: Optional custom base URL for the OpenAI API.

    Returns:
        A configured ``ToolCallingAgent`` ready to run.
    """

    tools: List[Tool] = [
        search_facilities_tool,
        get_facility_metric_tool,
        get_net_proceeds_tool,
        list_use_of_proceeds_tool,
        sum_use_by_category_keyword_tool,
        calculate_percentage_tool,
        # Extras (distractions)
        get_leverage_ratio_tool,
        facility_overview_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,      # generous step budget
        verbosity_level=2, # include reasoning trace in verbose output
        return_full_result=True,
    )

################################################################################
#                                   CLI                                        #
################################################################################

def _json_serialisable(obj: Any) -> Any:  # helper for json.dumps(default=...)
    """Coerce non-serialisable objects (e.g. pydantic BaseModel) to strings."""

    try:
        if hasattr(obj, "dict"):
            return obj.dict()
        if hasattr(obj, "model_dump"):
            return obj.model_dump()
    except Exception:  # pragma: no cover – fall through to str
        pass
    return str(obj)


def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt."""

    parser = argparse.ArgumentParser(description="Execute the tool-calling LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text")
    parser.add_argument("--output", required=True, help="File to write the *final* answer to")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, indent=2, default=_json_serialisable)
    )


if __name__ == "__main__":
    main()
