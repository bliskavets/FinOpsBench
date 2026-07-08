import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – evaluation environment supplies it
    raise ImportError(
        "This script requires the `smolagents` package. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions coming from our *augmented* tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_buckets,
    get_buckets_longer_than,
    list_commitment_categories,
    get_amount_for_category_and_bucket,
    get_total_amount_for_category,
    calculate_percentage,
    format_percentage,
    # Distractors – deliberately irrelevant for the optimal plan
    get_operating_leases_total,
    get_purchase_obligations_long_dated,
)

# ---------------------------------------------------------------------------
# Wrap each python function with smolagents' `@tool` decorator
# ---------------------------------------------------------------------------


@_make_tool
def list_available_buckets_tool() -> List[str]:
    """Return every time-bucket label appearing in the commitments disclosure.

    Returns:
        A list of bucket names (e.g. ["2015", "2016", "after_2019"]).
    """
    return list_available_buckets()


@_make_tool
def get_buckets_longer_than_tool(years: int) -> List[str]:
    """Return bucket names whose contractual horizon is strictly **greater** than *years*.

    Args:
        years: Threshold expressed in number of years (e.g. 5).

    Returns:
        A list of bucket names that represent maturities beyond the threshold.
    """
    return get_buckets_longer_than(years)


@_make_tool
def list_commitment_categories_tool() -> List[str]:
    """Return all commitment-category labels found in the disclosure table.

    Returns:
        A list of commitment categories (e.g. ["credit facilities", ...]).
    """
    return list_commitment_categories()


@_make_tool
def get_amount_for_category_and_bucket_tool(category: str, bucket: str) -> float:
    """Return the numeric amount (in millions of USD) for a given table cell.

    Args:
        category: The commitment category (row label).
        bucket:   The time bucket (column label).

    Returns:
        Amount in millions of dollars for the specified cell. If the cell is
        blank in the original disclosure it returns 0.0.
    """
    return get_amount_for_category_and_bucket(category, bucket)


@_make_tool
def get_total_amount_for_category_tool(category: str) -> float:
    """Return the *total* amount (across all buckets) for a commitment category.

    Args:
        category: Commitment category whose grand total is requested.

    Returns:
        Total amount in millions of dollars.
    """
    return get_total_amount_for_category(category)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute a percentage and round it.

    Args:
        part:     Numerator of the fraction.
        whole:    Denominator of the fraction.
        decimals: Number of decimal places to round to (default 1).

    Returns:
        The percentage value ``part / whole * 100`` rounded to *decimals* places.
    """
    return calculate_percentage(part, whole, decimals)


@_make_tool
def format_percentage_tool(pct: float) -> str:
    """Format a numeric percentage following disclosure conventions.

    Args:
        pct: Percentage value (e.g. 0.6, 12.3).

    Returns:
        A string such as ".6%" or "12.3%".
    """
    return format_percentage(pct)


# ---- Distractor wrappers --------------------------------------------------


@_make_tool
def get_operating_leases_total_tool() -> float:
    """Return total operating-lease commitments (irrelevant to the main task)."""
    return get_operating_leases_total()


@_make_tool
def get_purchase_obligations_long_dated_tool() -> float:
    """Return purchase obligations that mature after five years (decoy)."""
    return get_purchase_obligations_long_dated()


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Assemble and return a ``ToolCallingAgent`` wired with our tools."""

    all_tools = [
        list_available_buckets_tool,
        get_buckets_longer_than_tool,
        list_commitment_categories_tool,
        get_amount_for_category_and_bucket_tool,
        get_total_amount_for_category_tool,
        calculate_percentage_tool,
        format_percentage_tool,
        # distractors (noise)
        get_operating_leases_total_tool,
        get_purchase_obligations_long_dated_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=all_tools,
        model=llm,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # smolagents currently returns a dict with keys: output, messages
    if isinstance(result, dict):
        final_answer = str(result.get("output", "")).strip()
        messages = result.get("messages", [])
    else:  # fallback – treat as plain string
        final_answer = str(result).strip()
        messages = []

    # 3️⃣  Persist outputs so the evaluation harness can grade & debug
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
