import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependencies (the evaluation harness provides the package)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_categories,
    list_decoy_categories,
    list_regions,
    get_amount,
    get_credit_card_lines,
    get_core_categories,
    get_total_core_commitments,
    get_total_raw_from_db,
    calculate_percentage,
)

###############################################################################
#  1.  Wrap every public helper from *tools_augmented* with a SmolAgents Tool.
###############################################################################


@_make_tool
def list_all_categories_tool(
    include_decoys: bool = True,
    include_total: bool = True,
) -> List[str]:
    """Return all commitment-category names that exist in the database.

    Args:
        include_decoys: Whether to include auxiliary (decoy) commitment types
            that are **not** part of Citi's classic disclosure.
        include_total: Whether to include the synthetic "total" row that was
            inserted for data-consistency purposes.

    Returns:
        A list with the category names sorted alphabetically.
    """
    return list_all_categories(include_decoys=include_decoys, include_total=include_total)


@_make_tool
def list_decoy_categories_tool() -> List[str]:
    """Return only the *decoy* commitment-category names.

    Returns:
        A list of auxiliary commitment categories that should generally be
        excluded from the classic credit-commitment analysis.
    """
    return list_decoy_categories()


@_make_tool
def list_regions_tool() -> List[str]:
    """Return the geographic region identifiers stored in the DB.

    Returns:
        List of region short names, e.g. ["combined", "outside_us", "us"].
    """
    return list_regions()


@_make_tool
def get_amount_tool(category: str, year: int, region: str = "combined") -> int:
    """Fetch the dollar amount for a given *category / year / region*.

    Args:
        category: The commitment type (e.g. "credit card lines").
        year:     Fiscal year (e.g. 2017).
        region:   Geographic region: "us", "outside_us" or "combined".

    Returns:
        Amount in **millions** of USD.
    """
    return get_amount(category, year, region)


@_make_tool
def get_credit_card_lines_tool(year: int, region: str = "combined") -> int:
    """Convenience wrapper returning the *credit-card lines* figure.

    Args:
        year:   Fiscal year (e.g. 2017).
        region: Geographic region (default "combined").

    Returns:
        Amount in millions of USD for credit-card lines.
    """
    return get_credit_card_lines(year, region)


@_make_tool
def get_core_categories_tool() -> List[str]:
    """Return the *core* commitment categories (excludes decoys & total).

    Returns:
        List of category names that belong to Citi's standard disclosure.
    """
    return get_core_categories()


@_make_tool
def get_total_core_commitments_tool(year: int) -> int:
    """Return the total value of all *core* commitments for the specified year.

    Args:
        year: Fiscal year (e.g. 2017).

    Returns:
        Total amount (millions of USD) across all core categories.
    """
    return get_total_core_commitments(year)


@_make_tool
def get_total_raw_from_db_tool(year: int) -> int:
    """Return the *raw* synthetic total (includes decoys) for the year.

    Args:
        year: Fiscal year (e.g. 2017).

    Returns:
        Synthetic total amount in millions of USD (this figure **includes** the
        auxiliary commitment types).  Mostly useful to spot traps.
    """
    return get_total_raw_from_db(year)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, round_to_int: bool = True) -> str:
    """Convert two numbers into a percentage string.

    Args:
        part:         Numerator value.
        whole:        Denominator value.
        round_to_int: If *True* (default) the result is rounded to the nearest
            whole number.

    Returns:
        Percentage string suffixed with "%" (e.g. "69%" or "68.73%".)
    """
    return calculate_percentage(part, whole, round_to_int)


###############################################################################
#  2.  Helper that builds the configured ToolCallingAgent instance
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Assemble a *ToolCallingAgent* wired to the commitment-database tools.

    Args:
        model_name: Chat-model identifier for the OpenAI backend.
        api_key:    OpenAI API key (or compatible alternative provider).
        api_base:   Optional base URL when using a self-hosted API.

    Returns:
        Configured ToolCallingAgent instance.
    """

    tool_objects: List[Tool] = [
        list_all_categories_tool,
        list_decoy_categories_tool,
        list_regions_tool,
        get_amount_tool,
        get_credit_card_lines_tool,
        get_core_categories_tool,
        get_total_core_commitments_tool,
        get_total_raw_from_db_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,          # generous exploration budget
        verbosity_level=20,    # keep reasoning trace verbose for debugging
        return_full_result=True,
    )


###############################################################################
#  3.  CLI entry-point invoked by the evaluation harness
###############################################################################

def main() -> None:
    """Run the agent on the supplied system-prompt file and save its answer."""

    parser = argparse.ArgumentParser(description="Run the credit-commitment QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning / tool-call trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the outputs expected by the evaluation harness
    Path(args.output).write_text(result.output.strip())

    # The messages may be Pydantic objects – convert them into plain dicts/strs
    messages_serialisable = []
    for m in result.messages:
        if hasattr(m, "model_dump"):
            messages_serialisable.append(m.model_dump())
        else:
            messages_serialisable.append(str(m))

    verbose_payload = {
        "final_answer": result.output,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
