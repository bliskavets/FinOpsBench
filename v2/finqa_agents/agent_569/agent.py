import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from the augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after smolagents guard
    list_companies,
    get_company_id,
    list_metric_codes,
    get_metric_id,
    get_metric_description,
    search_metrics_by_keyword,
    get_metric_value,
    fetch_time_series,
    calculate_difference,
    format_as_signed_one_decimal,
    get_economic_indicator,
)

# ---------------------------------------------------------------------------
# Every helper is wrapped in a smolagents tool.  IMPORTANT:  smolagents parses
# the docstrings to build a JSON schema – they **must** follow Google-style
# ("Args:" / "Returns:") sections so that the parser finds all argument
# descriptions.  Using Numpy-style ("Parameters\n----------") was the source of
# the earlier crash – we fix that here.
# ---------------------------------------------------------------------------


@_tool
def list_companies_tool() -> List[str]:
    """Return the list of company names stored in the database.

    Returns:
        List[str]: All company names in alphabetical order.
    """

    return list_companies()


@_tool
def get_company_id_tool(company_name: str) -> int:
    """Translate *company_name* to its internal numeric identifier.

    Args:
        company_name (str): Full legal name of the company (e.g. "Entergy Corporation").

    Returns:
        int: Primary-key value from the ``companies`` table.
    """

    return get_company_id(company_name)


@_tool
def list_metric_codes_tool() -> List[str]:
    """List every metric code available in the database.

    Returns:
        List[str]: Metric codes such as "DEBT_TO_CAPITAL".
    """

    return list_metric_codes()


@_tool
def get_metric_id_tool(metric_code: str) -> int:
    """Return the numeric identifier for *metric_code*.

    Args:
        metric_code (str): Metric code to look up (e.g. "DEBT_TO_CAPITAL").

    Returns:
        int: Primary-key value from the ``metrics`` table.
    """

    return get_metric_id(metric_code)


@_tool
def get_metric_description_tool(metric_code: str) -> str:
    """Fetch the human-readable description of *metric_code*.

    Args:
        metric_code (str): Code whose description is requested.

    Returns:
        str: Text from the ``description`` column of the ``metrics`` table.
    """

    return get_metric_description(metric_code)


@_tool
def search_metrics_by_keyword_tool(keyword: str) -> List[str]:
    """Find metric codes whose description contains *keyword* (case-insensitive).

    Args:
        keyword (str): Search term, e.g. "debt".

    Returns:
        List[str]: Matching metric codes.
    """

    return search_metrics_by_keyword(keyword)


@_tool
def get_metric_value_tool(company_name: str, metric_code: str, year: int) -> float:
    """Retrieve the numeric value for a (company, metric, year) triple.

    Args:
        company_name (str): Company name.
        metric_code  (str): Metric code (e.g. "DEBT_TO_CAPITAL").
        year         (int): Fiscal year (e.g. 2009).

    Returns:
        float: Ratio expressed in percentage-points.
    """

    return get_metric_value(company_name, metric_code, year)


@_tool
def fetch_time_series_tool(company_name: str, metric_code: str) -> dict:
    """Return all yearly values for *metric_code* of *company_name*.

    Args:
        company_name (str): Company whose series is requested.
        metric_code  (str): Metric to fetch.

    Returns:
        Dict[int, float]: Mapping from year to value.
    """

    return fetch_time_series(company_name, metric_code)


@_tool
def calculate_difference_tool(old_value: float, new_value: float) -> float:
    """Compute the change in percentage points (Δ = new − old).

    Args:
        old_value (float): Baseline value.
        new_value (float): Comparison value.

    Returns:
        float: Difference in percentage points.
    """

    return calculate_difference(old_value, new_value)


@_tool
def format_as_signed_one_decimal_tool(value: float) -> str:
    """Format *value* with one decimal place, preserving the minus sign.

    Args:
        value (float): Number to format.

    Returns:
        str: Formatted string such as "-2.4" or "3.1".
    """

    return format_as_signed_one_decimal(value)


@_tool
def get_economic_indicator_tool(country: str, indicator: str, year: int) -> Optional[float]:
    """Return a macro-economic indicator value (mostly a distraction).

    Args:
        country   (str): Country name (e.g. "USA").
        indicator (str): Indicator code (e.g. "GDP_GROWTH").
        year      (int): Calendar year.

    Returns:
        Optional[float]: Indicator value if present; ``None`` otherwise.
    """

    return get_economic_indicator(country, indicator, year)


# Consolidate all wrapped tools for the agent
ALL_TOOLS = [
    list_companies_tool,
    get_company_id_tool,
    list_metric_codes_tool,
    get_metric_id_tool,
    get_metric_description_tool,
    search_metrics_by_keyword_tool,
    get_metric_value_tool,
    fetch_time_series_tool,
    calculate_difference_tool,
    format_as_signed_one_decimal_tool,
    get_economic_indicator_tool,
]

# ---------------------------------------------------------------------------
# Factory: build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a smolagents *ToolCallingAgent* wired to our finance tools.

    Args:
        model_name (str, optional): Chat-model identifier. Defaults to ``"gpt-3.5-turbo-0613"``.
        api_key    (str, optional): OpenAI API key.
        api_base   (str, optional): Custom API base URL.

    Returns:
        ToolCallingAgent: Ready-to-run agent instance.
    """

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=1,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple imperative
    """Execute the agent on the supplied system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store full reasoning / tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the concise answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose metadata for debugging
    detailed = {
        "answer": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(detailed, indent=2))


if __name__ == "__main__":
    main()
