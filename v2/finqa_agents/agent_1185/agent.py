import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_product_names,
    list_ratings_for_product_year,
    is_rating_junk,
    get_exposure_percentage,
    get_average_product_exposure_for_year,
    list_investment_grade_ratings,
)

###############################################################################
# Wrap every plain-Python util in a `smolagents` Tool instance  ###############
###############################################################################

@make_tool
def get_product_names_tool() -> List[str]:
    """Return every product stored in the synthetic finance database."""
    return get_product_names()


@make_tool
def list_ratings_for_product_year_tool(product_name: str, year: int) -> List[str]:
    """List rating buckets that appear for a product in a given fiscal year.

    Args:
        product_name (str): The exact product name (case-insensitive).
        year (int): Fiscal year of interest (e.g. 2017).

    Returns:
        list[str]: Distinct rating labels recorded for *product_name* in *year*.
    """
    return list_ratings_for_product_year(product_name, year)


@make_tool
def is_rating_junk_tool(rating_label: str) -> bool:
    """Tell whether *rating_label* is classified as junk (below investment grade).

    Args:
        rating_label (str): A rating bucket label exactly as stored in the DB.

    Returns:
        bool: ``True`` if the bucket is junk rated, else ``False``.
    """
    return is_rating_junk(rating_label)


@make_tool
def get_exposure_percentage_tool(
    product_name: str, rating_label: str, year: int
) -> Union[int, float]:
    """Retrieve exposure % for a single rating bucket / product / year.

    Args:
        product_name (str): Product whose exposure you wish to query.
        rating_label (str): Rating bucket label (exact match).
        year (int): Fiscal year of interest (e.g. 2017).

    Returns:
        float | int: Numeric exposure percentage.
    """
    return get_exposure_percentage(product_name, rating_label, year)


###############################################################################
# Supplementary / distractor tools (not needed for optimal plan) #############
###############################################################################

@make_tool
def get_average_product_exposure_for_year_tool(year: int) -> float:
    """Return the average exposure percentage across *all* products for *year*.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Arithmetic mean of all exposure percentages in that year.
    """
    return get_average_product_exposure_for_year(year)


@make_tool
def list_investment_grade_ratings_tool() -> List[str]:
    """Return all rating buckets classified as investment grade.

    Returns:
        list[str]: Rating labels where ``is_junk == 0``.
    """
    return list_investment_grade_ratings()


###############################################################################
# Helper that builds a ToolCallingAgent ######################################
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to our finance-domain tools."""

    tool_objects = [
        get_product_names_tool,
        list_ratings_for_product_year_tool,
        is_rating_junk_tool,
        get_exposure_percentage_tool,
        get_average_product_exposure_for_year_tool,
        list_investment_grade_ratings_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main():  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Run the derivative-ratings QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text).")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Where to write the agent's reasoning trace (JSON).",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var fallback works).")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if using Azure / proxy).")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m)  # type: ignore[attr-defined]
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
