import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict

# ---------------------------------------------------------------------------
# Third-party dependency – provided in the evaluation environment
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific logic lives in *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_periods,
    get_total_combined_nol_billion,
    list_breakdown_labels,
    get_breakdown_amount_by_label,
    calculate_percentage,
    # extra / distraction helpers
    get_nol_category_amounts_for_period,
    get_recent_period_with_highest_combined_nol,
)

# ==============================  TOOL WRAPPERS  =============================
# Each function below is wrapped with the @tool decorator so the LLM can call
# it by name.  *Every* argument appearing in the signature **must** be
# documented in the docstring (Args:) for smolagents to create the JSON schema
# successfully.
# ----------------------------------------------------------------------------

@make_tool
def list_reporting_periods_tool() -> List[str]:
    """Return all reporting dates stored in the database.

    Returns:
        A list of ISO-formatted dates (YYYY-MM-DD) sorted in ascending order.
    """
    return list_reporting_periods()


@make_tool
def get_total_combined_nol_billion_tool(as_of_date: str) -> float:
    """Return the **combined** (federal + state) NOL amount for a period.

    Args:
        as_of_date: Reporting period end-date in ISO format (YYYY-MM-DD).

    Returns:
        The combined net operating loss figure in *billions* of USD.
    """
    return get_total_combined_nol_billion(as_of_date)


@make_tool
def list_breakdown_labels_tool(as_of_date: str) -> List[str]:
    """List every description label available in the detailed loss breakdown.

    Args:
        as_of_date: Reporting period end-date (YYYY-MM-DD).

    Returns:
        A list of description labels (strings) for that period’s breakdown rows.
    """
    return list_breakdown_labels(as_of_date)


@make_tool
def get_breakdown_amount_by_label_tool(as_of_date: str, description_label: str) -> float:
    """Return the amount (in billions) tied to a specific breakdown label.

    Args:
        as_of_date: Reporting period end-date (YYYY-MM-DD).
        description_label: The exact label to retrieve (e.g., ``stock_option_losses``).

    Returns:
        Amount in billions of USD corresponding to *description_label*.
    """
    return get_breakdown_amount_by_label(as_of_date, description_label)


@make_tool
def calculate_percentage_tool(part: float, whole: float) -> float:
    """Calculate *part* as a percentage of *whole*.

    Args:
        part: Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        Percentage value rounded to the nearest whole integer.
    """
    return calculate_percentage(part, whole)

# ----------------------------  EXTRA / DISTRACTION  -------------------------
@make_tool
def get_nol_category_amounts_for_period_tool(as_of_date: str) -> Dict[str, float]:
    """Return a mapping from NOL *category* to its amount for the given date.

    Args:
        as_of_date: Reporting period end-date (YYYY-MM-DD).

    Returns:
        Dictionary ``{category_name: amount_billion}``.
    """
    return get_nol_category_amounts_for_period(as_of_date)


@make_tool
def get_recent_period_with_highest_combined_nol_tool() -> str:
    """Return the date that currently has the highest combined NOL.

    Returns:
        ISO-formatted date string.
    """
    return get_recent_period_with_highest_combined_nol()

# ===============================  AGENT BUILD  ===============================

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objects = [
        list_reporting_periods_tool,
        get_total_combined_nol_billion_tool,
        list_breakdown_labels_tool,
        get_breakdown_amount_by_label_tool,
        calculate_percentage_tool,
        # extras
        get_nol_category_amounts_for_period_tool,
        get_recent_period_with_highest_combined_nol_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # plenty for such a short task
        return_full_result=True,
        verbosity_level=20,    # emit verbose info for debugging if desired
    )

# ===============================  CLI WRAPPER  ===============================

def main() -> None:  # noqa: D401 – imperative mood accepted by eval harness
    """Run the LLM agent on the supplied prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="File to write reasoning & tool calls JSON")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API host")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent and run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
