import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: **smolagents**
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – provided by evaluation harness
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our *augmented* tool-set               |
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_commitment_categories,
    get_commitment_amount,
    convert_amount,
    numeric_difference,
    get_total_commitments_all_categories,
    get_random_financial_fact,
)

###############################################################################
# Tool wrappers                                                               #
###############################################################################
# Every public-facing tool **must** have a docstring that explains arguments  #
# & return values so that *smolagents* can build the JSON schema.             #
###############################################################################


@_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years that exist in the commitments database.

    Args:
        None
    Returns:
        A list of fiscal years in ascending order.
    """
    return list_available_years()


@_tool
def list_commitment_categories_tool() -> List[str]:
    """Return every commitment-category name stored in the database.

    Args:
        None
    Returns:
        A list like ["Commercial", "Consumer", ...].
    """
    return list_commitment_categories()


@_tool
def get_commitment_amount_tool(year: int, category: str, amount_type: str) -> Tuple[float, str]:
    """Retrieve a specific commitment amount from the DB.

    Args:
        year: Fiscal year (e.g. 2007).
        category: Commitment category (e.g. "Commercial").
        amount_type: One of "gross", "participations", or "net".
    Returns:
        Tuple ``(amount, unit)`` where *unit* is usually "millions".
    """
    return get_commitment_amount(year, category, amount_type)


@_tool
def convert_amount_tool(amount: float, from_unit: str, to_unit: str) -> float:
    """Convert *amount* from *from_unit* to *to_unit*.

    Args:
        amount: Numeric value to convert.
        from_unit: Starting unit ("millions" or "billions").
        to_unit:   Target unit ("millions" or "billions").
    Returns:
        Converted numeric value expressed in *to_unit*.
    """
    return convert_amount(amount, from_unit, to_unit)


@_tool
def numeric_difference_tool(value_new: float, value_old: float, precision: int = 1) -> float:
    """Return ``value_new − value_old`` rounded to *precision* decimals.

    Args:
        value_new: Minuend.
        value_old: Subtrahend.
        precision: Decimal places to round (default 1).
    Returns:
        Rounded numeric difference.
    """
    return numeric_difference(value_new, value_old, precision)


# -------------------- Supplementary / distractor tools ---------------------


@_tool
def get_total_commitments_all_categories_tool(year: int, amount_type: str = "net") -> Tuple[float, str]:
    """Return total *amount_type* commitments across *all* categories.

    Args:
        year: Year to aggregate.
        amount_type: "gross", "participations", or "net" (default "net").
    Returns:
        Tuple ``(total_amount, unit)``.
    """
    return get_total_commitments_all_categories(year, amount_type)


@_tool
def get_random_financial_fact_tool() -> str:
    """Provide a random, irrelevant financial trivia fact (distractor)."""
    return get_random_financial_fact()

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to every tool we expose."""

    tools = [
        list_available_years_tool,
        list_commitment_categories_tool,
        get_commitment_amount_tool,
        convert_amount_tool,
        numeric_difference_tool,
        get_total_commitments_all_categories_tool,
        get_random_financial_fact_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,  # quiet by default
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent equipped with DB tools.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to be used")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the API (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning trace will be stored",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Load system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)

    # run_result.output can be float | int | str – normalise to str
    final_answer_str = str(run_result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer_str, encoding="utf-8")

    verbose_payload = {
        "output": final_answer_str,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
