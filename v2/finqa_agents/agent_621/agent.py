import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# External dependency – the smolagents lightweight framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval runner is expected to have it
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_lease_types,
    list_year_buckets_for_lease_type,
    get_lease_payment,
    get_asset_allocation_percentage,
    get_total_lease_payments,
    summarise_lease_payments,          # convenience helper (noise)
    convert_millions_to_dollars,       # distraction utilities
    list_supported_currencies,
    convert_usd_to_currency,
)

# ---------------------------------------------------------------------------
# We expose each callable to the LLM via @_make_tool wrappers so *smolagents*
# can embed the signature & docstring in the OpenAI function-calling schema.
# IMPORTANT: every parameter **must** be documented in a Google-style "Args:" 
# section, otherwise smolagents raises a DocstringParsingException.
# ---------------------------------------------------------------------------

@_make_tool
def list_lease_types_tool() -> list:
    """Return a list of distinct lease types recorded in the database."""
    return list_lease_types()


@_make_tool
def list_year_buckets_for_lease_type_tool(lease_type: str) -> list:
    """Return the year buckets that have payment data for the given lease type.

    Args:
        lease_type: Lease type string, e.g. "capital" or "operating".

    Returns:
        A list of year-bucket strings (e.g. ["2014", "later_years"]).
    """
    return list_year_buckets_for_lease_type(lease_type)


@_make_tool
def get_lease_payment_tool(lease_type: str, year_bucket: str) -> float:
    """Return the future minimum lease payment (in millions) for the tuple.

    Args:
        lease_type: Lease type such as "capital" or "operating".
        year_bucket: Year bucket string such as "2014" or "later_years".

    Returns:
        Amount in millions of USD.
    """
    return get_lease_payment(lease_type, year_bucket)


@_make_tool
def get_asset_allocation_percentage_tool(lease_type: str, asset_category: str) -> float:
    """Return what percentage of *lease_type* payments relate to *asset_category*.

    Args:
        lease_type: Lease type string, e.g. "capital".
        asset_category: Asset category, e.g. "locomotives".

    Returns:
        Percentage value expressed as a float (e.g. 94.0 for 94%).
    """
    return get_asset_allocation_percentage(lease_type, asset_category)


@_make_tool
def get_total_lease_payments_tool(lease_type: str) -> float:
    """Return total future minimum payments (in millions) for the lease type.

    Args:
        lease_type: Lease type string whose total you wish to retrieve, e.g. "capital".

    Returns:
        Total amount (millions of USD) aggregated across all year buckets.
    """
    return get_total_lease_payments(lease_type)

###############################################################################
#  Distraction / nice-to-have wrappers – increase search space for the agent
###############################################################################

@_make_tool
def summarise_lease_payments_tool() -> dict:
    """Return a dict mapping (lease_type, year_bucket) to amounts (millions)."""
    return summarise_lease_payments()


@_make_tool
def convert_millions_to_dollars_tool(amount_millions: float) -> float:
    """Convert a figure in millions of USD to an absolute dollar value.

    Args:
        amount_millions: Value expressed in millions of USD.

    Returns:
        Absolute value in USD.
    """
    return convert_millions_to_dollars(amount_millions)


@_make_tool
def list_supported_currencies_tool() -> list:
    """Return the currency codes available in the toy FX table (irrelevant to leases)."""
    return list_supported_currencies()


@_make_tool
def convert_usd_to_currency_tool(amount_usd: float, target_currency: str) -> float:
    """Convert USD to another currency using a simple spot FX rate.

    Args:
        amount_usd: Amount expressed in USD.
        target_currency: ISO currency code to convert into, e.g. "EUR".

    Returns:
        Equivalent amount in the target currency.
    """
    return convert_usd_to_currency(amount_usd, target_currency)


# ---------------------------------------------------------------------------
# Helper to build the agent instance wired to every tool declared above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* equipped with the full toolset declared here."""

    tools = [
        list_lease_types_tool,
        list_year_buckets_for_lease_type_tool,
        get_lease_payment_tool,
        get_asset_allocation_percentage_tool,
        get_total_lease_payments_tool,
        summarise_lease_payments_tool,
        convert_millions_to_dollars_tool,
        list_supported_currencies_tool,
        convert_usd_to_currency_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # more than enough for this simple task
        verbosity_level=20,    # include reasoning chain in verbose output
        return_full_result=True,
    )

    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – mirrors the specification in the task description
# ---------------------------------------------------------------------------


def main() -> None:  # noqa: D401
    """Run the LLM agent given a system prompt and persist its output."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent (lease task)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAIModel")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var fallback in smolagents)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL, if any")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the full reasoning & tool-call transcript will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs – the evaluation harness expects ONLY the plain answer
    Path(args.output).write_text(result.output.strip())

    # Store verbose transcript for debugging purposes
    Path(args.output_verbose).write_text(json.dumps(result, default=str, indent=2))


if __name__ == "__main__":
    main()