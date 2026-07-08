import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import Tool, ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    # Core tools that are required for the optimal reasoning path
    get_primary_company_name,
    get_company_id,
    list_metric_categories,
    list_metrics_for_company_in_category,
    get_metric_id,
    get_metric_value,
    get_year_range,
    compute_average,
    # Distractor tools (exposed on purpose but not needed)
    list_executives,
    get_executive_compensation,
)

###############################################################################
# 1.  Wrap every helper with `@tool` so the LLM can invoke it via smolagents  #
###############################################################################

@_make_tool
def get_primary_company_name_tool() -> str:
    """Return the canonical name of the reporting entity stored in the DB.

    Returns:
        str: Company name.
    """
    return get_primary_company_name()


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a company name to its internal numeric identifier.

    Args:
        company_name (str): Exact name of the company as stored in the database.

    Returns:
        int: Primary-key identifier for that company.
    """
    return get_company_id(company_name)


@_make_tool
def list_metric_categories_tool(company_id: int) -> List[str]:
    """List metric category names that exist for a company.

    Args:
        company_id (int): Numeric company identifier.

    Returns:
        List[str]: Sorted list of category names.
    """
    return list_metric_categories(company_id)


@_make_tool
def list_metrics_for_company_in_category_tool(company_id: int, category_name: str) -> List[str]:
    """List metric names that belong to a category for the given company.

    Args:
        company_id (int): Numeric company identifier.
        category_name (str): Category returned by *list_metric_categories_tool*.

    Returns:
        List[str]: Metric names inside the category.
    """
    return list_metrics_for_company_in_category(company_id, category_name)


@_make_tool
def get_metric_id_tool(company_id: int, metric_name: str) -> int:
    """Return the unique identifier of a (company, metric) pair.

    Args:
        company_id (int): Numeric company identifier.
        metric_name (str): Exact metric name.

    Returns:
        int: Primary-key of the metric.
    """
    return get_metric_id(company_id, metric_name)


@_make_tool
def get_metric_value_tool(metric_id: int, year: int) -> float:
    """Fetch the numeric value for *metric_id* in the specified year.

    Args:
        metric_id (int): Metric identifier.
        year (int): Calendar year (e.g., 2016).

    Returns:
        float: Stored numeric value.
    """
    return get_metric_value(metric_id, year)


@_make_tool
def get_year_range_tool(start_year: int, end_year: int) -> List[int]:
    """Return an inclusive list of years.

    Args:
        start_year (int): First year (≤ *end_year*).
        end_year (int): Last year.

    Returns:
        List[int]: Sequential list of years.
    """
    return get_year_range(start_year, end_year)


@_make_tool
def compute_average_tool(values: List[float], round_to: int = 2) -> float:
    """Compute the arithmetic mean of *values*.

    Args:
        values (List[float]): Sequence of numbers.
        round_to (int, optional): Decimal places for rounding. Defaults to 2.

    Returns:
        float: Rounded average.
    """
    return compute_average(values, round_to)

# ---------------------------------------------------------------------------
# Distractor tools – available but unnecessary for the optimal path          #
# ---------------------------------------------------------------------------

@_make_tool
def list_executives_tool() -> List[int]:
    """Return the list of executive IDs (distractor)."""
    return list_executives()


@_make_tool
def get_executive_compensation_tool(exec_id: int, year: int) -> float:
    """Return total (cash + stock) compensation for the executive/year.

    Args:
        exec_id (int): Executive identifier.
        year (int): Calendar year.

    Returns:
        float: Total compensation in USD millions.
    """
    return get_executive_compensation(exec_id, year)

###############################################################################
# 2. Build the `ToolCallingAgent`                                            #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to the tools above.

    Args:
        model_name (str): Chat model identifier.
        api_key (str, optional): API key for the provider.
        api_base (str, optional): Optional custom base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    tools: List[Tool] = [
        # Core tools
        get_primary_company_name_tool,
        get_company_id_tool,
        list_metric_categories_tool,
        list_metrics_for_company_in_category_tool,
        get_metric_id_tool,
        get_metric_value_tool,
        get_year_range_tool,
        compute_average_tool,
        # Distractors
        list_executives_tool,
        get_executive_compensation_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )

###############################################################################
# 3. CLI entry-point                                                         #
###############################################################################

def main() -> None:
    """Run the agent with the supplied system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional base URL for the provider API")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist the concise answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist a *serialisable* verbose trace
    serialisable_msgs = [str(m) for m in run_result.messages]
    verbose_payload = {
        "answer": final_answer,
        "messages": serialisable_msgs,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
