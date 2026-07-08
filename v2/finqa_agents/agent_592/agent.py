import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        'The "smolagents" package is required for agent execution. '
        'Install it with `pip install smolagents`.') from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_facilities_with_loc_limit,
    get_raw_loc_limit,
    get_raw_outstanding_loc,
    get_fx_rate,
    convert_to_usd,
    calculate_percentage_available,
)

###############################################################################
# smolagents parses Google-style ("Args:") docstrings to build the JSON schema
# that underpins tool calling.  The previous version used NumPy-style docs for
# some functions which caused a DocstringParsingException.  We switch every
# wrapped tool to Google style so that every argument is explicitly documented.
###############################################################################

@_make_tool
def list_facilities_with_loc_limit_tool() -> List[str]:
    """Return the canonical names of all credit facilities that have a letter-of-credit limit.

    Returns:
        List[str]: A list of facility names.
    """
    return list_facilities_with_loc_limit()


@_make_tool
def get_raw_loc_limit_tool(facility_name: str) -> Tuple[float, str]:
    """Fetch the latest LOC limit for a facility.

    Args:
        facility_name (str): The exact canonical name of the facility.

    Returns:
        Tuple[float, str]: ``(amount, currency)`` where *amount* is numeric and
        *currency* is an ISO currency code such as "USD" or "EUR".
    """
    return get_raw_loc_limit(facility_name)


@_make_tool
def get_raw_outstanding_loc_tool(facility_name: str, report_date: str) -> Tuple[float, str]:
    """Return the outstanding LOC for a facility on a given date.

    Args:
        facility_name (str): Canonical name of the facility.
        report_date (str): ISO-formatted date (YYYY-MM-DD), e.g. "2007-12-31".

    Returns:
        Tuple[float, str]: ``(amount, currency)`` of the outstanding LOC.
    """
    return get_raw_outstanding_loc(facility_name, report_date)


@_make_tool
def get_fx_rate_tool(currency: str, fx_date: str) -> float:
    """Return the USD/FX rate for a currency on a specific date.

    Args:
        currency (str): ISO currency code, e.g. "EUR".
        fx_date (str): ISO date (YYYY-MM-DD) for which the rate is required.

    Returns:
        float: USD price of one unit of *currency* on *fx_date*.
    """
    return get_fx_rate(currency, fx_date)


@_make_tool
def convert_to_usd_tool(amount: float, currency: str, fx_date: str) -> float:
    """Convert an amount from its native currency into USD.

    Args:
        amount (float): Monetary amount denominated in *currency*.
        currency (str): ISO currency code of ``amount``.
        fx_date (str): ISO date (YYYY-MM-DD) that decides the FX rate.

    Returns:
        float: The USD equivalent of ``amount`` using the FX rate for *fx_date*.
    """
    return convert_to_usd(amount, currency, fx_date)


@_make_tool
def calculate_percentage_available_tool(limit_usd: float, outstanding_usd: float) -> float:
    """Calculate what percentage of an LOC limit is still available.

    Args:
        limit_usd (float): Total LOC limit expressed in USD.
        outstanding_usd (float): Portion already utilised, also in USD.

    Returns:
        float: Percentage (0–100) of LOC capacity that remains unused.
    """
    return calculate_percentage_available(limit_usd, outstanding_usd)


# ---------------------------------------------------------------------------
# Helper to assemble the agent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to the wrapped tools.

    Args:
        model_name (str): Name of the chat model (OpenAI compatible).
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Custom base URL (optional).

    Returns:
        ToolCallingAgent: Configured agent instance ready for execution.
    """

    tools = [
        list_facilities_with_loc_limit_tool,
        get_raw_loc_limit_tool,
        get_raw_outstanding_loc_tool,
        get_fx_rate_tool,
        convert_to_usd_tool,
        calculate_percentage_available_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,          # safety cap
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative mood preferred by argparse
    """Run the LLM-powered agent and persist both the short and verbose output."""

    parser = argparse.ArgumentParser(description="Run the finance-QA agent (LOC availability question)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full agent run")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI-compatible)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip())

    verbose_payload = {
        "answer": run_result.output.strip(),
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()