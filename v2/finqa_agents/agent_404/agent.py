import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# External dependency (must be present in evaluation environment)
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific primitives (imported from the augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    get_instrument_id,
    list_hedge_records_for_instrument,
    filter_records_by_date,
    filter_records_by_designation,
    extract_notional_amount,
    compute_absolute_difference,
    list_undesignated_instruments,   # decoy – not required for the optimal answer
)

###############################################################################
# Tool wrappers – every function is decorated with @_make_tool so that
# `smolagents` can automatically expose it to the LLM.  IMPORTANT: the
# docstrings **must** follow Google/Numpy style with explicit *Args* / *Returns*
# sections; otherwise `smolagents` raises a DocstringParsingException.
###############################################################################

@_make_tool
def list_all_instruments_tool(as_of_date: str) -> List[str]:
    """Return the names of every instrument that has at least one hedge record
    on the specified date.

    Args:
        as_of_date: ISO-formatted date string (YYYY-MM-DD) that represents the
            balance-sheet cut-off date of interest (e.g., "2009-10-31").

    Returns:
        A list of instrument names (strings) sorted alphabetically.
    """
    return list_all_instruments(as_of_date)


@_make_tool
def get_instrument_id_tool(instrument_name: str) -> int:
    """Translate a human-readable *instrument_name* into its internal primary-key.

    Args:
        instrument_name: Exact name of the instrument, as returned by
            ``list_all_instruments_tool``.

    Returns:
        The integer primary-key ``id`` for the instrument inside the database.
    """
    return get_instrument_id(instrument_name)


@_make_tool
def list_hedge_records_for_instrument_tool(instrument_id: int) -> List[Dict[str, Any]]:
    """Fetch **all** hedge records for the specified instrument.

    Args:
        instrument_id: Primary-key ID of the instrument (see
            ``get_instrument_id_tool``).

    Returns:
        A list of dictionaries; each dictionary contains the columns
        ``id, instrument_id, designation_type, notional_amount_million, as_of_date``.
    """
    return list_hedge_records_for_instrument(instrument_id)


@_make_tool
def filter_records_by_date_tool(records: List[Dict[str, Any]], wanted_date: str) -> List[Dict[str, Any]]:
    """Keep only those hedge records whose ``as_of_date`` matches *wanted_date*.

    Args:
        records: List of hedge-record dictionaries (output of
            ``list_hedge_records_for_instrument_tool``).
        wanted_date: ISO date string (YYYY-MM-DD) used for filtering.

    Returns:
        The subset of *records* whose ``as_of_date`` equals *wanted_date*.
    """
    return filter_records_by_date(records, wanted_date)


@_make_tool
def filter_records_by_designation_tool(records: List[Dict[str, Any]], allowed_designations: List[str]) -> List[Dict[str, Any]]:
    """Filter hedge records by their ``designation_type``.

    Args:
        records: List of hedge-record dictionaries.
        allowed_designations: A list of designation types (strings) that should
            be retained, e.g., `["fair_value", "cash_flow"]`.

    Returns:
        The subset of *records* whose ``designation_type`` is in
        *allowed_designations*.
    """
    return filter_records_by_designation(records, allowed_designations)


@_make_tool
def extract_notional_amount_tool(record: Dict[str, Any]) -> float:
    """Extract the numeric notional amount (in millions) from a single record.

    Args:
        record: One hedge-record dictionary (typically an element of the list
            returned by a filtering tool).

    Returns:
        The ``notional_amount_million`` field as a float.
    """
    return extract_notional_amount(record)


@_make_tool
def compute_absolute_difference_tool(val1: float, val2: float) -> int:
    """Compute the absolute difference between *val1* and *val2*.

    Args:
        val1: First numeric value (float).
        val2: Second numeric value (float).

    Returns:
        The absolute difference ``|val1 − val2|`` rounded to the nearest
        integer.  Units are millions of USD.
    """
    return compute_absolute_difference(val1, val2)


# ---------------------------------------------------------------------------
# Distractor tool – included to enlarge the search space, not required.
# ---------------------------------------------------------------------------

@_make_tool
def list_undesignated_instruments_tool(as_of_date: str) -> List[str]:
    """Return instruments that are *undesignated* on the given date (decoy).

    Args:
        as_of_date: ISO date string (YYYY-MM-DD).

    Returns:
        A list of instrument names that have ``designation_type = 'undesignated'``
        for the specified date.
    """
    return list_undesignated_instruments(as_of_date)

###############################################################################
# Agent factory
###############################################################################

def build_agent(model_name: str,
                api_key: Optional[str] = None,
                api_base: Optional[str] = None) -> ToolCallingAgent:
    """Assemble a *ToolCallingAgent* wired to the exposed tools.

    Args:
        model_name: Identifier of the chat-model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: Optional API key for the model provider.
        api_base: Optional base URL for self-hosted endpoints.

    Returns:
        A ready-to-run :class:`ToolCallingAgent` instance.
    """
    tool_objects = [
        # discovery / distraction
        list_all_instruments_tool,
        list_undesignated_instruments_tool,  # decoy
        # id & record retrieval
        get_instrument_id_tool,
        list_hedge_records_for_instrument_tool,
        # filtering helpers
        filter_records_by_date_tool,
        filter_records_by_designation_tool,
        # numeric helpers
        extract_notional_amount_tool,
        compute_absolute_difference_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# Command-line entry-point
###############################################################################

def main() -> None:
    """Execute the agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path where the verbose JSON trace will be stored")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Serialise messages for debugging – degrade gracefully if object lacks to_dict()
    messages_serialisable = []
    for msg in run_result.messages:
        try:
            messages_serialisable.append(msg.to_dict())
        except AttributeError:
            messages_serialisable.append(str(msg))

    Path(args.output_verbose).write_text(
        json.dumps({"answer": final_answer, "messages": messages_serialisable}, indent=2)
    )


if __name__ == "__main__":
    main()