import argparse
import json
from pathlib import Path
from typing import Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency:  smolagents ------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – installed in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with  pip install smolagents ."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific *implementation* functions (actual logic lives elsewhere) --
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_id,
    get_segment_id,
    get_sales_millions,
    get_usd_rate,
    convert_to_usd,
    calculate_percentage,
)

###############################################################################
# Wrapper functions exposed to the language-model agent via smolagents        #
###############################################################################

@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:  # noqa: D401
    """Return the database identifier for a fiscal year.

    Args:
        year: Four-digit fiscal year (e.g., ``2006``).

    Returns:
        The internal integer primary-key used in the database for *year*.
    """

    return get_fiscal_year_id(year)


@_make_tool
def get_segment_id_tool(segment_name: str) -> int:  # noqa: D401
    """Return the database identifier for a reporting segment.

    Args:
        segment_name: Name of the reporting segment (case-insensitive),
            e.g., ``"food and ingredients"``.

    Returns:
        Integer primary-key ID for the given segment.
    """

    return get_segment_id(segment_name)


@_make_tool
def get_sales_millions_tool(fiscal_year_id: int, segment_id: int) -> Dict[str, Any]:  # noqa: D401
    """Return the sales amount and currency for a (year, segment) pair.

    Args:
        fiscal_year_id: Internal ID for the fiscal year (see
            :pyfunc:`get_fiscal_year_id_tool`).
        segment_id: Internal ID for the segment (see
            :pyfunc:`get_segment_id_tool`).

    Returns:
        A dictionary ``{"amount_millions": float, "currency_code": str}`` where
        *amount_millions* is the net-sales figure expressed in the stored
        currency, and *currency_code* denotes that currency (e.g., ``"USD"``).
    """

    amt, ccy = get_sales_millions(fiscal_year_id, segment_id)
    return {"amount_millions": amt, "currency_code": ccy}


@_make_tool
def get_usd_rate_tool(currency_code: str) -> float:  # noqa: D401
    """Return the FX rate that converts *currency_code* into USD.

    Args:
        currency_code: ISO currency code, e.g., ``"EUR"``.

    Returns:
        The multiplier which, when applied to an amount in the given currency,
        yields the USD equivalent.
    """

    return get_usd_rate(currency_code)


@_make_tool
def convert_to_usd_tool(amount_millions: float, currency_code: str) -> float:  # noqa: D401
    """Convert a sales amount from the given currency into USD-millions.

    Args:
        amount_millions: Sales amount in millions expressed in *currency_code*.
        currency_code: ISO currency code matching the amount.

    Returns:
        The sales amount re-expressed in millions of U.S. dollars.
    """

    return convert_to_usd(amount_millions, currency_code)


@_make_tool
def calculate_percentage_tool(part: float, whole: float) -> str:  # noqa: D401
    """Calculate ``part`` as a percentage of ``whole``.

    Args:
        part: Numerator value.
        whole: Denominator value.

    Returns:
        String percentage rounded to the nearest whole number, e.g., ``"28%"``.
    """

    return calculate_percentage(part, whole)


###############################################################################
# Agent construction helper                                                   #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a ToolCallingAgent wired to the six wrappers above.

    Args:
        model_name: Chat-model name to pass to the provider (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: Provider API key (may be ``None`` if environment variable already set).
        api_base: Override base URL for API requests (optional).

    Returns:
        Configured :class:`smolagents.ToolCallingAgent` instance.
    """

    tool_objects = [
        get_fiscal_year_id_tool,
        get_segment_id_tool,
        get_sales_millions_tool,
        get_usd_rate_tool,
        convert_to_usd_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,        # generous but finite
        verbosity_level=0,   # set to >0 for local debugging
        return_full_result=True,
    )


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and store its answer."""

    parser = argparse.ArgumentParser(description="Financial-QA tool-calling agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent ------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
