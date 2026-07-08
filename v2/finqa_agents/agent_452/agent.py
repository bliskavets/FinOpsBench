import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents – the evaluation environment is expected  
# to have it pre-installed.                                                   
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, tool as smol_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – handled by evaluation infra
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)                       
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_reporting_periods,
    list_award_categories,
    get_metric_value,
    calculate_annual_recognition,
    get_average_remaining_life_across_categories,
)

###############################################################################
#                           Wrap helpers as tools                             #
###############################################################################


@smol_tool
def list_reporting_periods_tool() -> List[str]:
    """Return all reporting period end-dates available in the synthetic DB."""

    return list_reporting_periods()


@smol_tool
def list_award_categories_tool() -> List[str]:
    """Return the list of equity-award category names tracked in the DB."""

    return list_award_categories()


@smol_tool
def get_metric_value_tool(period_end_date: str, category_name: str, metric_name: str) -> float:
    """Fetch a numeric metric value for a given reporting period & award category.

    Args:
        period_end_date: Reporting-period end date in ISO format (e.g. "2017-12-31").
        category_name:  Award category name (e.g. "RSU_NONVESTED").
        metric_name:    Name of the metric to retrieve (e.g. "total_unrecognized_comp_cost").

    Returns:
        The requested metric value as a float.
    """

    return get_metric_value(period_end_date, category_name, metric_name)


@smol_tool
def calculate_annual_recognition_tool(total_unrecognized_million: float, remaining_life_years: float) -> float:
    """Compute the portion of cost recognised in one year using straight-line allocation.

    Args:
        total_unrecognized_million: Total unrecognised compensation cost (millions of USD).
        remaining_life_years:       Weighted-average remaining life (years).

    Returns:
        Amount expected to be recognised within one year (millions of USD).
    """

    return calculate_annual_recognition(total_unrecognized_million, remaining_life_years)


@smol_tool
def get_average_remaining_life_across_categories_tool(period_end_date: str) -> float:
    """Return the average remaining life across *all* award categories for a period.

    Args:
        period_end_date: Reporting-period end date in ISO format.

    Returns:
        Simple average of remaining lives (years) across categories.
    """

    return get_average_remaining_life_across_categories(period_end_date)


###############################################################################
#                     Helper – construct the LLM agent                       #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the domain-specific tools."""

    tools = [
        list_reporting_periods_tool,
        list_award_categories_tool,
        get_metric_value_tool,
        calculate_annual_recognition_tool,
        get_average_remaining_life_across_categories_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,        # ample steps for multi-hop reasoning
        verbosity_level=0,   # suppress stdout noise (captured separately)
        return_full_result=True,
    )


###############################################################################
#                               Main entry-point                              
###############################################################################

def main():
    parser = argparse.ArgumentParser(description="Run the RSU compensation Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file with the agent's reasoning & tool calls"
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    final_answer = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()