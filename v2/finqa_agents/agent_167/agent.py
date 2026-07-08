import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents imports (provided in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – `smolagents` must exist in eval env
    raise ImportError("Missing `smolagents` package. Install it with `pip install smolagents`. ") from exc

# ---------------------------------------------------------------------------
# Domain-specific database abstraction functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    search_companies,
    get_company_id,
    list_metric_codes,
    get_metric_code_by_name,
    list_years_for_company,
    get_report_id,
    get_metric_value,
    get_raw_metric_string,
    get_metric_unit,
)

###############################################################################
# Tool wrappers – every public DB helper is wrapped so that the LLM can call it
###############################################################################

@make_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies stored in the database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_companies()


@make_tool
def search_companies_tool(keyword: str) -> List[str]:
    """Search company names that contain a given **keyword**.

    Args:
        keyword: Sub-string to look for (case-insensitive).

    Returns:
        A list of matching company names.
    """
    return search_companies(keyword)


@make_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate a **company_name** into its internal numeric identifier.

    Args:
        company_name: Exact company name as stored in the database.

    Returns:
        The corresponding *company_id*.
    """
    return get_company_id(company_name)


@make_tool
def list_metric_codes_tool() -> List[Tuple[str, str]]:
    """List all available financial metrics.

    Returns:
        A list of tuples ``(metric_code, metric_name)`` ordered by name.
    """
    return list_metric_codes()


@make_tool
def get_metric_code_by_name_tool(metric_name: str) -> str:
    """Retrieve the *metric_code* for the given **metric_name**.

    Args:
        metric_name: Human-readable metric name (exact match).

    Returns:
        The corresponding metric code.
    """
    return get_metric_code_by_name(metric_name)


@make_tool
def list_years_for_company_tool(company_id: int) -> List[int]:
    """List fiscal years for which a company filed reports.

    Args:
        company_id: Internal numeric identifier of the company.

    Returns:
        A sorted list of fiscal years (e.g. ``[1999, 2000, …]``).
    """
    return list_years_for_company(company_id)


@make_tool
def get_report_id_tool(company_id: int, year: int) -> int:
    """Return the report identifier for a given company and year.

    Args:
        company_id: Internal company identifier.
        year: Fiscal year of the desired report (e.g. 2002).

    Returns:
        The *report_id* that links to the metric values.
    """
    return get_report_id(company_id, year)


@make_tool
def get_metric_value_tool(report_id: int, metric_code: str) -> float:
    """Return the absolute numeric value for *metric_code* inside *report_id*.

    Args:
        report_id: Identifier of the annual report.
        metric_code: Short code of the metric (e.g. "IA").

    Returns:
        The numeric amount stored in the database (always positive).
    """
    return get_metric_value(report_id, metric_code)


@make_tool
def get_raw_metric_string_tool(report_id: int, metric_code: str) -> str:
    """Return the raw string (with "$", commas, parentheses) for a metric.

    Args:
        report_id: Identifier of the annual report.
        metric_code: Short code of the metric (e.g. "IA").

    Returns:
        A verbatim string exactly as it appears in the filing.
    """
    return get_raw_metric_string(report_id, metric_code)


@make_tool
def get_metric_unit_tool(metric_code: str) -> str:
    """Return the measurement unit associated with a metric.

    Args:
        metric_code: Short code of the metric (e.g. "IA").

    Returns:
        A string such as "USD_thousands".
    """
    return get_metric_unit(metric_code)


###############################################################################
# Helper: construct ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to all database tools.

    Args:
        model_name: Chat-model identifier understood by *smolagents*.
        api_key: Provider API key (passed through to underlying client).
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        A configured ``ToolCallingAgent`` ready for inference.
    """

    tools = [
        list_companies_tool,
        search_companies_tool,
        get_company_id_tool,
        list_metric_codes_tool,
        get_metric_code_by_name_tool,
        list_years_for_company_tool,
        get_report_id_tool,
        get_metric_value_tool,
        get_raw_metric_string_tool,  # distractor
        get_metric_unit_tool,        # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,
        verbosity_level=0,   # keep stdout clean; full trace saved separately
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    answer_text: str = getattr(result, "output", str(result)).strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(answer_text)

    verbose_payload = {
        "output": answer_text,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in getattr(result, "messages", [])],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
