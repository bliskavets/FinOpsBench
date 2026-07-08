import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra supplies smolagents
    raise ImportError(
        "The 'smolagents' package must be installed (pip install smolagents) "
        "to run this script."
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific business-logic wrappers (imported from tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_categories_for_year,
    get_summary_id,
    get_total_obligation,
    get_breakdown_amount,
    compute_percentage,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################


@_tool
def list_all_categories_tool() -> List[str]:
    """Return every obligation *category* stored in the research database.

    Returns:
        A list of category names (strings) present in the database.
    """
    return list_all_categories()


@_tool
def list_categories_for_year_tool(fiscal_year: int) -> List[str]:
    """List obligation categories that have data for a given fiscal year.

    Args:
        fiscal_year: The fiscal year of interest (e.g. ``2011``).

    Returns:
        A list of category names (strings) that contain data for the specified
        fiscal year.
    """
    return list_categories_for_year(fiscal_year)


@_tool
def get_summary_id_tool(fiscal_year: int, category_name: str) -> Optional[int]:
    """Resolve a *(fiscal year, category)* pair to its internal summary ID.

    Args:
        fiscal_year: Fiscal year (e.g. ``2011``).
        category_name: Obligation category name (case-insensitive).

    Returns:
        The integer identifier of the corresponding *obligation_summaries* row,
        or ``None`` if the pair is not found.
    """
    return get_summary_id(fiscal_year, category_name)


@_tool
def get_total_obligation_tool(fiscal_year: int, category_name: str) -> Optional[float]:
    """Fetch the *total* contractual obligation amount (in millions).

    Args:
        fiscal_year: Fiscal year (e.g. ``2011``).
        category_name: Obligation category name (case-insensitive).

    Returns:
        The total obligation value (float, in millions) or ``None`` if missing.
    """
    return get_total_obligation(fiscal_year, category_name)


@_tool
def get_breakdown_amount_tool(
    fiscal_year: int, category_name: str, period_description: str
) -> Optional[float]:
    """Retrieve the obligation amount (in millions) for a specific period.

    Args:
        fiscal_year: Fiscal year (e.g. ``2011``).
        category_name: Obligation category name (case-insensitive).
        period_description: One of ``"less than 1 year"``, ``"1-3 years"``,
            ``"4-5 years"`` or ``"over 5 years"``.

    Returns:
        The obligation amount for the requested time period (float, in
        millions) or ``None`` if not available.
    """
    return get_breakdown_amount(fiscal_year, category_name, period_description)


@_tool
def compute_percentage_tool(part: float, whole: float, precision: int = 1) -> Optional[str]:
    """Format *part / whole* as a percentage string.

    Args:
        part: Numerator of the percentage calculation.
        whole: Denominator of the percentage calculation.
        precision: Number of decimal places to include (default **1**).

    Returns:
        A string such as ``"21.3%"`` if inputs are valid, otherwise ``None``.
    """
    return compute_percentage(part, whole, precision)


###############################################################################
#                       BUILD THE LLM-POWERED AGENT                           #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a ``ToolCallingAgent`` wired to the above tools."""

    tool_objects = [
        list_all_categories_tool,
        list_categories_for_year_tool,
        get_summary_id_tool,
        get_total_obligation_tool,
        get_breakdown_amount_tool,
        compute_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
#                                CLI ENTRY                                   #
###############################################################################

def main() -> None:
    """Run the agent on the supplied system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to a JSON file capturing the agent's reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional alternate API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate & run agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(run_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()