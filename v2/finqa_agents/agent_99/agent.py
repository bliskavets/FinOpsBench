import argparse
import json
import sys
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (the evaluation environment provides it)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it via pip before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_companies,
    get_company_ticker,
    get_company_sector,
    list_companies_by_sector,
    list_price_dates,
    get_company_close_price,
    get_first_recorded_close_price,
    get_last_recorded_close_price,
    list_market_indexes,
    get_index_close_price,
    compute_percentage_return,
)

###############################################################################
# Thin wrappers that expose the Python functions above as *smolagents* tools #
# Every docstring follows the **Google** style so that smolagents can parse   #
# argument descriptions without errors.                                       #
###############################################################################

@_tool
def list_all_companies_tool() -> List[str]:
    """Return an alphabetically-sorted list with the exact names of all companies.

    Returns:
        List[str]: Every company name present, sorted A→Z.
    """
    return list_all_companies()


@_tool
def get_company_ticker_tool(company_name: str) -> str:
    """Return the stock-ticker symbol for a company.

    Args:
        company_name (str): The exact company name for which the ticker is requested.

    Returns:
        str: The ticker symbol (for example, "DLPH").
    """
    return get_company_ticker(company_name)


@_tool
def get_company_sector_tool(company_name: str) -> str:
    """Return the sector/industry group to which a company belongs.

    Args:
        company_name (str): Exact company name stored in the database.

    Returns:
        str: The sector name (for example, "Automotive").
    """
    return get_company_sector(company_name)


@_tool
def list_companies_by_sector_tool(sector_name: str) -> List[str]:
    """List every company that resides in a specific sector.

    Args:
        sector_name (str): Sector label such as "Automotive", "Healthcare", etc.

    Returns:
        List[str]: Company names belonging to the sector.
    """
    return list_companies_by_sector(sector_name)


@_tool
def list_price_dates_tool(company_name: str) -> List[str]:
    """Return every date for which a closing price exists for a company.

    Args:
        company_name (str): Exact company name stored in the DB.

    Returns:
        List[str]: ISO-formatted dates (YYYY-MM-DD) sorted ascending.
    """
    return list_price_dates(company_name)


@_tool
def get_company_close_price_tool(company_name: str, iso_date: str) -> float:
    """Return the *close* price for a company on a specific date.

    Args:
        company_name (str): Exact name of the company.
        iso_date (str): Target date in ISO format (YYYY-MM-DD).

    Returns:
        float: Closing price/value recorded on that date.
    """
    return get_company_close_price(company_name, iso_date)


@_tool
def get_first_recorded_close_price_tool(company_name: str) -> Tuple[str, float]:
    """Return the earliest close-price record for a company.

    Args:
        company_name (str): Exact company name.

    Returns:
        Tuple[str, float]: (date, close_price) of the first record.
    """
    return get_first_recorded_close_price(company_name)


@_tool
def get_last_recorded_close_price_tool(company_name: str) -> Tuple[str, float]:
    """Return the latest close-price record for a company.

    Args:
        company_name (str): Exact company name.

    Returns:
        Tuple[str, float]: (date, close_price) of the latest record.
    """
    return get_last_recorded_close_price(company_name)


@_tool
def list_market_indexes_tool() -> List[str]:
    """Return the names of all market indexes stored in the database.

    Returns:
        List[str]: Every index name present.
    """
    return list_market_indexes()


@_tool
def get_index_close_price_tool(index_name: str, iso_date: str) -> float:
    """Return the closing level for a market index on a given date.

    Args:
        index_name (str): Exact name of the market index.
        iso_date (str): Date in ISO format (YYYY-MM-DD).

    Returns:
        float: Closing level of the index on that date.
    """
    return get_index_close_price(index_name, iso_date)


@_tool
def compute_percentage_return_tool(initial_value: float, final_value: float) -> float:
    """Compute the percentage return between two numeric values.

    Args:
        initial_value (float): Starting value.
        final_value (float): Ending value.

    Returns:
        float: Percentage change expressed as 100 × (final − initial) / initial.
    """
    return compute_percentage_return(initial_value, final_value)


###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* wired to the toolbox above.

    Args:
        model_name (str, optional): OpenAI-compatible chat-model ID.
        api_key (str, optional): OpenAI API key.
        api_base (str, optional): Alternative base URL for OpenAI-compatible endpoints.

    Returns:
        ToolCallingAgent: Ready-to-use agent instance.
    """

    toolbox = [
        list_all_companies_tool,
        get_company_ticker_tool,
        get_company_sector_tool,
        list_companies_by_sector_tool,
        list_price_dates_tool,
        get_company_close_price_tool,
        get_first_recorded_close_price_tool,
        get_last_recorded_close_price_tool,
        list_market_indexes_tool,
        get_index_close_price_tool,
        compute_percentage_return_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolbox,
        model=model,
        max_steps=12,          # generous budget for exploration
        verbosity_level=20,    # keep detailed traces for debugging
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401  (imperative mood allowed by project style)
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Run autonomous financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for full reasoning / tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if env-var is set)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI API base URL")
    args = parser.parse_args()

    # -------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # -------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # -------------------------------------------------------------------
    # 2️⃣  Build & execute the agent
    # -------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # -------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # -------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Save verbose artefacts for debugging (messages, tool calls, etc.)
    Path(args.output_verbose).write_text(json.dumps(result, default=str, indent=2), encoding="utf-8")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        sys.exit(1)