import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – evaluation harness supplies smolagents
    raise ImportError(
        "The 'smolagents' package is required for agent execution. Install it with `pip install smolagents`."
    )

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (imported from tools_augmented.py)
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_issuer_id,
    list_security_issuance_ids,
    filter_issuance_ids_by_period,
    list_note_ids_from_issuances,
    get_note_details,
    sum_face_values_thousand,
    convert_thousand_to_usd,
    count_total_issuances_for_issuer,
)

###############################################################################
# Wrap each low-level function with smolagents' @tool decorator so the agent
# can invoke them through the function-calling interface.
###############################################################################

@_make_tool
def lookup_issuer_id_tool(issuer_name: str) -> int:
    """Return the internal identifier of an issuer.

    Args:
        issuer_name: Name of the issuer (case-insensitive).

    Returns:
        Positive integer – primary-key of the issuer.
    """
    return lookup_issuer_id(issuer_name)


@_make_tool
def list_security_issuance_ids_tool(issuer_id: int) -> List[int]:
    """List all security_issuance record IDs for the issuer.

    Args:
        issuer_id: ID obtained from *lookup_issuer_id_tool*.

    Returns:
        List of issuance IDs sorted by issue_date.
    """
    return list_security_issuance_ids(issuer_id)


@_make_tool
def filter_issuance_ids_by_period_tool(
    issuance_ids: List[int],
    start_date: str,
    end_date: str,
) -> List[int]:
    """Filter issuance IDs so only those inside the date window remain.

    Args:
        issuance_ids: IDs to filter.
        start_date: Inclusive YYYY-MM-DD lower bound.
        end_date: Inclusive YYYY-MM-DD upper bound.

    Returns:
        Filtered list of issuance IDs.
    """
    return filter_issuance_ids_by_period(issuance_ids, start_date, end_date)


@_make_tool
def list_note_ids_from_issuances_tool(issuance_ids: List[int]) -> List[int]:
    """Return note IDs linked to the supplied issuance IDs.

    Args:
        issuance_ids: Security issuance IDs.

    Returns:
        List of note IDs.
    """
    return list_note_ids_from_issuances(issuance_ids)


@_make_tool
def get_note_details_tool(note_id: int) -> dict:
    """Retrieve details for a single note.

    Args:
        note_id: Primary-key of the note to inspect.

    Returns:
        Dictionary with keys ``face_value_thousand`` (int) and ``currency_code`` (str).
    """
    return get_note_details(note_id)


@_make_tool
def sum_face_values_thousand_tool(note_ids: List[int]) -> int:
    """Sum face_value_thousand across multiple notes.

    Args:
        note_ids: List of note primary-keys whose face values should be aggregated.

    Returns:
        Integer equal to the sum of ``face_value_thousand`` over the supplied notes.
    """
    return sum_face_values_thousand(note_ids)


# ---------------------------------------------------------------------------
# Supplementary / distractor tools – not needed for the optimal path but
# exposed to enlarge the agent's search space.
# ---------------------------------------------------------------------------

@_make_tool
def convert_thousand_to_usd_tool(amount_thousand: int, currency_code: str) -> float:
    """Convert an amount (in thousands of *currency_code*) to thousands of USD.

    Args:
        amount_thousand: The amount expressed in thousands of the original currency.
        currency_code: ISO 4217 currency code (e.g., "EUR").

    Returns:
        Equivalent amount expressed in thousands of USD.
    """
    return convert_thousand_to_usd(amount_thousand, currency_code)


@_make_tool
def count_total_issuances_for_issuer_tool(issuer_name: str) -> int:
    """Count how many security issuances a given issuer has.

    Args:
        issuer_name: Name of the issuer (case-insensitive).

    Returns:
        Total number of security_issuance rows for that issuer.
    """
    return count_total_issuances_for_issuer(issuer_name)


###############################################################################
# Helper to build the ToolCallingAgent
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a smolagents ToolCallingAgent wired to our tools."""

    tool_objects: List[Tool] = [
        lookup_issuer_id_tool,
        list_security_issuance_ids_tool,
        filter_issuance_ids_by_period_tool,
        list_note_ids_from_issuances_tool,
        get_note_details_tool,
        sum_face_values_thousand_tool,
        convert_thousand_to_usd_tool,
        count_total_issuances_for_issuer_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning trace in verbose JSON
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the LLM-powered agent with the provided system prompt."""

    parser = argparse.ArgumentParser(description="Execute the Kilimanjaro QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be stored")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the *final answer* (plain text, trimmed)
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist a machine-readable verbose trace
    verbose_payload = json.dumps(result.__dict__, indent=2, default=str)
    Path(args.output_verbose).write_text(verbose_payload)


if __name__ == "__main__":
    main()
