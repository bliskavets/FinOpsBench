import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but is not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific raw tool functions coming from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_commitment_types,
    get_commitment_amount,
    get_fx_rate_for_year,
    convert_to_usd,
    get_commitment_amount_usd,
    get_average_fx_rate,
    get_commitments_by_currency,
)

###############################################################################
#                   Wrap raw functions with explicit type hints               #
###############################################################################
# NOTE: smolagents inspects the signature *and* the return-type annotation to
# auto-generate the JSON schema for tool calling.  Lack of a return-type hint
# raises the TypeHintParsingException we saw in the traceback.  Every wrapper
# therefore includes an explicit "-> ..." annotation.


@_make_tool
def list_commitment_types_tool(year: int) -> List[str]:
    """Return every commitment category recorded for a fiscal year.

    Args:
        year: Fiscal year of interest (e.g., 2015).

    Returns:
        A list of commitment-type strings available for that year.
    """
    return list_commitment_types(year)


@_make_tool
def get_commitment_amount_tool(year: int, commitment_type: str) -> Tuple[float, str]:
    """Return the nominal amount and currency for a commitment line-item.

    Args:
        year: Fiscal year (e.g., 2015).
        commitment_type: Commitment category (e.g., "operating leases").

    Returns:
        A two-item tuple ``(amount, currency)`` where ``amount`` is a float and
        ``currency`` is the ISO-4217 code the amount is denominated in.
    """
    return get_commitment_amount(year, commitment_type)


@_make_tool
def get_fx_rate_for_year_tool(year: int, currency: str) -> float:
    """Fetch the FX rate converting *currency* into USD for the fiscal year.

    The rate corresponds to the year-end reporting date (31-May of *year*).

    Args:
        year: Fiscal year (e.g., 2015).
        currency: ISO currency code (e.g., "EUR").

    Returns:
        USD value of 1 unit of the provided currency as a float.
    """
    return get_fx_rate_for_year(year, currency)


@_make_tool
def convert_to_usd_tool(amount: float, currency: str, year: int) -> float:
    """Convert an amount in a foreign currency into USD using year-end FX.

    Args:
        amount: Nominal amount expressed in *currency*.
        currency: ISO currency code (e.g., "EUR").
        year: Fiscal year whose FX rate should be applied.

    Returns:
        Equivalent amount in USD as a float.
    """
    return convert_to_usd(amount, currency, year)


@_make_tool
def get_commitment_amount_usd_tool(year: int, commitment_type: str) -> float:
    """Return the USD-converted amount for a commitment line-item.

    Args:
        year: Fiscal year (e.g., 2015).
        commitment_type: Commitment category (e.g., "operating leases").

    Returns:
        Amount in USD (float) after conversion from its native currency.
    """
    return get_commitment_amount_usd(year, commitment_type)

###############################################################################
#          Additional (distractor) wrappers – still exposed to the agent      #
###############################################################################


@_make_tool
def get_average_fx_rate_tool(year: int, currency: str) -> float:
    """Return the same FX rate as *get_fx_rate_for_year* (noise helper).

    Args:
        year: Fiscal year (e.g., 2015).
        currency: ISO currency code.

    Returns:
        Average FX rate (float) for the specified currency and year.
    """
    return get_average_fx_rate(year, currency)


@_make_tool
def get_commitments_by_currency_tool(year: int, currency: str) -> Dict[str, float]:
    """Retrieve a mapping of commitment amounts booked in a given currency.

    Args:
        year: Fiscal year (e.g., 2015).
        currency: ISO currency code (e.g., "GBP").

    Returns:
        A dictionary mapping commitment_type → nominal amount (float).
    """
    return get_commitments_by_currency(year, currency)

###############################################################################
#                 Build the ToolCallingAgent with all wrappers               #
###############################################################################

ALL_TOOLS: List[Any] = [
    list_commitment_types_tool,
    get_commitment_amount_tool,
    get_fx_rate_for_year_tool,
    convert_to_usd_tool,
    get_commitment_amount_usd_tool,
    get_average_fx_rate_tool,
    get_commitments_by_currency_tool,
]


def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a smolagents.ToolCallingAgent wired to our financial tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent

###############################################################################
#                               CLI interface                                #
###############################################################################

def main() -> None:  # noqa: D401 – simple entry point
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file with full agent result")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (OpenAI style)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": result.output,
        "messages": [msg.model_dump() if hasattr(msg, "model_dump") else str(msg) for msg in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
