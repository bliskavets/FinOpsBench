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
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment provides it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_company_id,
    list_all_companies,
    get_dividend_amount,
    list_dividend_years,
    compute_percentage_change,
    get_fx_rate,
    get_market_index_value,
)

###############################################################################
#                         ── Wrapped tool functions ──                       #
# smolagents needs rich docstrings for automatic JSON-schema extraction.      #
###############################################################################

@_make_tool
def lookup_company_id_tool(company_name: str) -> int:
    """Return the internal numeric identifier for a company.

    Args:
        company_name: The *human-readable* company name, exactly as it appears
            in the scenario narrative (e.g. "Celanese Corporation").

    Returns:
        The database primary-key (integer) that uniquely identifies the
        requested company.
    """
    return lookup_company_id(company_name)


@_make_tool
def list_all_companies_tool() -> List[str]:
    """List every company stored in the synthetic database.

    Returns:
        A list of company names sorted alphabetically.
    """
    return list_all_companies()


@_make_tool
def get_dividend_amount_tool(company_id: int, year: int, dividend_type: str = "cash") -> float:
    """Fetch the dividend amount a company received in a specific year.

    Args:
        company_id: Internal numeric identifier obtained via
            ``lookup_company_id_tool``.
        year: Fiscal year for which to retrieve the dividend (e.g. 2010).
        dividend_type: Category of dividend ("cash", "stock", etc.). Defaults
            to "cash".

    Returns:
        Dividend amount expressed in *millions of USD*.
    """
    return get_dividend_amount(company_id, year, dividend_type)


@_make_tool
def list_dividend_years_tool(company_id: int, dividend_type: str = "cash") -> List[int]:
    """Return the years in which a company reports a given dividend type.

    Args:
        company_id: Internal numeric identifier for the company.
        dividend_type: Dividend category to filter on (defaults to "cash").

    Returns:
        A sorted list of fiscal-year integers.
    """
    return list_dividend_years(company_id, dividend_type)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value: Baseline quantity.
        new_value: Updated quantity.

    Returns:
        Percentage change calculated as ``(new − old) / old * 100``.
    """
    return compute_percentage_change(old_value, new_value)


# --- Distractor tools (kept to mirror environment but irrelevant) -----------

@_make_tool
def get_fx_rate_tool(year: int, currency_code: str = "EUR") -> float:
    """Retrieve a foreign-exchange rate (currency → USD) for the given year.

    Args:
        year: Calendar year (e.g., 2012).
        currency_code: ISO currency code (default "EUR").

    Returns:
        The FX rate expressed as *currency units per USD*.
    """
    return get_fx_rate(year, currency_code)


@_make_tool
def get_market_index_value_tool(index_name: str, year: int) -> float:
    """Return the synthetic value for a market index in a certain year.

    Args:
        index_name: Name of the market index (e.g., "S&P 500").
        year: Calendar year.

    Returns:
        Index level as a float.  This tool is a distraction for agents.
    """
    return get_market_index_value(index_name, year)


# ---------------------------------------------------------------------------
# Helper to assemble the LLM agent with all wrapped tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: OpenAI chat-model name.
        api_key: OpenAI API key.
        api_base: Optional custom API base URL.

    Returns:
        A fully-configured ToolCallingAgent instance.
    """
    tool_suite = [
        lookup_company_id_tool,
        list_all_companies_tool,
        get_dividend_amount_tool,
        list_dividend_years_tool,
        compute_percentage_change_tool,
        get_fx_rate_tool,
        get_market_index_value_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tool_suite,
        max_steps=10,
        verbosity_level=20,       # record detailed reasoning
        return_full_result=True,  # capture messages & tool-calls
    )


# ---------------------------------------------------------------------------
#                             CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative runner
    """Execute the agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning & tool-calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()