import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific tool functions – imported from our augmented DB toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_acquisition_targets,
    list_monetary_components,
    get_component_amount,
    is_component_included_in_purchase_price,
    compute_total_purchase_price,
    get_reporting_segment,
    get_acquisition_date,
    list_targets_by_segment,
)

###############################################################################
# smolagents requires every argument of a wrapped function to be documented in
# the docstring (Google-style ``Args:`` section).  Otherwise JSON-schema
# generation fails.  The previous version used NumPy-style docstrings for some
# tools, which caused a runtime error.  We fix that here.
###############################################################################

@_make_tool
def list_acquisition_targets_tool() -> List[str]:
    """Return all acquisition target names stored in the database.

    Returns:
        List[str]: Alphabetically-sorted list containing every acquisition
            target present in the data set.
    """
    return list_acquisition_targets()


@_make_tool
def list_monetary_components_tool(target: str) -> List[str]:
    """List the component labels that make up *target*'s purchase-price breakdown.

    Args:
        target (str): The name of the acquisition target whose components you
            wish to inspect (e.g., "Sentinelle Medical").

    Returns:
        List[str]: Component names such as "Cash Payment", "Contingent
            Consideration", etc.
    """
    return list_monetary_components(target)


@_make_tool
def get_component_amount_tool(target: str, component_name: str) -> float:
    """Return the monetary amount for a *component* of an acquisition *target*.

    Args:
        target (str): Acquisition target name.
        component_name (str): Exact label of the component whose amount you
            need (case-insensitive).

    Returns:
        float: Amount expressed in **thousands of U.S. dollars**.
    """
    return get_component_amount(target, component_name)


@_make_tool
def is_component_included_in_purchase_price_tool(component_name: str) -> bool:
    """Indicate whether *component_name* counts toward the purchase price.

    Args:
        component_name (str): Component label to evaluate.

    Returns:
        bool: ``True`` if the component is treated as part of the total
            purchase price, otherwise ``False``.
    """
    return is_component_included_in_purchase_price(component_name)


@_make_tool
def compute_total_purchase_price_tool(target: str) -> float:
    """Compute the total purchase price for an acquisition *target*.

    Args:
        target (str): Acquisition target name.

    Returns:
        float: Total purchase price in **thousands of U.S. dollars** obtained
            by summing every component that qualifies as part of the price.
    """
    return compute_total_purchase_price(target)


# ───────────────────────── Supplementary / informational tools ──────────────

@_make_tool
def get_reporting_segment_tool(target: str) -> str:
    """Return the reporting segment associated with an acquisition *target*.

    Args:
        target (str): Acquisition target name.

    Returns:
        str: Segment name (e.g., "Breast Health").
    """
    return get_reporting_segment(target)


@_make_tool
def get_acquisition_date_tool(target: str) -> str:
    """Return the ISO-formatted closing date for *target*'s acquisition.

    Args:
        target (str): Acquisition target name.

    Returns:
        str: Closing date in ``YYYY-MM-DD`` format.
    """
    return get_acquisition_date(target)


@_make_tool
def list_targets_by_segment_tool(segment: str) -> List[str]:
    """List acquisition targets that belong to a reporting *segment*.

    Args:
        segment (str): Reporting segment name to filter by.

    Returns:
        List[str]: Alphabetically-sorted list of target names within the
            specified segment.
    """
    return list_targets_by_segment(segment)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent wired to all wrapped tools
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tool_registry = [
        list_acquisition_targets_tool,
        list_monetary_components_tool,
        get_component_amount_tool,
        is_component_included_in_purchase_price_tool,
        compute_total_purchase_price_tool,
        get_reporting_segment_tool,
        get_acquisition_date_tool,
        list_targets_by_segment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning / tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")
    verbose_payload = {
        "output": answer,
        "messages": result.messages,  # includes reasoning & tool calls
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str, ensure_ascii=False))


if __name__ == "__main__":
    main()
