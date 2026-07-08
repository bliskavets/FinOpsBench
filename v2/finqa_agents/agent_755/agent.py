import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for agent execution. "
        "Install via:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    filter_years_in_range,
    list_grant_types,
    get_batch_ids,
    get_batch_shares,
    add_integers,
    get_total_shares_any_type,
    get_average_shares_for_year,
)

###############################################################################
# Tool wrappers – each Python helper becomes a smolagents-compatible Tool.    #
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year for which the database contains grant data.

    Args:
        None

    Returns:
        List[int]: A sorted list of fiscal years (e.g. ``[2010, 2011, 2012]``).
    """
    return list_fiscal_years()


@_make_tool
def filter_years_in_range_tool(start_year: int, end_year: int) -> List[int]:
    """Keep only the fiscal years that fall inside the **inclusive** interval.

    Args:
        start_year (int): First fiscal year of the desired interval.
        end_year   (int): Last fiscal year of the desired interval.

    Returns:
        List[int]: Fiscal years between *start_year* and *end_year* that are
            actually present in the database.
    """
    return filter_years_in_range(start_year, end_year)


@_make_tool
def list_grant_types_tool() -> List[str]:
    """Return the textual names of every grant type present in the database.

    Args:
        None

    Returns:
        List[str]: Grant-type names such as ``["restricted_stock", "stock_options"]``.
    """
    return list_grant_types()


@_make_tool
def get_batch_ids_tool(year: int, grant_type_name: str) -> List[int]:
    """Return the IDs of all batches of *grant_type_name* that belong to *year*.

    Args:
        year (int): Fiscal year, e.g. ``2013``.
        grant_type_name (str): The grant-type string, e.g. ``"restricted_stock"``.

    Returns:
        List[int]: Primary-key identifiers of the matching batches.
    """
    return get_batch_ids(year, grant_type_name)


@_make_tool
def get_batch_shares_tool(batch_id: int) -> int:
    """Return the ``shares_granted`` figure for a specific batch.

    Args:
        batch_id (int): Primary-key identifier of the grant batch.

    Returns:
        int: Number of shares granted in that batch.
    """
    return get_batch_shares(batch_id)


@_make_tool
def add_integers_tool(values: List[int]) -> int:
    """Return the arithmetic sum of *values*.

    Args:
        values (List[int]): The integers to add together.

    Returns:
        int: Sum of the supplied integers.
    """
    return add_integers(values)

###############################################################################
# Decoy helpers – exposed but **not needed** for the correct answer.          #
###############################################################################

@_make_tool
def get_total_shares_any_type_tool(year: int) -> int:
    """(Decoy) Return total shares granted **across ALL grant types**.

    Args:
        year (int): Fiscal year, e.g. ``2011``.

    Returns:
        int: Aggregate shares for **all** grant types in *year*.
    """
    return get_total_shares_any_type(year)


@_make_tool
def get_average_shares_for_year_tool(year: int) -> float:
    """(Decoy) Return the average shares per batch in the year.

    Args:
        year (int): Fiscal year, e.g. ``2014``.

    Returns:
        float: Arithmetic mean of ``shares_granted`` across every batch in *year*.
    """
    return get_average_shares_for_year(year)

###############################################################################
# Agent factory                                                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ``ToolCallingAgent`` wired to the tools above.

    Args:
        model_name (str, optional): Chat-model identifier understood by *smolagents*.
        api_key (str, optional): OpenAI-compatible API key.
        api_base (str, optional): Base URL for an OpenAI-compatible endpoint.

    Returns:
        ToolCallingAgent: Ready-to-use agent object.
    """

    tools = [
        list_fiscal_years_tool,
        filter_years_in_range_tool,
        list_grant_types_tool,
        get_batch_ids_tool,
        get_batch_shares_tool,
        add_integers_tool,
        # decoys
        get_total_shares_any_type_tool,
        get_average_shares_for_year_tool,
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
# CLI entry-point – runs the agent given a system prompt.                     #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the verbose agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Base URL for OpenAI API (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()