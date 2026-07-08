import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – the *smolagents* package is expected to be available
# in the evaluation environment.  We surface a clear error should the import
# be missing so that the CI log is informative.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – informative fail
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers (defined in this repo – see tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_quarterly_share_based_compensation,
    list_quarters_with_sbc,
    get_annual_share_based_compensation,
    get_headcount,
    get_rnd_spend,
    get_stock_price,
)

###############################################################################
# Tool wrappers – each function is decorated so that *smolagents* can expose
# it to the language-model in a structured way.  **Every argument must be
# documented** or the JSON-schema generation will fail (the error observed in
# the previous run).
###############################################################################


@_make_tool
def get_quarterly_share_based_compensation_tool(
    year: int,
    quarter: int,
    tax_status: str = "net",
) -> float:
    """Return the share-based-compensation (SBC) expense for **one quarter**.

    Args:
        year: Four-digit fiscal year (e.g., 2012).
        quarter: Quarter number (1-4).
        tax_status: Either ``"net"`` (net-of-tax) or ``"pre"`` (pre-tax).

    Returns:
        The requested SBC amount, in **millions of US dollars** (float).
    """
    return get_quarterly_share_based_compensation(year, quarter, tax_status=tax_status)


@_make_tool
def list_quarters_with_sbc_tool(
    year: int,
    tax_status: str = "net",
) -> List[Tuple[int, float]]:
    """List each quarter's SBC amount for a given year.

    Args:
        year: Four-digit fiscal year (e.g., 2011).
        tax_status: Either ``"net"`` (net-of-tax) or ``"pre"`` (pre-tax).

    Returns:
        A list of tuples ``(quarter, amount)`` where *quarter* is an ``int``
        1-4 and *amount* is a ``float`` representing millions of USD.
    """
    return list_quarters_with_sbc(year, tax_status=tax_status)


@_make_tool
def get_annual_share_based_compensation_tool(
    year: int,
    tax_status: str = "net",
) -> float:
    """Return the *annual* SBC total for a year (already aggregated).

    Args:
        year: Four-digit fiscal year (e.g., 2012).
        tax_status: Either ``"net"`` or ``"pre"`` indicating which figure to
            retrieve.

    Returns:
        The annual SBC amount in millions of USD.
    """
    return get_annual_share_based_compensation(year, tax_status=tax_status)


# ---------------------------------------------------------------------------
# Decoy tools – exposed to increase environment complexity.  They are **not**
# necessary for the optimal solution path but must still meet the docstring
# requirements so that JSON-schema generation succeeds.
# ---------------------------------------------------------------------------


@_make_tool
def get_headcount_tool(year: int, function: str) -> int:
    """Employee headcount for a business function (decoy).

    Args:
        year: Four-digit fiscal year (e.g., 2012).
        function: Business function name (e.g., "R&D", "Sales").

    Returns:
        The number of employees in the specified function for the year.
    """
    return get_headcount(year, function)


@_make_tool
def get_rnd_spend_tool(year: int, quarter: int) -> float:
    """R&D spend for a quarter (decoy).

    Args:
        year: Four-digit fiscal year.
        quarter: Quarter number (1-4).

    Returns:
        The R&D spend in millions of USD for the given quarter.
    """
    return get_rnd_spend(year, quarter)


@_make_tool
def get_stock_price_tool(date_iso: str) -> Tuple[float, float]:
    """Opening and closing share price for a trading day (decoy).

    Args:
        date_iso: Trading date in ISO format ``YYYY-MM-DD``.

    Returns:
        A tuple ``(open_price, close_price)`` – each a ``float``.
    """
    return get_stock_price(date_iso)


###############################################################################
# Agent factory – wires the tools and the model together.
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent equipped with our finance tools.

    Args:
        model_name: Underlying chat-model name (defaults to OpenAI's GPT-3.5).
        api_key: API key for the model provider.
        api_base: Optional alternative base URL for the API.

    Returns:
        An instantiated ``ToolCallingAgent`` ready for use.
    """

    tools = [
        get_quarterly_share_based_compensation_tool,
        list_quarters_with_sbc_tool,
        get_annual_share_based_compensation_tool,
        get_headcount_tool,
        get_rnd_spend_tool,
        get_stock_price_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# CLI entry-point – reads the system prompt, invokes the agent, and stores both
# the final answer and a verbose trace for inspection.
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI wrapper
    """Run the LLM agent with tool-calling enabled."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent with tools.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (if any).")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text).")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Where to write the agent's full JSON result (reasoning, tool calls).",
    )

    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Construct the agent ---------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    # 3️⃣  Run the agent ---------------------------------------------------------
    result = agent.run(system_prompt)

    # 4️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # Store verbose reasoning / tool-call history for debugging purposes
    try:
        verbose_payload = result.model_dump()
    except AttributeError:
        # Fallback – serialize the attributes we know exist
        verbose_payload = {
            "output": result.output,
            "messages": str(getattr(result, "messages", "")),
        }

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
