import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ----------------------------------------------------------------------------
# External dependency – `smolagents` must be available in the execution env
# ----------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation env will have it
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install it via `pip install smolagents`."
    ) from exc

# ----------------------------------------------------------------------------
# Domain-specific Python functions (imported from tools_augmented.py)
# ----------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    get_company_id,
    get_expense_type_id,
    get_functional_currency,
    get_historical_expense_millions_usd,
    get_forecast_expense_thousands_local,
    get_fx_rate_to_usd,
    convert_thousands_to_millions,
    convert_local_to_usd,
    calculate_growth_rate,
    get_quarterly_forecast_thousands_local,
    get_headcount,
)

###############################################################################
# •••  Wrap each underlying Python function as a `smolagents` *Tool*  •••
# The decorator requires that every argument appearing in the signature is
# documented in the docstring – otherwise JSON-schema generation fails.
###############################################################################


@_make_tool
def get_company_id_tool(company_name: str) -> int:
    """Return the internal `company_id` for a given company name.

    Args:
        company_name: The exact textual name of the company (e.g., "Analog Devices").

    Returns:
        The integer identifier associated with the supplied company.
    """
    return get_company_id(company_name)


@_make_tool
def get_expense_type_id_tool(expense_name: str) -> int:
    """Return the identifier for a particular expense category.

    Args:
        expense_name: Human-readable expense label (e.g., "Amortization – Intangibles").

    Returns:
        The integer `expense_type_id` corresponding to the label.
    """
    return get_expense_type_id(expense_name)


@_make_tool
def get_functional_currency_tool(company_id: int) -> str:
    """Fetch the functional (local) currency code used by a company.

    Args:
        company_id: The numerical identifier of the company.

    Returns:
        ISO 3-letter currency code (e.g., "USD", "EUR").
    """
    return get_functional_currency(company_id)


@_make_tool
def get_historical_expense_millions_usd_tool(
    company_id: int, fiscal_year: int, expense_type_id: int
) -> float:
    """Retrieve a historical expense amount in millions of USD.

    Args:
        company_id: Internal identifier of the company.
        fiscal_year: Fiscal year for which the data is requested (e.g., 2009).
        expense_type_id: Identifier of the expense category.

    Returns:
        The expense value expressed in *millions* of USD.
    """
    return get_historical_expense_millions_usd(company_id, fiscal_year, expense_type_id)


@_make_tool
def get_forecast_expense_thousands_local_tool(
    company_id: int, fiscal_year: int, expense_type_id: int
) -> int:
    """Retrieve a forecast expense amount in thousands of local-currency units.

    Args:
        company_id: Internal identifier of the company.
        fiscal_year: Fiscal year for the forecast (e.g., 2010).
        expense_type_id: Identifier of the expense category.

    Returns:
        Forecast amount expressed in *thousands* of the company's functional currency.
    """
    return get_forecast_expense_thousands_local(company_id, fiscal_year, expense_type_id)


@_make_tool
def get_fx_rate_to_usd_tool(currency_code: str, year: int) -> float:
    """Return the FX rate converting 1 unit of the currency into USD.

    Args:
        currency_code: ISO 3-letter currency code (e.g., "USD").
        year: Calendar year for which the rate is requested.

    Returns:
        The spot rate (float) such that `amount_local * rate = amount_usd`.
    """
    return get_fx_rate_to_usd(currency_code, year)


@_make_tool
def convert_thousands_to_millions_tool(amount_thousands: int) -> float:
    """Convert a numeric amount from thousands to millions.

    Args:
        amount_thousands: Monetary amount expressed in thousands.

    Returns:
        Same amount expressed in millions (float).
    """
    return convert_thousands_to_millions(amount_thousands)


@_make_tool
def convert_local_to_usd_tool(amount_local: float, fx_rate_to_usd: float) -> float:
    """Convert a local-currency amount into USD using the supplied FX rate.

    Args:
        amount_local: Value in local currency units.
        fx_rate_to_usd: Conversion rate (1 local unit ➔ ? USD).

    Returns:
        Equivalent amount expressed in USD.
    """
    return convert_local_to_usd(amount_local, fx_rate_to_usd)


@_make_tool
def calculate_growth_rate_tool(prev_amount: float, next_amount: float) -> float:
    """Compute the percentage growth (or decline) between two amounts.

    Args:
        prev_amount: Baseline amount.
        next_amount: Subsequent amount to compare against the baseline.

    Returns:
        Percentage change from `prev_amount` to `next_amount`.
    """
    return calculate_growth_rate(prev_amount, next_amount)

# --------------------------  Distraction / Noise tools  --------------------------


@_make_tool
def get_quarterly_forecast_thousands_local_tool(
    company_id: int, fiscal_qtr: str, expense_type_id: int
) -> Optional[int]:
    """Return quarterly forecast (thousands, local currency). *Not needed for the task.*

    Args:
        company_id: Internal identifier of the company.
        fiscal_qtr: Fiscal quarter string (e.g., "2020Q1").
        expense_type_id: Identifier of the expense category.

    Returns:
        Forecast amount (int) or `None` if no data exists.
    """
    return get_quarterly_forecast_thousands_local(company_id, fiscal_qtr, expense_type_id)


@_make_tool
def get_headcount_tool(company_id: int, region: str, year: int) -> Optional[int]:
    """Return employee headcount by region and year. *Irrelevant to amortization.*

    Args:
        company_id: Internal identifier of the company.
        region: Geographic region (e.g., "Americas").
        year: Calendar year.

    Returns:
        Headcount figure (int) or `None` if unavailable.
    """
    return get_headcount(company_id, region, year)

###############################################################################
# Build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a `ToolCallingAgent` wired up to all defined tools.

    Args:
        model_name: Identifier of the chat model to use.
        api_key: API key for the model provider.
        api_base: Optional custom API base URL.

    Returns:
        A configured `ToolCallingAgent` instance ready for use.
    """
    tool_objects: List[Tool] = [
        # Core tools – sufficient for the optimal reasoning path
        get_company_id_tool,
        get_expense_type_id_tool,
        get_functional_currency_tool,
        get_historical_expense_millions_usd_tool,
        get_forecast_expense_thousands_local_tool,
        get_fx_rate_to_usd_tool,
        convert_thousands_to_millions_tool,
        convert_local_to_usd_tool,
        calculate_growth_rate_tool,
        # Distractions
        get_quarterly_forecast_thousands_local_tool,
        get_headcount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple script interface
    """Run the LLM agent on the given system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the amortization-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store verbose run data")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL, if any")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    agent_result = agent.run(system_prompt)
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload: dict[str, Any] = {
        "output": agent_result.output,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
