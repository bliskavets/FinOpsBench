import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation environment supplies it
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with `pip install smolagents`.") from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_acquisition_id,
    get_total_purchase_price,
    list_allocation_categories,
    get_allocation_amount,
    classify_category,
    sum_allocation_for_type,
    calculate_ratio,
    get_random_financial_tip,
)

###############################################################################
# Wrap every domain function with the @tool decorator so that the LLM can call
# them.  The smolagents library requires docstrings that document *all*
# arguments.  We follow Google-style docstrings which the library can parse.
###############################################################################

@_tool
def get_acquisition_id_tool(acquirer_name: str, target_name: str) -> int:
    """Return the unique acquisition identifier.

    Args:
        acquirer_name: Name of the acquiring company (e.g. "Synopsys").
        target_name:   Name of the company that was acquired (e.g. "Synplicity").

    Returns:
        The integer ``acquisition_id`` that uniquely represents the specified
        acquirer ➝ target deal in the database.
    """
    return get_acquisition_id(acquirer_name, target_name)


@_tool
def get_total_purchase_price_tool(acquisition_id: int) -> float:
    """Fetch the total purchase-price consideration (USD).

    Args:
        acquisition_id: The identifier obtained from ``get_acquisition_id_tool``.

    Returns:
        Total purchase-price consideration *in U.S. dollars* for the deal.
    """
    return get_total_purchase_price(acquisition_id)


@_tool
def list_allocation_categories_tool(acquisition_id: int) -> List[str]:
    """List every purchase-price allocation *category* for a deal.

    Args:
        acquisition_id: Deal identifier previously obtained.

    Returns:
        A list of category names (strings) such as "Developed Technology",
        "Goodwill", "PP&E", etc.
    """
    return list_allocation_categories(acquisition_id)


@_tool
def get_allocation_amount_tool(acquisition_id: int, category: str) -> float:
    """Return the dollar amount assigned to a single allocation category.

    Args:
        acquisition_id: Deal identifier.
        category:       Exact category name whose amount you wish to query.

    Returns:
        Allocation amount in U.S. dollars assigned to *category* for the deal.
    """
    return get_allocation_amount(acquisition_id, category)


@_tool
def classify_category_tool(category: str) -> str:
    """Classify a category as intangible, tangible, or other.

    Args:
        category: Category label (e.g. "Trade Names").

    Returns:
        One of the strings ``"intangible"``, ``"tangible"``, or ``"other"``.
    """
    return classify_category(category)


@_tool
def sum_allocation_for_type_tool(acquisition_id: int, asset_type: str) -> float:
    """Aggregate amounts across *all* categories of a chosen asset type.

    Args:
        acquisition_id: Deal identifier.
        asset_type:     Asset class – must be ``"intangible"``, ``"tangible"`` or
                         ``"other"``.

    Returns:
        The summed allocation amount (USD) across every category that belongs
        to *asset_type*.
    """
    return sum_allocation_for_type(acquisition_id, asset_type)


@_tool
def calculate_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute *(numerator ÷ denominator) × 100*.

    Args:
        numerator:   The dividend.
        denominator: The divisor.  Must be non-zero.

    Returns:
        The resulting percentage value **without** rounding.
    """
    return calculate_ratio(numerator, denominator)


@_tool
def get_random_financial_tip_tool() -> str:
    """Return a random, generic financial tip (decorative only)."""
    return get_random_financial_tip()


# Collect the decorated Tool objects that will be passed to the agent
TOOLS: List[Tool] = [
    get_acquisition_id_tool,
    get_total_purchase_price_tool,
    list_allocation_categories_tool,
    get_allocation_amount_tool,
    classify_category_tool,
    sum_allocation_for_type_tool,
    calculate_ratio_tool,
    get_random_financial_tip_tool,
]

# ---------------------------------------------------------------------------
# Helper to build the agent object
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a ToolCallingAgent wired to our TOOL list."""
    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOLS,
        model=llm,
        max_steps=12,               # ample margin; optimal path needs ~4 calls
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script interface
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the M&A QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File path to write the agent's final answer.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's full reasoning trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed).")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the LLM API (optional).")
    args = parser.parse_args()

    # 1️⃣  Load system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Convert agent messages to serialisable form for debugging
    messages_serialisable: List[Dict[str, Any]] = []
    for msg in run_result.messages:
        try:
            messages_serialisable.append(msg.to_dict())  # type: ignore[attr-defined]
        except Exception:
            messages_serialisable.append({"message": str(msg)})

    trace: Dict[str, Any] = {
        "output": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(trace, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
