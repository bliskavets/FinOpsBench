import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party deps – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation environment is expected to have it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with:\n  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (import the runtime logic from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plan_types,
    filter_plan_names_by_keywords,
    list_all_period_labels,
    get_period_metadata,
    get_period_labels_between,
    get_payment_amount,
    get_total_payment_for_plan,
    get_total_payment_for_plan_between_years,
    get_plan_currency,
    get_random_financial_tip,
)

###############################################################################
# Tool wrappers – every callable exposed to the LLM **must** have a docstring
# in Google-style including a brief description *and* an "Args:" section that
# documents every parameter.  smolagents relies on this to derive a JSON schema.
###############################################################################


@_make_tool
def list_plan_types_tool() -> List[str]:
    """Return all benefit-plan names present in the database."""

    return list_plan_types()


@_make_tool
def filter_plan_names_by_keywords_tool(keywords: List[str]) -> List[str]:
    """Filter plan names by a list of keywords.

    Args:
        keywords: A list of words.  A plan name must contain *all* of them
            (case-insensitive match) to be considered a hit.

    Returns:
        A list with the matching plan names.  The list can be empty.
    """

    return filter_plan_names_by_keywords(keywords)


@_make_tool
def list_all_period_labels_tool() -> List[str]:
    """List every stored period label (single years or multi-year buckets)."""

    return list_all_period_labels()


@_make_tool
def get_period_metadata_tool(label: str) -> Optional[Dict[str, int]]:
    """Retrieve metadata for a period label.

    Args:
        label: The exact text label of the period (e.g. "2023_2027" or "2018").

    Returns:
        A dict with keys ``start_year`` and ``end_year`` when the label exists,
        otherwise ``None``.
    """

    return get_period_metadata(label)


@_make_tool
def get_period_labels_between_tool(start_year: int, end_year: int) -> List[str]:
    """Return all period labels that overlap a given inclusive year window.

    Args:
        start_year: The first calendar year of the window (e.g. 2023).
        end_year:   The last calendar year of the window (e.g. 2027).

    Returns:
        A list of period labels whose coverage intersects the window.
    """

    return get_period_labels_between(start_year, end_year)


@_make_tool
def get_payment_amount_tool(plan_name: str, period_label: str) -> Optional[float]:
    """Fetch the payment amount for one plan and one period.

    Args:
        plan_name:     Full plan name as returned by ``list_plan_types``.
        period_label:  Exact period label (e.g. "2018" or "2023_2027").

    Returns:
        The amount in *millions* of USD, or ``None`` if no data exists.
    """

    return get_payment_amount(plan_name, period_label)


@_make_tool
def get_total_payment_for_plan_tool(plan_name: str, period_labels: List[str]) -> float:
    """Sum payment amounts for one plan across several period labels.

    Args:
        plan_name:     The benefit plan’s name.
        period_labels: A list of period labels to aggregate.

    Returns:
        The total payment amount (in millions USD) for the specified periods.
    """

    return get_total_payment_for_plan(plan_name, period_labels)


@_make_tool
def get_total_payment_for_plan_between_years_tool(plan_name: str, start_year: int, end_year: int) -> float:
    """Aggregate payments for a plan across all periods overlapping a window.

    Args:
        plan_name:  Full benefit-plan name.
        start_year: First year of the interval (inclusive).
        end_year:   Last year of the interval (inclusive).

    Returns:
        The aggregated amount in millions of USD.
    """

    return get_total_payment_for_plan_between_years(plan_name, start_year, end_year)


# ---------------------------------------------------------------------------
# Supplemental / distraction tools – **not required** for the optimal plan
# ---------------------------------------------------------------------------


@_make_tool
def get_plan_currency_tool(plan_name: str) -> str:
    """Return the ISO currency code for a plan.

    Args:
        plan_name: Full name of the benefit plan.

    Returns:
        The ISO currency code (always "USD" in this dataset).
    """

    return get_plan_currency(plan_name)


@_make_tool
def get_random_financial_tip_tool() -> str:
    """Provide a random (and irrelevant) financial wellness tip."""

    return get_random_financial_tip()


###############################################################################
# Agent factory
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent pre-wired to every public tool.

    Args:
        model_name: OpenAI chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key:    OpenAI API key (can be ``None`` if the environment provides it).
        api_base:   Alternate API base-URL (advanced use).

    Returns:
        A configured ``ToolCallingAgent`` ready to solve the task.
    """

    all_tools = [
        list_plan_types_tool,
        filter_plan_names_by_keywords_tool,
        list_all_period_labels_tool,
        get_period_metadata_tool,
        get_period_labels_between_tool,
        get_payment_amount_tool,
        get_total_payment_for_plan_tool,
        get_total_payment_for_plan_between_years_tool,
        get_plan_currency_tool,
        get_random_financial_tip_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=15,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-enabled agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial-reasoning agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s full reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text("utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip() if hasattr(agent_result, "output") else str(agent_result).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    try:
        verbose_payload: Dict[str, Any] = {
            "output": final_answer,
            "messages": agent_result.messages,  # type: ignore[attr-defined]
        }
        Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))
    except Exception:
        # Fallback – don’t crash if serialising messages fails for any reason
        Path(args.output_verbose).write_text(json.dumps({"output": final_answer}))


if __name__ == "__main__":
    main()