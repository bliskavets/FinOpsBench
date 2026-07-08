import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

from smolagents.models import OpenAIModel
from smolagents import Tool, ToolCallingAgent
from smolagents.tools import tool as _tool

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_valuations_by_category,
    search_valuation_descriptions,
    get_valuation_amount_millions,
    list_equity_unit_snapshots,
    get_units_outstanding_by_registry,
    list_assets_by_segment,
    search_asset_descriptions,
    get_asset_book_value_millions,
    get_quarterly_kpi_value,  # deliberate decoy
)

###############################################################################
# 1️⃣  Wrap every helper with a smolagents-compatible @tool decorator         #
###############################################################################


@_tool
def list_valuations_by_category_tool(category: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Return valuation identifiers for a given asset *category*.

    Args:
        category: The asset category to filter on. Typical values are
            ``'equity'``, ``'debt'``, ``'intangible'`` and so on.

    Returns:
        A list of pairs ``(valuation_id, description)`` ordered by
        ``valuation_id``.
    """
    return list_valuations_by_category(category)


@_tool
def search_valuation_descriptions_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Perform a *case-insensitive* search over the ``valuations`` table.

    Args:
        keyword: Sub-string to look for inside the ``description`` column.

    Returns:
        A list of pairs ``(valuation_id, description)`` whose description
        contains the supplied keyword.
    """
    return search_valuation_descriptions(keyword)


@_tool
def get_valuation_amount_millions_tool(valuation_id: int) -> float:
    """Retrieve the monetary amount of a valuation record.

    Args:
        valuation_id: Primary-key value of the row in ``valuations``.

    Returns:
        The amount expressed *in millions of USD*, regardless of the original
        storage scale.
    """
    return get_valuation_amount_millions(valuation_id)


@_tool
def list_equity_unit_snapshots_tool(share_class: str, status: Optional[str] = None) -> List[Tuple[int, int, str]]:  # type: ignore[type-var]
    """List registry snapshots for a particular equity *share class*.

    Args:
        share_class: Equity class to query, e.g. ``'Common'``.
        status: Optional status filter such as ``'active'`` or ``'historical'``.
            If omitted, snapshots of any status are returned.

    Returns:
        A list of tuples ``(registry_id, units_outstanding, effective_date)``
        ordered by ``effective_date`` descending.
    """
    return list_equity_unit_snapshots(share_class, status)


@_tool
def get_units_outstanding_by_registry_tool(registry_id: int) -> int:
    """Return the unit count held in one registry snapshot.

    Args:
        registry_id: Primary-key value of the desired snapshot row.

    Returns:
        The integer number of units outstanding for that snapshot.
    """
    return get_units_outstanding_by_registry(registry_id)


@_tool
def list_assets_by_segment_tool(segment: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """List assets that belong to a business *segment*.

    Args:
        segment: Name of the business segment, e.g. ``'Refining'``.

    Returns:
        A list of tuples ``(asset_id, description)``.
    """
    return list_assets_by_segment(segment)


@_tool
def search_asset_descriptions_tool(keyword: str) -> List[Tuple[int, str]]:  # type: ignore[type-var]
    """Free-text search within ``assets_detail.description``.

    Args:
        keyword: Case-insensitive substring to search for.

    Returns:
        A list of tuples ``(asset_id, description)`` whose description contains
        *keyword*.
    """
    return search_asset_descriptions(keyword)


@_tool
def get_asset_book_value_millions_tool(asset_id: int) -> float:
    """Return the book value (in millions USD) of a fixed-asset record.

    Args:
        asset_id: Primary-key value of the desired asset.

    Returns:
        The ``book_value_mm`` figure (already in millions of USD).
    """
    return get_asset_book_value_millions(asset_id)


# ––– Decoy helper (adds noise) ––––––––––––––––––––––––––––––––––––––––––––
@_tool
def get_quarterly_kpi_value_tool(fiscal_quarter: str, kpi_name: str) -> float:
    """Return a quarterly KPI value.  This is *not required* for the task.

    Args:
        fiscal_quarter: Fiscal quarter in the form ``'YYYY-QX'``.
        kpi_name: Name of the KPI (e.g. ``'EBITDA'``).

    Returns:
        The numeric KPI value.
    """
    return get_quarterly_kpi_value(fiscal_quarter, kpi_name)


###############################################################################
# 2️⃣  Build the ToolCallingAgent                                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired to our tools.

    Args:
        model_name: OpenAI chat-model identifier.
        api_key:    OpenAI API key (if required by the runtime).
        api_base:   Optional custom API base URL.

    Returns:
        A fully-configured :class:`ToolCallingAgent` instance.
    """

    tool_objects: List[Tool] = [
        list_valuations_by_category_tool,
        search_valuation_descriptions_tool,
        get_valuation_amount_millions_tool,
        list_equity_unit_snapshots_tool,
        get_units_outstanding_by_registry_tool,
        list_assets_by_segment_tool,
        search_asset_descriptions_tool,
        get_asset_book_value_millions_tool,
        get_quarterly_kpi_value_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,          # reference path needs ~5 tool calls
        verbosity_level=20,    # keep detailed trace for debugging
        return_full_result=True,
    )


###############################################################################
# 3️⃣  CLI entry-point                                                      #
###############################################################################

def main() -> None:
    """Run the agent with a system prompt and persist the outputs to disk."""

    parser = argparse.ArgumentParser(description="Run the HEP per-unit valuation agent (smolagents)")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning trace")
    args = parser.parse_args()

    # 1️⃣  Load system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The agent may return numeric (float/int) or string; convert explicitly
    final_answer_str = str(result.output).strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer_str, encoding="utf-8")

    # Serialise the conversation for debugging purposes
    messages_serialised = []
    for m in result.messages:
        try:
            messages_serialised.append(m.dict())  # type: ignore[attr-defined]
        except Exception:
            messages_serialised.append(str(m))

    verbose_payload = {
        "output": final_answer_str,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
