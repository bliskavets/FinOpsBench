import argparse
import json
from pathlib import Path
from typing import List, Dict, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as e:  # pragma: no cover – the eval harness must provide this
    raise ImportError(
        "The 'smolagents' package is required for this agent. Install it with `pip install smolagents`."
    )

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_investments,
    search_investments_by_substring,
    get_investment_metadata,
    list_years_available,
    list_metrics_for_investment_year,
    get_metric_value_millions,
    compute_ratio,
    list_investments_by_country,
    top_n_investments_by_metric,
)

# ---------------------------------------------------------------------------
# Wrap each helper function with the @make_tool decorator so the LLM can call
# them.  **Important**: each docstring MUST describe *every* argument so that
# smolagents can derive an OpenAI-compatible JSON schema.  The earlier version
# threw a DocstringParsingException because the parameter descriptions were
# missing—this file fixes that.
# ---------------------------------------------------------------------------

@make_tool
def list_all_investments_tool() -> List[str]:  # noqa: D401
    """Return an alphabetically-sorted list of **all** investment names stored in the database.
    
    Returns:
        A list of investment names (strings).
    """
    return list_all_investments()


@make_tool
def search_investments_by_substring_tool(substring: str) -> List[str]:  # noqa: D401
    """Find investment names that contain the provided *substring* (case-insensitive).
    
    Args:
        substring: The fragment of text to search for inside each investment name.
            Example: "bm&fbovespa".
    Returns:
        A list with the matching investment names.  An empty list is returned
        if no names match.
    """
    return search_investments_by_substring(substring)


@make_tool
def get_investment_metadata_tool(name: str) -> Optional[Dict[str, str]]:  # noqa: D401
    """Retrieve metadata about an investment.
    
    Args:
        name: The canonical name of the investment whose metadata should be
            fetched.
    Returns:
        A dictionary with keys ``sector`` and ``country`` if the investment is
        found, otherwise ``None``.
    """
    return get_investment_metadata(name)


@make_tool
def list_years_available_tool(investment_name: str) -> List[int]:  # noqa: D401
    """List fiscal years for which *any* metric exists in the database.
    
    Args:
        investment_name: Canonical investment name.
    Returns:
        List of integer years sorted in ascending order.
    """
    return list_years_available(investment_name)


@make_tool
def list_metrics_for_investment_year_tool(investment_name: str, year: int) -> List[str]:  # noqa: D401
    """Enumerate the metric names available for a given investment/year pair.
    
    Args:
        investment_name: Canonical investment name.
        year: Four-digit fiscal year (e.g., 2012).
    Returns:
        List of metric names (strings) sorted alphabetically.
    """
    return list_metrics_for_investment_year(investment_name, year)


@make_tool
def get_metric_value_millions_tool(investment_name: str, year: int, metric_name: str) -> Optional[float]:  # noqa: D401
    """Fetch the numeric *metric value* (in millions of currency units).
    
    Args:
        investment_name: Canonical investment name.
        year: Four-digit fiscal year.
        metric_name: Name of the metric to retrieve, such as ``"fair_value"``
            or ``"cost_basis"``.
    Returns:
        The metric value as a floating-point number, or ``None`` if the metric
        does not exist.
    """
    return get_metric_value_millions(investment_name, year, metric_name)


@make_tool
def compute_ratio_tool(numerator: float, denominator: float, precision: int = 2) -> str:  # noqa: D401
    """Compute *numerator / denominator* and return it formatted to ``precision`` decimals.
    
    Args:
        numerator: The number that will appear in the numerator of the ratio.
        denominator: The number that will appear in the denominator of the ratio.
        precision: Number of decimal places to include in the formatted result.
            Defaults to 2.
    Returns:
        The formatted ratio as a string (e.g., "2.63").
    """
    return compute_ratio(numerator, denominator, precision)


@make_tool
def list_investments_by_country_tool(country: str) -> List[str]:  # noqa: D401
    """Return investments domiciled in a specific *country* (distraction tool).
    
    Args:
        country: Country name (case-insensitive), e.g., "Brazil".
    Returns:
        Alphabetically-sorted list of investment names based in the country.
    """
    return list_investments_by_country(country)


@make_tool
def top_n_investments_by_metric_tool(year: int, metric_name: str, n: int = 3) -> List[Tuple[str, float]]:  # noqa: D401
    """Return the *n* investments with the highest value for the given metric/year.
    
    Args:
        year: Four-digit fiscal year.
        metric_name: Metric to rank on (e.g., "fair_value").
        n: Number of top records to return.  Defaults to 3.
    Returns:
        A list of tuples ``(investment_name, metric_value)`` ordered from
        highest to lowest ``metric_value``.
    """
    return top_n_investments_by_metric(year, metric_name, n)


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent wired up to our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* with all finance-disclosure tools pre-registered.
    
    Args:
        model_name: Underlying chat model identifier (e.g., "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (if required).
        api_base: Alternative REST endpoint for model provider (optional).
    Returns:
        Configured ``ToolCallingAgent`` instance ready to ``run()``.
    """
    tools = [
        list_all_investments_tool,
        search_investments_by_substring_tool,
        get_investment_metadata_tool,
        list_years_available_tool,
        list_metrics_for_investment_year_tool,
        get_metric_value_millions_tool,
        compute_ratio_tool,
        list_investments_by_country_tool,
        top_n_investments_by_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=15,   # generous budget for exploration
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system prompt and persist both concise and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the LLM agent for the finance-disclosure task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's *final answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with reasoning & tool-calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    #    • args.output:          just the final answer string (stripped)
    #    • args.output_verbose:  JSON w/ answer and entire message history
    Path(args.output).write_text(run_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
