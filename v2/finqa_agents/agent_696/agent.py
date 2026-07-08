import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (implemented in tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_metric_id,
    get_financial_fact,
    subtract_numbers,
    round_to_decimals,
    list_available_companies,
    list_metrics_for_company,
    get_average_temperature,
    get_fuel_price,
)

# ---------------------------------------------------------------------------
# Wrap every raw python function into a smolagents.Tool with *complete* docstring
# ---------------------------------------------------------------------------

@make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for a company.

    Args:
        company_name: Exact official name of the company (case-sensitive).

    Returns:
        Integer *company_id* that can be used in subsequent database queries.
    """
    return get_company_id(company_name)


@make_tool
def get_metric_id_tool(metric_name: str) -> int:
    """Return the internal numeric identifier for a financial metric.

    Args:
        metric_name: Name of the metric (e.g. "net_revenue").

    Returns:
        Integer *metric_id* corresponding to the provided metric name.
    """
    return get_metric_id(metric_name)


@make_tool
def get_financial_fact_tool(company_id: int, year: int, metric_id: int) -> float:
    """Fetch the stored value for *(company_id, year, metric_id)*.

    Args:
        company_id: Numeric ID obtained from ``get_company_id_tool``.
        year: Four-digit year (e.g. 2016).
        metric_id: Numeric ID obtained from ``get_metric_id_tool``.

    Returns:
        The value (in **millions of U.S. dollars**) for the requested fact.
    """
    return get_financial_fact(company_id, year, metric_id)


@make_tool
def subtract_numbers_tool(minuend: float, subtrahend: float) -> float:
    """Subtract two numbers.

    Args:
        minuend: First operand (value from which *subtrahend* will be subtracted).
        subtrahend: Second operand to subtract.

    Returns:
        The mathematical result ``minuend - subtrahend``.
    """
    return subtract_numbers(minuend, subtrahend)


@make_tool
def round_to_decimals_tool(value: float, decimals: int) -> float:
    """Round *value* to a fixed number of decimal places.

    Args:
        value: The floating-point number to round.
        decimals: Desired number of decimal places.

    Returns:
        *value* rounded to *decimals* places.
    """
    return round_to_decimals(value, decimals)


# ---------------------------  exploration / noise tools  -------------------

@make_tool
def list_available_companies_tool() -> List[str]:
    """List every company name stored in the database.

    Returns:
        Alphabetically-sorted list of company names.
    """
    return list_available_companies()


@make_tool
def list_metrics_for_company_tool(company_id: int) -> List[str]:
    """List distinct metrics recorded for a given company.

    Args:
        company_id: Numeric company identifier.

    Returns:
        List of metric names associated with *company_id*.
    """
    return list_metrics_for_company(company_id)


@make_tool
def get_average_temperature_tool(station_name: str, start_date: str, end_date: str) -> float:
    """Return mean temperature at a weather station between two dates.

    (A distraction – not needed for the financial task.)

    Args:
        station_name: Name of the weather station.
        start_date: Inclusive ISO-formatted start date (YYYY-MM-DD).
        end_date: Inclusive ISO-formatted end date (YYYY-MM-DD).

    Returns:
        Mean temperature in °C for the specified interval.
    """
    return get_average_temperature(station_name, start_date, end_date)


@make_tool
def get_fuel_price_tool(fuel_name: str, date: str) -> float:
    """Return market price of *fuel_name* on *date*.

    Another distraction – unrelated to the core task.

    Args:
        fuel_name: Name of the fuel (e.g. "Natural Gas").
        date: ISO date (YYYY-MM-DD).

    Returns:
        Price per unit in USD on the specified date.
    """
    return get_fuel_price(fuel_name, date)


# All tools exposed to the agent
TOOLS = [
    get_company_id_tool,
    get_metric_id_tool,
    get_financial_fact_tool,
    subtract_numbers_tool,
    round_to_decimals_tool,
    # --- distractions ---
    list_available_companies_tool,
    list_metrics_for_company_tool,
    get_average_temperature_tool,
    get_fuel_price_tool,
]


# ---------------------------------------------------------------------------
# Utility to build a ToolCallingAgent equipped with our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the model provider.
        api_base: Optional alternate base URL for the API.

    Returns:
        Configured ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=TOOLS, model=model, max_steps=12, verbosity_level=20, return_full_result=True)


# ---------------------------------------------------------------------------
# Command-line entry-point
# ---------------------------------------------------------------------------


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM-powered financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path for JSON containing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI-compatible endpoint")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to primitive types for JSON serialisation
    serialisable_messages: List[dict] = []
    for m in result.messages:
        if hasattr(m, "model_dump"):
            serialisable_messages.append(m.model_dump())
        else:
            serialisable_messages.append({"content": str(m)})

    verbose_payload = {"answer": final_answer, "messages": serialisable_messages}
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()