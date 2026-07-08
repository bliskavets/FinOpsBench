import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: *smolagents* runtime.  The evaluation harness must
# provide it.  We fail fast with a helpful message if it is missing.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – environment problem, not logic
    raise ImportError(
        "The 'smolagents' package is required to run the agent.  "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_plan_names,
    get_plan_id_by_name,
    get_plan_metadata,
    list_years_with_expected_returns,
    get_expected_return_millions,
    get_actual_return_millions,
    get_fx_rate,
    calculate_percentage_change,
)

###############################################################################
# Adapter wrappers – they enrich the raw helper functions with JSON-schema
# metadata so that the LLM can invoke them autonomously via *smolagents*.
###############################################################################


@_make_tool
def list_all_plan_names_tool() -> List[str]:
    """Return every benefit-plan name available in the database."""

    return list_all_plan_names()


@_make_tool
def get_plan_id_by_name_tool(plan_name: str) -> Optional[int]:
    """Translate a human-readable *plan_name* to its numeric identifier.

    Args:
        plan_name: Exact plan name as produced by *list_all_plan_names_tool*.

    Returns:
        Integer primary-key id of the plan, or *None* if the name is unknown.
    """

    return get_plan_id_by_name(plan_name)


@_make_tool
def get_plan_metadata_tool(plan_id: int) -> Optional[Dict[str, Any]]:
    """Fetch region, plan type and currency metadata for a plan.

    Args:
        plan_id: Numeric identifier of the plan obtained from
            *get_plan_id_by_name_tool*.

    Returns:
        Dictionary with keys ``plan_name``, ``region``, ``plan_type`` and
        ``currency``; *None* if the id does not exist.
    """

    return get_plan_metadata(plan_id)


@_make_tool
def list_years_with_expected_returns_tool(plan_id: int) -> List[int]:
    """List calendar years that have an *expected* return figure.

    Args:
        plan_id: Numeric identifier of the plan.

    Returns:
        Ordered list of years for which data is available.
    """

    return list_years_with_expected_returns(plan_id)


@_make_tool
def get_expected_return_millions_tool(plan_id: int, year: int) -> Optional[float]:
    """Get expected return for a specific plan & year (in millions).

    Args:
        plan_id: Numeric identifier of the plan.
        year: Calendar year (e.g., 2008).

    Returns:
        Expected return in millions of the plan’s currency, or *None* if absent.
    """

    return get_expected_return_millions(plan_id, year)


@_make_tool
def get_actual_return_millions_tool(plan_id: int, year: int) -> Optional[float]:
    """Get *actual* return for a plan/year (mostly a distraction).

    Args:
        plan_id: Numeric identifier of the plan.
        year: Calendar year.

    Returns:
        Actual return in millions, or *None* if absent.
    """

    return get_actual_return_millions(plan_id, year)


@_make_tool
def get_fx_rate_tool(year: int, currency: str) -> Optional[float]:
    """Fetch the USD exchange rate for *currency* in *year* (1 USD = ? units).

    Args:
        year: Calendar year.
        currency: ISO 4217 currency code (e.g., "EUR").

    Returns:
        FX rate as a float, or *None* if not present.
    """

    return get_fx_rate(year, currency)


@_make_tool
def calculate_percentage_change_tool(old: float, new: float) -> float:
    """Compute percentage change from *old* → *new*.

    Args:
        old: Original numeric value.
        new: New numeric value.

    Returns:
        Percentage change expressed as a float (positive ⇒ increase).
    """

    return calculate_percentage_change(old, new)


###############################################################################
# Helper that assembles all tools and produces a configured *ToolCallingAgent*
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired up with every tool."""

    tool_objects = [
        list_all_plan_names_tool,
        get_plan_id_by_name_tool,
        get_plan_metadata_tool,
        list_years_with_expected_returns_tool,
        get_expected_return_millions_tool,
        get_actual_return_millions_tool,
        get_fx_rate_tool,
        calculate_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous upper bound
        verbosity_level=20,    # high verbosity aids debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line interface – the evaluation harness invokes this entry-point.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the pension-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's intermediate reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model to use via smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # The *smolagents* return object can be either a plain string or have an
    # `.output` attribute, depending on version.  Handle both.
    final_answer: str = result.output if hasattr(result, "output") else str(result)

    # 3️⃣  Persist artefacts for grader
    Path(args.output).write_text(final_answer.strip())

    verbose_payload = {
        "output": final_answer.strip(),
        "messages": getattr(result, "messages", None),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":  # pragma: no cover
    main()
