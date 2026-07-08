import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency – must exist in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_period_ids_for_fiscal_quarter,
    get_shares_sold,
    get_average_price,
    # ---- distractors ----
    get_period_date_range,
    list_all_fiscal_years,
)

###############################################################################
# Tool wrappers – convert the Python helpers into "smolagents" Tool objects   #
###############################################################################


@make_tool
def list_period_ids_for_fiscal_quarter_tool(year: int, quarter: int) -> List[int]:
    """Return the internal period identifiers for a fiscal quarter.

    Args:
        year: Fiscal year (e.g., 2013).
        quarter: Fiscal quarter number (1-4).

    Returns:
        A list of *period_id* integers that belong to the specified fiscal
        quarter, ordered chronologically.
    """

    return list_period_ids_for_fiscal_quarter(year, quarter)


@make_tool
def get_shares_sold_tool(period_id: int) -> int:
    """Return the quantity of Snap-on shares sold in a period.

    Args:
        period_id: Internal identifier of the reporting period as returned by
            ``list_period_ids_for_fiscal_quarter``.

    Returns:
        Number of common shares sold in the specified period.
    """

    return get_shares_sold(period_id)


@make_tool
def get_average_price_tool(period_id: int) -> float:
    """Return the weighted-average selling price per share for a period.

    Args:
        period_id: Internal identifier of the reporting period.

    Returns:
        The average selling price per Snap-on share achieved in the period
        (USD).
    """

    return get_average_price(period_id)


# --------------------------  Distractor tools  ---------------------------


@make_tool
def get_period_date_range_tool(period_id: int) -> Tuple[str, str]:
    """Return the calendar date range for a period (not needed for proceeds).

    Args:
        period_id: Internal identifier of the period.

    Returns:
        A tuple ``(start_date, end_date)`` where each element is an ISO date
        string (YYYY-MM-DD).
    """

    return get_period_date_range(period_id)


@make_tool
def list_all_fiscal_years_tool() -> List[int]:
    """Return the distinct fiscal years present in the database (decoy).

    Returns:
        A list of fiscal-year integers sorted ascending.
    """

    return list_all_fiscal_years()


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent instance wired to our tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return the LLM agent for this environment.

    Args:
        model_name: HuggingFace or OpenAI chat-model name.
        api_key:    Optional OpenAI API key.
        api_base:   Optional custom API base URL.

    Returns:
        A configured ``ToolCallingAgent`` capable of invoking our tools.
    """

    tools: List[Tool] = [
        list_period_ids_for_fiscal_quarter_tool,
        get_shares_sold_tool,
        get_average_price_tool,
        # distractors
        get_period_date_range_tool,
        list_all_fiscal_years_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,        # sufficient for this reasoning chain
        verbosity_level=20,  # capture reasoning trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the Snap-on cash-flow agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # smolagents.Result
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Store verbose information – fall back to string conversion if necessary
    verbose_payload = {
        "final_answer": final_answer,
        "messages": str(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
