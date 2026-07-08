import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (light-weight agent + tool wrapper library)
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – expected to be available in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific utility functions (imported from *our* augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    list_value_types,
    get_financial_metric,
    get_cds_metric,
    get_commercial_paper_metric,
    compute_percent_change,
    round_and_format_percent,
)

###############################################################################
# Wrap each function with @tool so the LLM can invoke it
###############################################################################


@_make_tool
def list_all_instruments_tool() -> List[str]:
    """Return a list with every *instrument* name stored in the finance DB.

    Returns:
        List[str]: example → ["CDS", "CommercialPaper", "Repos"].
    """

    return list_all_instruments()


@_make_tool
def list_value_types_tool(instrument: Optional[str] = None) -> List[str]:
    """Return the distinct *value-type* identifiers in the database.

    Args:
        instrument (str, optional): When provided, only value-types associated
            with this *instrument* are returned.  If *None* (default) the union
            across all instruments is produced.

    Returns:
        List[str]: e.g. ["average_excluded", "period_end_excluded"].
    """

    return list_value_types(instrument)


@_make_tool
def get_financial_metric_tool(year: int, instrument: str, value_type: str) -> float:
    """Fetch a metric from the finance DB.

    Args:
        year (int): Calendar year, e.g. 2014.
        instrument (str): Instrument name, e.g. "CDS".
        value_type (str): Metric subtype, e.g. "average_excluded".

    Returns:
        float: Amount in **billions of USD**.
    """

    return get_financial_metric(year, instrument, value_type)


@_make_tool
def get_cds_metric_tool(year: int, value_type: str = "average_excluded") -> float:
    """Convenience wrapper for *Certificates of Deposit* (instrument "CDS").

    Args:
        year (int): Calendar year.
        value_type (str, optional): Metric subtype. Defaults to
            "average_excluded".

    Returns:
        float: Amount in billions of USD.
    """

    return get_cds_metric(year, value_type)


@_make_tool
def get_commercial_paper_metric_tool(year: int, value_type: str = "average_excluded") -> float:
    """Retrieve a Commercial-Paper metric (primarily a distractor).

    Args:
        year (int): Calendar year.
        value_type (str, optional): Metric subtype. Defaults to
            "average_excluded".

    Returns:
        float: Amount in billions of USD.
    """

    return get_commercial_paper_metric(year, value_type)


@_make_tool
def compute_percent_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value (float): Later value.
        old_value (float): Earlier value.

    Returns:
        float: Percentage change (unrounded), e.g. 174.8.
    """

    return compute_percent_change(new_value, old_value)


@_make_tool
def round_and_format_percent_tool(value: float) -> str:
    """Round *value* to the nearest whole percent and append "%".

    Args:
        value (float): Percentage such as 174.8.

    Returns:
        str: Rounded string, e.g. "175%".
    """

    return round_and_format_percent(value)


# ---------------------------------------------------------------------------
# Build the smolagents ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired up to all public tools."""

    tool_objects = [
        list_all_instruments_tool,
        list_value_types_tool,
        get_financial_metric_tool,
        get_cds_metric_tool,
        get_commercial_paper_metric_tool,
        compute_percent_change_tool,
        round_and_format_percent_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # capture tool + thinking traces in verbose file
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent with tool-calling support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Where to store the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file that will store reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model ID to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Optional non-standard OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(result, default=str, indent=2))


if __name__ == "__main__":
    main()
