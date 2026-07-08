import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – present in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_trade_type_codes,
    get_trade_type_code,
    list_trade_amounts,
    sum_amounts,
    # optional / distraction tools
    get_preferred_authorised_shares,
    get_daily_close_price,
)

# ---------------------------------------------------------------------------
# smolagents ‑ compatible tool wrappers
# ---------------------------------------------------------------------------


@make_tool
def list_trade_type_codes_tool() -> List[dict]:
    """Return all trade-type codes with their description.

    Returns:
        List[dict]: Each dict has keys ``type_code`` and ``description``.
    """
    return list_trade_type_codes()


@make_tool
def get_trade_type_code_tool(search_term: str) -> str:
    """Find the trade-type code whose description contains *search_term*.

    Args:
        search_term (str): Keyword or phrase to search for (case-insensitive).

    Returns:
        str: Matching ``type_code`` (e.g. "PUR", "REI").
    """
    return get_trade_type_code(search_term)


@make_tool
def list_trade_amounts_tool(year: int, type_code: str) -> List[float]:
    """Return all trade amounts that match *year* and *type_code*.

    Args:
        year (int): Fiscal year of interest (e.g. 2018).
        type_code (str): Internal trade-type code (e.g. "PUR").

    Returns:
        List[float]: Amounts in millions for the matching transactions.
    """
    return list_trade_amounts(year, type_code)


@make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the sum of a list of numeric amounts.

    Args:
        amounts (List[float]): Collection of numeric values.

    Returns:
        float: Sum of the supplied *amounts*.
    """
    return sum_amounts(amounts)


###############################################################################
#        Optional / distraction tools – included to enlarge search space      #
###############################################################################


@make_tool
def get_preferred_authorised_shares_tool(year: int) -> float:
    """Return the authorised preferred shares for *year* (irrelevant).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Authorised preferred shares (millions).
    """
    return get_preferred_authorised_shares(year)


@make_tool
def get_daily_close_price_tool(price_date: str) -> float:
    """Return the closing share price on *price_date* (ISO format).

    Args:
        price_date (str): Date in YYYY-MM-DD format.

    Returns:
        float: Closing price for the date.
    """
    return get_daily_close_price(price_date)


# ---------------------------------------------------------------------------
# Helper to assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to our tool wrappers.

    Args:
        model_name (str): Chat model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): Provider API key.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """
    tool_objects = [
        list_trade_type_codes_tool,
        get_trade_type_code_tool,
        list_trade_amounts_tool,
        sum_amounts_tool,
        # noise tools
        get_preferred_authorised_shares_tool,
        get_daily_close_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # keep reasoning trace for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():  # noqa: D401 – simple script entry-point
    """Run the LLM agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (trade-events).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store the agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # Write verbose trace for debugging
    verbose_payload = {
        "answer": result.output,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
