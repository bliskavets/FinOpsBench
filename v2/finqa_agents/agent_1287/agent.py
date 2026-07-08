import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package is required to run this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_segments,
    get_segments_by_region,
    get_net_sales_local,
    fx_rate_to_usd,
    convert_to_usd,
    compute_sales_change_usd,
    absolute_value,
    subtract_numbers,
    round_to_one_decimal,
)

# ---------------------------------------------------------------------------
# Wrap helpers with smolagents' @tool decorator.
# IMPORTANT: every function MUST have a return-type annotation so that
#            smolagents can auto-generate a JSON schema.
# ---------------------------------------------------------------------------


@_tool
def list_all_segments_tool() -> List[str]:
    """Return the names of every business segment stored in the database.

    Args:
        None
    Returns:
        A list of full segment names (strings) sorted alphabetically.
    """
    return list_all_segments()


@_tool
def get_segments_by_region_tool(region_keyword: str) -> List[str]:
    """Return segment names whose *region* equals *region_keyword* (case-insensitive).

    Args:
        region_keyword: Region filter such as "Europe" or "Americas".
    Returns:
        A list of segment names whose region matches the supplied keyword.
    """
    return get_segments_by_region(region_keyword)


@_tool
def get_net_sales_local_tool(segment_name: str, year: int) -> Tuple[float, str]:
    """Fetch a segment's net-sales figure and currency for a given fiscal year.

    Args:
        segment_name: Exact segment name (e.g., "Metal Beverage Packaging, Europe").
        year: Fiscal year (e.g., 2010).
    Returns:
        A tuple **(net_sales, currency)** where:
            net_sales – numeric value expressed in the segment's local currency.
            currency  – ISO currency code (e.g., "USD", "EUR").
    """
    return get_net_sales_local(segment_name, year)


@_tool
def fx_rate_to_usd_tool(currency: str, year: int) -> float:
    """Return the historical FX rate (local-units per 1 USD) for *currency* in *year*.

    Args:
        currency: ISO currency code (e.g., "EUR").
        year: Fiscal year (e.g., 2009).
    Returns:
        Number of *currency* units equivalent to one US dollar for that year.
    """
    return fx_rate_to_usd(currency, year)


@_tool
def convert_to_usd_tool(amount: float, currency: str, year: int) -> float:
    """Convert *amount* from *currency* into USD using the historical rate.

    Args:
        amount: Monetary amount expressed in *currency*.
        currency: ISO currency code for *amount*.
        year: Fiscal year whose FX rate should be applied.
    Returns:
        Equivalent amount in US dollars.
    """
    return convert_to_usd(amount, currency, year)


@_tool
def compute_sales_change_usd_tool(segment_name: str, start_year: int, end_year: int) -> float:
    """Compute change in net sales (USD) from *start_year* → *end_year*.

    Args:
        segment_name: Full business-segment name.
        start_year: Earlier fiscal year.
        end_year:   Later fiscal year.
    Returns:
        Positive value if sales increased; negative if they decreased.
    """
    return compute_sales_change_usd(segment_name, start_year, end_year)


@_tool
def absolute_value_tool(number: float) -> float:
    """Return the absolute (non-negative) value of *number*.

    Args:
        number: Any real number.
    Returns:
        |number| – its absolute value.
    """
    return absolute_value(number)


@_tool
def subtract_numbers_tool(minuend: float, subtrahend: float) -> float:
    """Return *minuend − subtrahend*.

    Args:
        minuend: The number to subtract *from*.
        subtrahend: The number to subtract.
    Returns:
        The difference (could be negative).
    """
    return subtract_numbers(minuend, subtrahend)


@_tool
def round_to_one_decimal_tool(number: float) -> float:
    """Round *number* to a single decimal place (0.1 precision).

    Args:
        number: Value to be rounded.
    Returns:
        Number rounded to one decimal place.
    """
    return round_to_one_decimal(number)


# ---------------------------------------------------------------------------
# Build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a smolagents ToolCallingAgent wired to our tools."""

    tool_objs = [
        list_all_segments_tool,
        get_segments_by_region_tool,
        get_net_sales_local_tool,
        fx_rate_to_usd_tool,
        convert_to_usd_tool,
        compute_sales_change_usd_tool,
        absolute_value_tool,
        subtract_numbers_tool,
        round_to_one_decimal_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tool_objs,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning/tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if env var set)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialize messages as strings to avoid non-serializable objects
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
