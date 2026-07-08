import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover –  smolagents expected in eval env
    raise ImportError("The 'smolagents' library is required to run this agent.") from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_categories_for_year,
    get_amount_kusd,
    convert_kusd_to_musd,
    get_debt_amount_musd,
    get_short_term_borrowings_musd,
    get_total_debt_musd,
    get_fx_rate,
)

# ---------------------------------------------------------------------------
#   Thin wrappers that expose the Python helpers above as JSON-serialisable
#   *tools* for the LLM.   IMPORTANT:   Every function decorated with @_tool
#   MUST have a docstring that documents *all* parameters; otherwise the
#   smolagents JSON-schema generator raises an error (this was the crash we
#   just observed).
# ---------------------------------------------------------------------------

@_tool
def list_available_years_tool() -> List[int]:
    """Return the fiscal years for which *any* debt entry exists.

    Returns:
        List[int]: A list of fiscal-year integers for which at least one debt
        record is present in the database.
    """
    return list_available_years()


@_tool
def list_categories_for_year_tool(year: int) -> List[str]:
    """List every debt-category name that has an entry for *year*.

    Args:
        year (int): The fiscal year of interest (e.g., ``2019``).

    Returns:
        List[str]: All category names (sorted alphabetically) that have a debt
        amount recorded for the supplied year.
    """
    return list_categories_for_year(year)


@_tool
def get_amount_kusd_tool(year: int, category: str) -> int:
    """Retrieve the amount (in *thousands* of USD) for a category/year pair.

    Args:
        year (int): Fiscal year to query (e.g., 2019).
        category (str): Debt-category *exact* name, such as
            ``"short-term borrowings"`` or ``"total debt"``.

    Returns:
        int: Monetary amount expressed in *thousands* of USD (kUSD).
    """
    return get_amount_kusd(year, category)


@_tool
def convert_kusd_to_musd_tool(amount_kusd: int) -> float:
    """Convert a kUSD amount to mUSD.

    Args:
        amount_kusd (int): Monetary value in thousands of USD.

    Returns:
        float: Same value expressed in *millions* of USD.
    """
    return convert_kusd_to_musd(amount_kusd)


@_tool
def get_debt_amount_musd_tool(year: int, category: str) -> float:
    """Return debt amount directly in millions of USD.

    Args:
        year (int): Fiscal year (e.g., 2019).
        category (str): Debt-category name.

    Returns:
        float: Monetary amount in *millions* of USD (mUSD).
    """
    return get_debt_amount_musd(year, category)


@_tool
def get_short_term_borrowings_musd_tool(year: int) -> float:
    """Shortcut for the “short-term borrowings” amount (mUSD).

    Args:
        year (int): Fiscal year (e.g., 2019).

    Returns:
        float: Short-term borrowings expressed in millions of USD.
    """
    return get_short_term_borrowings_musd(year)


@_tool
def get_total_debt_musd_tool(year: int) -> float:
    """Shortcut for the “total debt” amount (mUSD).

    Args:
        year (int): Fiscal year (e.g., 2019).

    Returns:
        float: Total debt in millions of USD.
    """
    return get_total_debt_musd(year)


@_tool
def get_fx_rate_tool(date: str, from_ccy: str = "USD", to_ccy: str = "EUR") -> float:
    """Return the spot FX rate for a given date (DEC0Y utility).

    Args:
        date (str): ISO date (YYYY-MM-DD) for which the FX rate is requested.
        from_ccy (str, optional): Base currency code. Defaults to "USD".
        to_ccy (str, optional): Quote currency code. Defaults to "EUR".

    Returns:
        float: Spot FX rate (quote units per one base-currency unit).
    """
    return get_fx_rate(date, from_ccy, to_ccy)


# ---------------------------------------------------------------------------
# Helper for constructing the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to all the wrappers above.

    Args:
        model_name (str): The ID of the chat model (e.g., ``"gpt-3.5-turbo"``).
        api_key (Optional[str]): API key for the LLM provider (OpenAI-style).
        api_base (Optional[str]): Alternative API base URL (optional).

    Returns:
        ToolCallingAgent: A fully initialised smolagents agent instance.
    """

    tool_registry = [
        list_available_years_tool,
        list_categories_for_year_tool,
        get_amount_kusd_tool,
        convert_kusd_to_musd_tool,
        get_debt_amount_musd_tool,
        get_short_term_borrowings_musd_tool,
        get_total_debt_musd_tool,
        get_fx_rate_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=llm,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the debt-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required).")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's full reasoning & tool-call trace will be stored.",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
