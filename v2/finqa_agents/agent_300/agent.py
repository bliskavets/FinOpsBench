import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific functions (they talk to the SQLite DB)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_maturity_buckets,
    get_obligation_types_for_bucket,
    get_obligation_amount,
    get_summary_total,
    get_interest_rate,
    list_subsidiary_buckets,
)

# ---------------------------------------------------------------------------
# Wrap each low-level function with a smolagents "Tool" that has a
# fully-specified docstring (required for automatic JSON-schema generation).
# ---------------------------------------------------------------------------

@_make_tool
def list_maturity_buckets_tool() -> List[str]:
    """Return every maturity-bucket label contained in the company’s schedule.

    Args:
        None

    Returns:
        List[str]: A list such as ["2011", "2012", "2013", "2014", "2015", "thereafter"].
    """
    return list_maturity_buckets()


@_make_tool
def get_obligation_types_for_bucket_tool(bucket_label: str) -> List[str]:
    """List the obligation types recorded for a specific maturity bucket.

    Args:
        bucket_label (str): The textual bucket label (e.g. ``"2014"`` or ``"thereafter"``).

    Returns:
        List[str]: Obligation types present in that bucket (e.g. ["principal", "interest" , "fees"]).
    """
    return get_obligation_types_for_bucket(bucket_label)


@_make_tool
def get_obligation_amount_tool(bucket_label: str, obligation_type: str) -> Optional[int]:
    """Return the cash amount (in *thousands* of USD) for a given bucket/type.

    Args:
        bucket_label (str): The maturity bucket label (e.g. ``"2011"``).
        obligation_type (str): The obligation type (e.g. ``"principal"``).

    Returns:
        Optional[int]: The amount expressed in thousands of USD, or ``None`` if the
        combination does not exist.
    """
    return get_obligation_amount(bucket_label, obligation_type)


@_make_tool
def get_summary_total_tool(obligation_type: str) -> Optional[int]:
    """Return the company-wide total for the specified obligation type.

    Args:
        obligation_type (str): The obligation type to total (usually ``"principal"``).

    Returns:
        Optional[int]: Total amount in thousands of USD, or ``None`` if absent.
    """
    return get_summary_total(obligation_type)


# ---- Distraction tools ----------------------------------------------------

@_make_tool
def get_interest_rate_tool(year: int) -> Optional[float]:
    """Return the stored (irrelevant) interest rate for a given year.

    Args:
        year (int): Calendar year (e.g. 2012).

    Returns:
        Optional[float]: The interest rate in percent, or ``None`` if not found.
    """
    return get_interest_rate(year)


@_make_tool
def list_subsidiary_buckets_tool() -> List[str]:
    """List maturity-bucket labels that belong to an unrelated subsidiary schedule.

    Args:
        None

    Returns:
        List[str]: Bucket labels from the subsidiary dataset.
    """
    return list_subsidiary_buckets()


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our wrapped tools."""

    tool_objects = [
        list_maturity_buckets_tool,
        get_obligation_types_for_bucket_tool,
        get_obligation_amount_tool,
        get_summary_total_tool,
        get_interest_rate_tool,          # distraction
        list_subsidiary_buckets_tool,    # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # enough to solve but limits wandering
        verbosity_level=20,    # include tool-call trace in return value
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning & tool history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / compatible chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (or compatible)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL for Azure / local etc.")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    # Convert messages to a JSON-serialisable structure
    verbose_payload: Any = {
        "answer": final_answer,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
