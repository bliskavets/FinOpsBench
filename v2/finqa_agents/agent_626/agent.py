import argparse
import json
import os
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required in the evaluation environment."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – wrappers around our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_lease_types,
    list_periods_with_commitments,
    list_periods_between,
    get_commitment_amount,
    get_operating_commitment,
    get_capital_commitment,
    get_sponsorship_commitment,
    sum_commitments,
    average_commitment,
    median_commitment,
    highest_commitment_period,
    format_usd,
)

###############################################################################
# Tool wrappers – each turned into a smolagents.Tool via the @_make_tool
# decorator.  The docstrings MUST contain proper "Args:" / "Returns:" sections
# so that smolagents can autogenerate a JSON schema for function calling.
###############################################################################


@_make_tool
def list_all_lease_types_tool() -> List[str]:
    """Return every lease-category name stored in the database.

    Returns:
        A list of lease category names (e.g., ["capital", "operating", ...]).
    """
    return list_all_lease_types()


@_make_tool
def list_periods_with_commitments_tool(lease_type: str) -> List[str]:
    """List all periods that have a recorded commitment for *lease_type*.

    Args:
        lease_type: Lease category (e.g., "operating").

    Returns:
        Chronologically ordered list of period labels (e.g., ["2010", "2011" …]).
    """
    return list_periods_with_commitments(lease_type)


@_make_tool
def list_periods_between_tool(start_label: str, end_label: str) -> List[str]:
    """Return every period label between *start_label* and *end_label* (inclusive).

    Args:
        start_label: The first period label (e.g., "2010").
        end_label:   The last period label (e.g., "2014").

    Returns:
        Chronologically ordered list of period labels covering the range.
    """
    return list_periods_between(start_label, end_label)


@_make_tool
def get_commitment_amount_tool(lease_type: str, period_label: str) -> int:
    """Retrieve the dollar amount for a (lease_type, period_label) pair.

    Args:
        lease_type:  Lease category (e.g., "operating").
        period_label: Period label (e.g., "2012").

    Returns:
        Commitment amount in whole US dollars.
    """
    return get_commitment_amount(lease_type, period_label)


@_make_tool
def get_operating_commitment_tool(period_label: str) -> int:
    """Shortcut to obtain an *operating* lease commitment for a single period.

    Args:
        period_label: Period label (e.g., "2011").

    Returns:
        Commitment amount in whole US dollars.
    """
    return get_operating_commitment(period_label)


@_make_tool
def get_capital_commitment_tool(period_label: str) -> int:
    """Shortcut to obtain a *capital* lease commitment for a single period.

    Args:
        period_label: Period label (e.g., "2011").

    Returns:
        Commitment amount in whole US dollars.
    """
    return get_capital_commitment(period_label)


@_make_tool
def get_sponsorship_commitment_tool(period_label: str) -> int:
    """Shortcut to obtain a *sponsorship/licensing & other* commitment.

    Args:
        period_label: Period label (e.g., "2011").

    Returns:
        Commitment amount in whole US dollars.
    """
    return get_sponsorship_commitment(period_label)


@_make_tool
def sum_commitments_tool(lease_type: str, period_labels: List[str]) -> int:
    """Sum commitments for *lease_type* across *period_labels*.

    Args:
        lease_type:    Lease category to sum (e.g., "operating").
        period_labels: List of period labels to include in the sum.

    Returns:
        Total commitment amount in whole US dollars.
    """
    return sum_commitments(lease_type, period_labels)


@_make_tool
def average_commitment_tool(lease_type: str, period_labels: List[str]) -> float:
    """Compute the arithmetic mean for *lease_type* over the given periods.

    Args:
        lease_type:    Lease category (e.g., "operating").
        period_labels: List of period labels.

    Returns:
        The average commitment expressed as a floating-point number.
    """
    return average_commitment(lease_type, period_labels)


@_make_tool
def median_commitment_tool(lease_type: str, period_labels: List[str]) -> float:
    """Return the median commitment value – usually a distraction tool.

    Args:
        lease_type:    Lease category (e.g., "operating").
        period_labels: List of period labels.

    Returns:
        Median commitment as a float.
    """
    return median_commitment(lease_type, period_labels)


@_make_tool
def highest_commitment_period_tool(lease_type: str) -> Tuple[str, int]:
    """Identify the period with the highest commitment for *lease_type*.

    Args:
        lease_type: Lease category (e.g., "operating").

    Returns:
        A tuple of (period_label, amount).
    """
    return highest_commitment_period(lease_type)


@_make_tool
def format_usd_tool(value: float) -> str:
    """Format *value* with exactly one decimal place (e.g., "16759.5").

    Args:
        value: Numeric value to format.

    Returns:
        A string formatted with one decimal place.
    """
    return format_usd(value)


# ---------------------------------------------------------------------------
# Agent factory
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to the wrapper tools."""

    tool_objects: List[Tool] = [
        list_all_lease_types_tool,
        list_periods_with_commitments_tool,
        list_periods_between_tool,
        get_commitment_amount_tool,
        get_operating_commitment_tool,
        get_capital_commitment_tool,
        get_sponsorship_commitment_tool,
        sum_commitments_tool,
        average_commitment_tool,
        median_commitment_tool,
        highest_commitment_period_tool,
        format_usd_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=15,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the tool-enabled agent and save its outputs (answer + verbose log)."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to write reasoning/tool call history (JSON)")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL override")
    args = parser.parse_args()

    # 1️⃣ Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣ Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣ Persist plain answer
    Path(args.output).write_text(run_result.output.strip(), encoding="utf-8")

    # 4️⃣ Persist a lightweight JSON with reasoning steps (tool calls, messages)
    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in getattr(run_result, "messages", [])],
        "steps": [str(s) for s in getattr(run_result, "steps", [])],
    }

    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
