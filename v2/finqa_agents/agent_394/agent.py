import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (assumed to be installed in evaluation env)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_espp_offering_ids_for_year,
    get_shares_purchased_in_offering,
    get_weighted_average_share_price_for_year,
    add_numbers,
    multiply_numbers,
    convert_dollars_to_millions,
    get_total_dividends_paid_in_year,
)

# ---------------------------------------------------------------------------
# Tool wrappers – **each** must have a complete Google-style docstring so that
#                smolagents can auto-derive the JSON schema.
# ---------------------------------------------------------------------------


@_tool
def list_espp_offering_ids_for_year_tool(year: int) -> List[int]:
    """Return all ESPP offering identifiers for a calendar year.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        List[int]: A list containing one integer ID for each six-month ESPP
        offering that began in *year*.
    """
    return list_espp_offering_ids_for_year(year)


@_tool
def get_shares_purchased_in_offering_tool(offering_id: int) -> int:
    """Number of shares employees purchased in a specific ESPP offering.

    Args:
        offering_id: Unique identifier that represents one ESPP offering
            period (roughly six months).

    Returns:
        int: The total number of shares employees actually bought in the
        specified offering period.
    """
    return get_shares_purchased_in_offering(offering_id)


@_tool
def get_weighted_average_share_price_for_year_tool(year: int) -> float:
    """Weighted-average price per share (USD) paid via ESPP during *year*.

    Args:
        year: Four-digit calendar year (e.g., ``2009``).

    Returns:
        float: The weighted-average purchase price per share in U.S. dollars
        for the specified year.
    """
    return get_weighted_average_share_price_for_year(year)


@_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Add two numbers and return the arithmetic sum.

    Args:
        a: The first numeric operand.
        b: The second numeric operand.

    Returns:
        float: The value ``a + b``.
    """
    return add_numbers(a, b)


@_tool
def multiply_numbers_tool(a: float, b: float) -> float:
    """Multiply two numbers and return the product.

    Args:
        a: The first numeric operand.
        b: The second numeric operand.

    Returns:
        float: The value ``a * b``.
    """
    return multiply_numbers(a, b)


@_tool
def convert_dollars_to_millions_tool(amount_usd: float) -> float:
    """Convert a dollar amount to millions of dollars.

    Args:
        amount_usd: Monetary amount expressed in plain U.S. dollars.

    Returns:
        float: The same value expressed in *millions* of dollars (i.e.,
        ``amount_usd / 1_000_000``).
    """
    return convert_dollars_to_millions(amount_usd)


@_tool
def get_total_dividends_paid_in_year_tool(year: int) -> float:
    """Total cash dividends (millions USD) distributed in *year*.

    This is a *distractor* tool – not required for answering the ESPP cash
    question, but exposed to expand the search space.

    Args:
        year: Four-digit calendar year.

    Returns:
        float: Total dividends paid during the year, expressed in millions of
        U.S. dollars.
    """
    return get_total_dividends_paid_in_year(year)


# ---------------------------------------------------------------------------
# Helper to instantiate the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a *ToolCallingAgent* wired to our finance tools.

    Args:
        model_name: The chat-model identifier understood by *smolagents* (e.g.,
            ``"gpt-3.5-turbo-0613"``).
        api_key:  OpenAI API key (or compatible) – may be ``None`` if the
            evaluation runtime injects the key via environment variables.
        api_base: Optional non-default API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_registry = [
        list_espp_offering_ids_for_year_tool,
        get_shares_purchased_in_offering_tool,
        get_weighted_average_share_price_for_year_tool,
        add_numbers_tool,
        multiply_numbers_tool,
        convert_dollars_to_millions_tool,
        get_total_dividends_paid_in_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=0,  # keep log noise low; evaluation harness captures messages
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the ESPP cash-received QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI API base URL")
    parser.add_argument("--output", required=True, help="Path to the file for the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with the full agent trace")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Save outputs
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "output": result.output,
        "messages": [str(msg) for msg in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()