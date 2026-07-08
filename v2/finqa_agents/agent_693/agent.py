import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict

# ---------------------------------------------------------------------------
# smolagents imports ---------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – the eval env will supply it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolkit) -------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_subsidiaries_in_region,
    get_statutory_capital_surplus_for_subsidiary,
    get_statutory_net_income_for_subsidiary,
    compute_income_to_capital_ratio,
    # --- Decoys (increase search-space) -----------------------------------
    get_currency_rate,
    convert_usd_to_currency,
    get_regulatory_buffer_for_subsidiary,
)

# ---------------------------------------------------------------------------
# Wrapper helpers – every function exposed to the LLM *must* have a docstring
# that documents **all** parameters, otherwise smolagents fails to build the
# JSON schema.  We follow the simple "Args / Returns" style used in the sample
# below. --------------------------------------------------------------------
# ---------------------------------------------------------------------------

@make_tool
def list_subsidiaries_in_region_tool(region: str) -> List[str]:
    """Return the names of all subsidiaries that belong to *region*.

    Args:
        region: Geographic region string (e.g., "Bermuda", "US").

    Returns:
        A list containing each subsidiary name that has ``region`` as its
        registered operating region. The list is sorted alphabetically.
    """
    return list_subsidiaries_in_region(region)


@make_tool
def get_statutory_capital_surplus_for_subsidiary_tool(subsidiary_name: str, year: int) -> float:
    """Fetch the statutory *capital & surplus* figure for one subsidiary.

    Args:
        subsidiary_name: Exact legal name of the subsidiary (as stored in the
            database).
        year: Fiscal year (e.g., 2009).

    Returns:
        Capital & surplus expressed in **millions of USD** for the given
        ``subsidiary_name`` and ``year``.
    """
    return get_statutory_capital_surplus_for_subsidiary(subsidiary_name, year)


@make_tool
def get_statutory_net_income_for_subsidiary_tool(subsidiary_name: str, year: int) -> float:
    """Fetch the statutory *net income* figure for one subsidiary.

    Args:
        subsidiary_name: Exact legal name of the subsidiary.
        year: Fiscal year (e.g., 2009).

    Returns:
        Net income expressed in **millions of USD** for the specified
        subsidiary and year.
    """
    return get_statutory_net_income_for_subsidiary(subsidiary_name, year)


@make_tool
def compute_income_to_capital_ratio_tool(net_income_total: float, capital_total: float, as_string: bool = True) -> str:
    """Compute the *income-to-capital* ratio.

    Args:
        net_income_total: The aggregated net income (millions USD) that will be
            used as the numerator.
        capital_total: The aggregated capital & surplus figure (millions USD)
            that will be used as the denominator.
        as_string: If ``True`` (default) the function returns a formatted
            percentage string such as "26.6%".  If ``False`` the raw float
            (e.g., 26.6) is returned.

    Returns:
        The income-to-capital ratio either as a formatted string or raw float
        depending on ``as_string``.
    """
    return compute_income_to_capital_ratio(net_income_total, capital_total, as_string=as_string)

# ---------------------------------------------------------------------------
# Optional / decoy tools ----------------------------------------------------
# ---------------------------------------------------------------------------

@make_tool
def get_currency_rate_tool(year: int, currency: str) -> float:
    """Retrieve the USD conversion rate for ``currency`` in ``year`` (decoy).

    Args:
        year: Calendar year (e.g., 2009).
        currency: ISO currency code (e.g., "EUR").

    Returns:
        The amount of *local currency* equal to 1 USD for the given year.
    """
    return get_currency_rate(year, currency)


@make_tool
def convert_usd_to_currency_tool(amount_usd: float, year: int, currency: str) -> float:
    """Convert a USD amount into the specified currency (decoy).

    Args:
        amount_usd: Monetary amount expressed in USD.
        year: Calendar year whose FX rate should be applied.
        currency: ISO currency code to convert into.

    Returns:
        Equivalent amount in the target currency.
    """
    return convert_usd_to_currency(amount_usd, year, currency)


@make_tool
def get_regulatory_buffer_for_subsidiary_tool(subsidiary_name: str, year: int) -> Dict[str, float]:
    """Return solvency buffer requirements for a subsidiary (decoy).

    Args:
        subsidiary_name: Legal name of the subsidiary.
        year: Fiscal year.

    Returns:
        A dictionary containing keys ``required_pct`` and ``buffer_amt``.
    """
    return get_regulatory_buffer_for_subsidiary(subsidiary_name, year)


# ---------------------------------------------------------------------------
# Agent factory -------------------------------------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to all tools.

    Args:
        model_name: Underlying chat model identifier recognised by
            ``smolagents`` (defaults to OpenAI's ``gpt-3.5-turbo-0613``).
        api_key: API key for the model provider.
        api_base: Optional custom API base URL (useful for Azure/OpenAI-proxy).

    Returns:
        An initialised ``ToolCallingAgent`` ready to ``run(prompt)``.
    """

    tool_objects = [
        # Core tools
        list_subsidiaries_in_region_tool,
        get_statutory_capital_surplus_for_subsidiary_tool,
        get_statutory_net_income_for_subsidiary_tool,
        compute_income_to_capital_ratio_tool,
        # Decoys
        get_currency_rate_tool,
        convert_usd_to_currency_tool,
        get_regulatory_buffer_for_subsidiary_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool-calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier recognised by smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent ------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ---------------------------------------------------
    # Final answer (trim any whitespace)
    Path(args.output).write_text(run_result.output.strip())

    # Verbose JSON (tool calls, messages, etc.) – serialise via default=str to
    # handle any non-serialisable objects gracefully.
    Path(args.output_verbose).write_text(json.dumps(run_result, default=str, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()