import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents (light-weight agent framework)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation env must supply smolagents
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic wrappers (augmented DB abstraction layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_years_with_liabilities,
    get_yearly_liability,
    get_component_liability,
    list_available_components,
    get_currency_rate,
    convert_currency,
    format_percentage,
    compute_year_over_year_change,
)

###############################################################################
# Tool wrappers – each function is decorated with @tool so that the LLM agent
#                 can call it via the OpenAI tool-calling interface.  The
#                 docstrings MUST fully describe every parameter; otherwise the
#                 JSON schema generator inside *smolagents* will raise an
#                 exception (this is what broke the previous version).
###############################################################################

@_make_tool
def list_years_with_liabilities_tool(start_year: int | None = None, end_year: int | None = None) -> List[int]:
    """Return all calendar years for which liability balances exist.

    Args:
        start_year:  Optional lowest year to include (inclusive).  If *None*,
            the range is unbounded on the lower side.
        end_year:    Optional highest year to include (inclusive).  If *None*,
            the range is unbounded on the upper side.

    Returns:
        A **sorted** list of years (integers) meeting the criteria.
    """
    return list_years_with_liabilities(start_year=start_year, end_year=end_year)


@_make_tool
def get_yearly_liability_tool(year: int) -> float:
    """Fetch the **total** indemnification & repurchase liability for *year*.

    Args:
        year: Fiscal/calendar year (e.g. ``2011``).

    Returns:
        The liability balance in **millions of USD** recorded at year-end.
    """
    return get_yearly_liability(year)


@_make_tool
def get_component_liability_tool(year: int, component: str) -> float:
    """Return the liability amount for a specific portfolio *component*.

    Args:
        year:      Fiscal/calendar year (e.g. ``2011``).
        component: Component label such as ``"Residential"`` or
                    ``"HomeEquity"``.

    Returns:
        Liability amount in millions of USD for the requested component.
    """
    return get_component_liability(year, component)


@_make_tool
def list_available_components_tool(year: int) -> List[str]:
    """List every component label present for *year* in the breakdown table.

    Args:
        year: Year for which to list components.

    Returns:
        A list of component names (strings).
    """
    return list_available_components(year)


@_make_tool
def get_currency_rate_tool(year: int, currency: str) -> float:
    """Provide the average annual FX rate (*currency* → USD) for *year*.

    Args:
        year:     Calendar year (e.g. ``2011``).
        currency: ISO currency code, e.g. ``"EUR"``.

    Returns:
        Average FX rate expressing 1 unit of *currency* in USD.
    """
    return get_currency_rate(year, currency)


@_make_tool
def convert_currency_tool(amount: float, from_currency: str, to_currency: str, year: int) -> float:
    """Convert *amount* between two currencies using stored FX rates.

    Args:
        amount:        Monetary amount to convert.
        from_currency: ISO code the *amount* is currently denominated in.
        to_currency:   ISO code for the desired output currency.
        year:          Year whose FX rates should be used.

    Returns:
        Converted amount expressed in *to_currency*.
    """
    return convert_currency(amount, from_currency, to_currency, year)


@_make_tool
def format_percentage_tool(part: float, whole: float, decimals: int = 1) -> str:
    """Express *part* as a percentage of *whole*.

    Args:
        part:     Numerator value.
        whole:    Denominator value – must be non-zero.
        decimals: Number of decimal places to include (default 1).

    Returns:
        Percentage string (e.g. ``"44.2%"``).
    """
    return format_percentage(part, whole, decimals)


@_make_tool
def compute_year_over_year_change_tool(year: int) -> str:
    """Return the YoY percentage change in total liability for *year*.

    Args:
        year: Year for which to calculate the change versus *year-1*.

    Returns:
        Percentage change formatted with one decimal place and a trailing "%".
    """
    return compute_year_over_year_change(year)


###############################################################################
# Helper – assemble the agent with all wrapped tools
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to the above tool wrappers.

    Args:
        model_name: OpenAI chat-model identifier (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:    Optional OpenAI API key.
        api_base:   Optional custom API base URL.

    Returns:
        Configured ``ToolCallingAgent`` instance ready for `.run()`.
    """

    tool_list = [
        list_years_with_liabilities_tool,
        get_yearly_liability_tool,
        get_component_liability_tool,
        list_available_components_tool,
        get_currency_rate_tool,
        convert_currency_tool,
        format_percentage_tool,
        compute_year_over_year_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_list,
        model=model,
        max_steps=15,
        verbosity_level=20,  # include reasoning & tool traces
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent on the given system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Destination file for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Instantiate & run the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()