import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided in evaluation env): smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers exposed as tools
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    list_available_metrics,
    list_contractual_categories,
    get_obligation_amount,
    compute_sum_across_categories,
    get_random_interest_rate,
    get_exchange_rate,
)

###############################################################################
# Utility wrappers – each gets a detailed docstring w/ *all* parameter specs so
# that smolagents can auto-generate a JSON schema without errors.
###############################################################################


@_tool
def list_fiscal_years_tool() -> List[int]:
    """Return the fiscal years for which contractual-obligation data exist.

    Returns:
        List[int]: Sorted list of fiscal-year integers (e.g. ``[2016, 2017]``).
    """

    return list_fiscal_years()


@_tool
def list_available_metrics_tool() -> List[str]:
    """Return the canonical metric identifiers.

    Examples include ``"total"``, ``"lt_1_year"`` and ``"1_3_years"``.

    Returns:
        List[str]: List of metric strings.
    """

    return list_available_metrics()


@_tool
def list_contractual_categories_tool(year: int) -> List[str]:
    """List the obligation categories that have data for the given *year*.

    Args:
        year (int): Fiscal year of interest (e.g. ``2017``).

    Returns:
        List[str]: Category names available for that year, including the roll-up
        line "total".
    """

    return list_contractual_categories(year)


@_tool
def get_obligation_amount_tool(category: str, metric: str, year: int) -> float:
    """Return the numeric amount (in millions of USD) for the triple provided.

    Args:
        category (str): Obligation category name (case-insensitive).
        metric   (str): Metric identifier such as ``"total"`` or ``"lt_1_year"``.
        year     (int): Fiscal year.

    Returns:
        float: Dollar amount expressed in *millions*.
    """

    return get_obligation_amount(category, metric, year)


@_tool
def compute_sum_across_categories_tool(metric: str, year: int) -> float:
    """Sum amounts across *all* categories for a given metric and year.

    The grand-total row (category name ``"total"``) is **excluded** so callers
    may independently derive the total.

    Args:
        metric (str): Metric identifier (e.g., ``"total"``).
        year   (int): Fiscal year.

    Returns:
        float: Aggregate amount in millions of USD.
    """

    return compute_sum_across_categories(metric, year)

###############################################################################
# Distractor tools – not required for the solution but available to the agent
###############################################################################


@_tool
def get_random_interest_rate_tool(year: int) -> float:
    """Return a made-up average interest rate (%) for the supplied year.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Pseudo-random rate between ~0.5 % and 7.5 %.
    """

    return get_random_interest_rate(year)


@_tool
def get_exchange_rate_tool(currency_code: str) -> float:
    """Return a pseudo exchange rate versus USD for *currency_code*.

    Args:
        currency_code (str): ISO-4217 currency code (e.g., ``"EUR"``).

    Returns:
        float: Fabricated exchange-rate value.
    """

    return get_exchange_rate(currency_code)


# ---------------------------------------------------------------------------
# Collect all Tool objects for the agent constructor
# ---------------------------------------------------------------------------
_TOOL_OBJECTS = [
    list_fiscal_years_tool,
    list_available_metrics_tool,
    list_contractual_categories_tool,
    get_obligation_amount_tool,
    compute_sum_across_categories_tool,
    get_random_interest_rate_tool,
    get_exchange_rate_tool,
]


def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to our tool suite."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=_TOOL_OBJECTS, model=model, max_steps=12, return_full_result=True)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent on the given system prompt and store its answer."""

    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store agent reasoning & calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if applicable)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist the verbose payload (messages, etc.) for debugging
    verbose_payload = {
        "final_answer": result.output,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
