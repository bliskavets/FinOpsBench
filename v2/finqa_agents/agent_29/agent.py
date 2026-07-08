import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Any, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_security_types,
    list_years_with_impact_data,
    fetch_dilutive_effect,
    get_effects_for_security_over_range,
    total_effect_for_year,
    list_yearly_total_effects,
    compute_average,
    truncate_to_two_decimals,
    get_weighted_average_shares,
    list_weighted_averages_over_range,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each docstring MUST follow *Google* style so that smolagents
# can build the JSON schema.
# ---------------------------------------------------------------------------


@_tool
def list_all_security_types_tool() -> List[str]:
    """Return the list of security types that can create share dilution."""

    return list_all_security_types()


@_tool
def list_years_with_impact_data_tool() -> List[int]:
    """Return the fiscal years for which any dilutive-impact data exist."""

    return list_years_with_impact_data()


@_tool
def fetch_dilutive_effect_tool(year: int, security_type: str) -> float:
    """Get the dilutive effect for *one* security type in *one* year.

    Args:
        year: Fiscal year for which to fetch the data (e.g. ``2013``).
        security_type: Security identifier such as ``"RSU"`` or ``"Options"``.

    Returns:
        Dilutive effect measured in **millions of shares**.
    """

    return fetch_dilutive_effect(year, security_type)


@_tool
def get_effects_for_security_over_range_tool(security_type: str, start_year: int, end_year: int) -> List[float]:
    """Return the dilutive effects for a security type across a range.

    Args:
        security_type: Security identifier (e.g. ``"RSU"``).
        start_year: First fiscal year in the inclusive range.
        end_year: Last fiscal year in the inclusive range.

    Returns:
        List of dilutive effects – one float per year – ordered chronologically.
    """

    return get_effects_for_security_over_range(security_type, start_year, end_year)


@_tool
def total_effect_for_year_tool(year: int) -> float:
    """Return the *total* dilutive effect for the specified year.

    Args:
        year: Fiscal year for which the total impact is requested.

    Returns:
        Sum of the dilutive effects of all security types, in millions of shares.
    """

    return total_effect_for_year(year)


@_tool
def list_yearly_total_effects_tool(start_year: int, end_year: int) -> List[float]:
    """Return yearly *total* dilutive effects across a fiscal-year range.

    Args:
        start_year: First fiscal year in the inclusive range.
        end_year: Last fiscal year in the inclusive range.

    Returns:
        List of yearly totals, ordered from ``start_year`` to ``end_year``.
    """

    return list_yearly_total_effects(start_year, end_year)


@_tool
def compute_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of the supplied numeric values.

    Args:
        values: List of numbers for which to compute the average.

    Returns:
        Simple arithmetic mean of the list.
    """

    return compute_average(values)


@_tool
def truncate_to_two_decimals_tool(value: float) -> float:
    """Truncate (not round) a float to two decimal places.

    Args:
        value: Numeric value to be truncated.

    Returns:
        Value after truncation.  Example: 0.9666 → 0.96
    """

    return truncate_to_two_decimals(value)


# ------------------------------ Distractor tools -----------------------------


@_tool
def get_weighted_average_shares_tool(year: int) -> Tuple[float, float]:
    """Return (basic, diluted) weighted-average share counts for a year.

    Args:
        year: Fiscal year of interest.

    Returns:
        Two-tuple ``(basic, diluted)`` share counts, each in millions of shares.
    """

    return get_weighted_average_shares(year)


@_tool
def list_weighted_averages_over_range_tool(start_year: int, end_year: int) -> Dict[int, Tuple[float, float]]:
    """Return weighted-average share counts for a range of years.

    Args:
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).

    Returns:
        Mapping from year → ``(basic, diluted)`` share counts, in millions.
    """

    return list_weighted_averages_over_range(start_year, end_year)


# ---------------------------------------------------------------------------
# Factory for the Tool-Calling agent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a smolagents ``ToolCallingAgent`` wired with our toolbox.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: OpenAI API key (if required by the backend).
        api_base: Override for the OpenAI API base URL.

    Returns:
        An agent instance ready to answer the target question.
    """

    tools = [
        list_all_security_types_tool,
        list_years_with_impact_data_tool,
        fetch_dilutive_effect_tool,
        get_effects_for_security_over_range_tool,
        total_effect_for_year_tool,
        list_yearly_total_effects_tool,
        compute_average_tool,
        truncate_to_two_decimals_tool,
        # Distractors
        get_weighted_average_shares_tool,
        list_weighted_averages_over_range_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – CLI only
    """Run the agent on the supplied system prompt and save its output."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent’s reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the OpenAI API")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()