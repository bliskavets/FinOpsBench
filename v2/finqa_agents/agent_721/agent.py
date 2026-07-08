import argparse
import json
from pathlib import Path
from typing import List, Optional, Union

from smolagents.models import OpenAIModel
from smolagents.tools import tool as make_tool
from smolagents import ToolCallingAgent

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (import from our augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies_by_sector,
    list_report_dates,
    get_metric_value,
    get_first_report_date_in_year,
    get_quarterly_dividends,
)

# ---------------------------------------------------------------------------
# Tool wrappers – they MUST have complete type hints so that *smolagents*
# can automatically derive the JSON schema presented to the LLM.
# ---------------------------------------------------------------------------


@make_tool
def list_companies_by_sector_tool(sector: str) -> List[str]:  # type: ignore[valid-type]
    """Return the names of all companies that operate within *sector*.

    Args:
        sector: Sector name (e.g. "Semiconductors").

    Returns:
        A list with company names that belong to the given sector.
    """

    return list_companies_by_sector(sector)


@make_tool
def list_report_dates_tool(  # type: ignore[valid-type]
    company_name: str,
    metric_type: str = "cumulative_total_return",
) -> List[str]:
    """Return every report date for *company_name* that has *metric_type*.

    Args:
        company_name: Exact company name as stored in the DB.
        metric_type: Metric type to filter for (default ``"cumulative_total_return"``).

    Returns:
        A list of ISO date strings (YYYY-MM-DD) sorted ascending.
    """

    return list_report_dates(company_name, metric_type)


@make_tool
def get_metric_value_tool(  # type: ignore[valid-type]
    company_name: str,
    report_date: str,
    metric_type: str = "cumulative_total_return",
) -> Optional[float]:
    """Fetch the numeric *metric_type* value for *company_name* on *report_date*.

    Args:
        company_name: Company whose metric is required.
        report_date: ISO date string (YYYY-MM-DD).
        metric_type: Desired metric (default ``"cumulative_total_return"``).

    Returns:
        The metric value as a float, or ``None`` if not present.
    """

    return get_metric_value(company_name, report_date, metric_type)


@make_tool
def get_first_report_date_in_year_tool(  # type: ignore[valid-type]
    company_name: str,
    year: int,
    metric_type: str = "cumulative_total_return",
) -> Optional[str]:
    """Return the earliest report date in *year* that has *metric_type*.

    Args:
        company_name: Exact company name.
        year: Calendar year (e.g. 2012).
        metric_type: Metric type to filter for.

    Returns:
        The first matching date as ISO string, or ``None`` if no match exists.
    """

    return get_first_report_date_in_year(company_name, year, metric_type)


@make_tool
def get_quarterly_dividends_tool(  # type: ignore[valid-type]
    company_name: str,
    start_year: int,
    end_year: int,
) -> List[float]:
    """Return all per-share dividends declared between *start_year* and *end_year*.

    Args:
        company_name: Exact company name.
        start_year: Earliest fiscal year to include (inclusive).
        end_year: Latest fiscal year to include (inclusive).

    Returns:
        A list of dividend amounts (floats) ordered by ex-dividend date.
    """

    return get_quarterly_dividends(company_name, start_year, end_year)


# ---------------------------------------------------------------------------
# Helper that builds the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to our wrappers."""

    tools = [
        list_companies_by_sector_tool,
        list_report_dates_tool,
        get_metric_value_tool,
        get_first_report_date_in_year_tool,
        get_quarterly_dividends_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance-QA agent that can call predefined tools.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # Ensure the messages are JSON serialisable
    messages_serialisable: List[Union[str, dict]] = []
    for m in result.messages:
        # Dataclass objects from smolagents implement .model_dump(); fall back to str()
        if hasattr(m, "model_dump"):
            messages_serialisable.append(m.model_dump())  # type: ignore[attr-defined]
        else:
            messages_serialisable.append(str(m))

    verbose_payload = {
        "output": result.output,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
