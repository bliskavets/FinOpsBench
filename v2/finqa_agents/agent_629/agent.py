import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_companies,
    list_available_metrics,
    get_company_first_year,
    get_company_metric_years,
    get_company_metric_value,
    calculate_percentage_return,
    get_dividend_yield,
    get_holiday_name,
)

# NOTE: smolagents builds a JSON schema for each tool by parsing the docstring.
#       Every parameter listed in the function signature *must* have an entry
#       in the "Args:" section of the docstring.  Failure to do so raises the
#       `DocstringParsingException` we encountered earlier.  We therefore give
#       each wrapper an explicit Google-style docstring.

# ---------------------------------------------------------------------------
# 🔧  Tool wrappers – one per helper we want to expose to the LLM agent
# ---------------------------------------------------------------------------

@_tool
def list_available_companies_tool() -> List[str]:
    """Return every company / index name present in the synthetic database."""

    return list_available_companies()


@_tool
def list_available_metrics_tool() -> List[str]:
    """Return every financial metric that can be queried via the tools layer."""

    return list_available_metrics()


@_tool
def get_company_first_year_tool(company: str, metric: str | None = "CUMULATIVE_VALUE") -> Optional[int]:
    """Return the earliest fiscal year for which *metric* is recorded.

    Args:
        company: The exact company or index name as stored in the DB.
        metric:  The financial metric to inspect (defaults to ``"CUMULATIVE_VALUE"``).

    Returns:
        The first fiscal year (e.g., 2010) or ``None`` if no data is found.
    """

    return get_company_first_year(company, metric or "CUMULATIVE_VALUE")


@_tool
def get_company_metric_years_tool(company: str, metric: str | None = "CUMULATIVE_VALUE") -> List[int]:
    """List all fiscal years that have a recorded *metric* value for *company*.

    Args:
        company: The company / index whose data we want to inspect.
        metric:  Financial metric name (defaults to ``"CUMULATIVE_VALUE"``).

    Returns:
        A sorted list of fiscal-year integers (e.g., ``[2010, 2011, 2012]``).
    """

    return get_company_metric_years(company, metric or "CUMULATIVE_VALUE")


@_tool
def get_company_metric_value_tool(
    company: str,
    year: int,
    metric: str | None = "CUMULATIVE_VALUE",
) -> Optional[float]:
    """Retrieve the numeric *metric* value for *company* in *year*.

    Args:
        company: Company / index name.
        year:    Fiscal year of interest (e.g., 2014).
        metric:  Metric name (defaults to ``"CUMULATIVE_VALUE"``).

    Returns:
        The metric value as a float — or ``None`` if missing.
    """

    return get_company_metric_value(company, year, metric or "CUMULATIVE_VALUE")


@_tool
def calculate_percentage_return_tool(start_value: float, end_value: float) -> str:
    """Convert two monetary amounts into a rounded percentage-return string.

    Args:
        start_value: Beginning value of the investment (e.g., 100.0).
        end_value:   Ending value of the investment (e.g., 254.0).

    Returns:
        A human-readable percentage string such as ``"154%"``.
    """

    return calculate_percentage_return(start_value, end_value)


# ---------------------------------------------------------------------------
# 🎲  Distraction tools (not required for the optimal reasoning path)
# ---------------------------------------------------------------------------

@_tool
def get_dividend_yield_tool(company: str, year: int) -> Optional[float]:
    """Return the dividend yield for *company* in *year* (mostly a decoy).

    Args:
        company: Company / index name.
        year:    Fiscal year.

    Returns:
        Dividend yield as a float, or ``None`` if unavailable.
    """

    return get_dividend_yield(company, year)


@_tool
def get_holiday_name_tool(date_yyyy_mm_dd: str) -> Optional[str]:
    """Return the U.S. holiday (if any) on the given ISO-formatted date.

    Args:
        date_yyyy_mm_dd: Date string in the format ``YYYY-MM-DD``.

    Returns:
        Holiday name if the date is a holiday, otherwise ``None``.
    """

    return get_holiday_name(date_yyyy_mm_dd)


# ---------------------------------------------------------------------------
# 🔌  Helper to assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *smolagents* ToolCallingAgent wired to all declared tools."""

    all_tools = [
        list_available_companies_tool,
        list_available_metrics_tool,
        get_company_first_year_tool,
        get_company_metric_years_tool,
        get_company_metric_value_tool,
        calculate_percentage_return_tool,
        get_dividend_yield_tool,
        get_holiday_name_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# 🏁  CLI entry-point – mirrors the interface expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the shareholder-return QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent’s reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt (provides scenario, tools & question)
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent and obtain its answer
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs for the evaluation harness
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
