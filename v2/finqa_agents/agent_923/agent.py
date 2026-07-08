import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency : ``smolagents``
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval runner is expected to have it
    raise ImportError(
        "The 'smolagents' package is required. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python functions imported from our *augmented* toolset.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_receivable_categories,
    list_vendors_for_category,
    get_vendor_receivable_amount,
    get_total_receivable_by_date_category,
    aggregate_amounts,
    calculate_difference,
    get_other_financial_metric,  # <- deliberately a distraction
)

###############################################################################
#  1️⃣  Wrap each callable from tools_augmented into a smol-agents Tool object  #
###############################################################################
# NOTE:  For smol-agents to build a JSON schema, every argument must be
#        documented in the docstring.  All wrappers below follow this rule.
###############################################################################

@_make_tool
def list_receivable_categories_tool() -> List[str]:
    """Return all receivable category names.

    Returns:
        A list of human-readable receivable category names (e.g. "ComponentSale").
    """
    return list_receivable_categories()


@_make_tool
def list_vendors_for_category_tool(category_name: str) -> List[str]:
    """List vendors that have entries in a given receivable category.

    Args:
        category_name: The receivable category of interest (exact name returned
            by ``list_receivable_categories_tool``).

    Returns:
        A list of vendor names that possess at least one receivable row in the
        chosen category.
    """
    return list_vendors_for_category(category_name)


@_make_tool
def get_vendor_receivable_amount_tool(
    vendor_name: str, category_name: str, report_date: str
) -> int:
    """Fetch the receivable amount (in millions) for a vendor / category / date.

    Args:
        vendor_name: Human-readable vendor name (e.g. "Pacific Assembly Ltd.").
        category_name: Receivable category (e.g. "ComponentSale").
        report_date: Report date in ISO format ``YYYY-MM-DD`` (e.g. "2005-09-24").

    Returns:
        The receivable amount expressed in **millions** of USD.
    """
    return get_vendor_receivable_amount(vendor_name, category_name, report_date)


@_make_tool
def get_total_receivable_by_date_category_tool(report_date: str, category_name: str) -> int:
    """Return the aggregate receivable across *all* vendors for a date/category.

    Args:
        report_date: Report date in ISO format ``YYYY-MM-DD``.
        category_name: Receivable category name.

    Returns:
        Aggregate receivable amount (millions of USD).
    """
    return get_total_receivable_by_date_category(report_date, category_name)


@_make_tool
def aggregate_amounts_tool(amounts: List[int]) -> int:
    """Sum a list of integer amounts.

    Args:
        amounts: A list of integers, each representing an amount in millions.

    Returns:
        The arithmetic sum of the supplied amounts (same units).
    """
    return aggregate_amounts(amounts)


@_make_tool
def calculate_difference_tool(newer_amount: int, older_amount: int) -> int:
    """Compute ``newer_amount − older_amount``.

    Args:
        newer_amount: The more recent amount (millions of USD).
        older_amount: The older amount (millions of USD).

    Returns:
        The difference expressed in the same units (millions of USD).
    """
    return calculate_difference(newer_amount, older_amount)


# A distraction tool – *not* needed for the optimal solution path.
@_make_tool
def get_other_financial_metric_tool(report_date: str, metric_name: str) -> float:
    """Retrieve a miscellaneous financial metric (noise).

    Args:
        report_date: Report date in ISO ``YYYY-MM-DD`` format.
        metric_name: Name of the metric (e.g. "QuickRatio").

    Returns:
        Metric value as a floating-point number.
    """
    return get_other_financial_metric(report_date, metric_name)


###############################################################################
#  2️⃣  Helper – Build the ToolCallingAgent                                   #
###############################################################################

def build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Construct a ``ToolCallingAgent`` wired to our wrapped tools."""

    tool_objects: List[Tool] = [
        list_receivable_categories_tool,
        list_vendors_for_category_tool,
        get_vendor_receivable_amount_tool,
        get_total_receivable_by_date_category_tool,
        aggregate_amounts_tool,
        calculate_difference_tool,
        get_other_financial_metric_tool,  # intentionally distracting
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # ensures rich trace for --output_verbose
        return_full_result=True,
    )


###############################################################################
#  3️⃣  CLI entry-point                                                      #
###############################################################################

def main() -> None:
    """Run the LLM-powered agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent with tool use.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the plain-text system prompt")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI Chat model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var alternative is fine)")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool calls",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1. Read system prompt
    # ---------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2. Build & invoke agent
    # ---------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # ---------------------------------------------------------------------
    # 3. Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    # ``agent_result.messages`` is already JSON-serialisable (list of dicts)
    verbose_payload = {
        "answer": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    main()
