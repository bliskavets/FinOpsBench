import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# smolagents imports (the evaluation harness provides the library)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as e:  # pragma: no cover – smolagents must be present in the eval container
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with\n"
        "   pip install smolagents\n" + str(e)
    )

# ---------------------------------------------------------------------------
# Domain-specific tool functions – imported from *our* augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_note_id_by_exact_name,
    get_coupon_rate_percent,
    get_principal_balance_million,
    compute_annual_interest_expense,
    list_issuer_notes,
    get_issuer_average_coupon,
    sample_random_note_names,
)

###############################################################################
# Wrapper helpers – expose every python function above as a *smolagents* Tool
# NOTE:  Every docstring **must** include a description for *each* parameter so
#        that smolagents can derive a JSON schema from the annotations.
###############################################################################

@_make_tool
def find_note_id_by_exact_name_tool(note_name: str) -> int:  # noqa: D401
    """Return the internal *note_id* for a note whose name matches *exactly*.

    Args:
        note_name: Descriptive name of the note (e.g. "7.125% notes").

    Returns:
        SQLite surrogate key identifying the note.
    """
    return find_note_id_by_exact_name(note_name)


@_make_tool
def get_coupon_rate_percent_tool(note_id: int, year: int) -> float:  # noqa: D401
    """Retrieve the coupon (percent) that applied to the note in the year.

    Args:
        note_id: Internal identifier obtained via ``find_note_id_by_exact_name``.
        year: Fiscal year (e.g. 2005).

    Returns:
        Coupon rate expressed in percent (e.g. 7.125).
    """
    return get_coupon_rate_percent(note_id, year)


@_make_tool
def get_principal_balance_million_tool(note_id: int, year: int) -> float:  # noqa: D401
    """Fetch principal outstanding (in millions) for the given note/year.

    Args:
        note_id: Internal identifier that references the `notes` table.
        year: Fiscal year whose principal balance is requested.

    Returns:
        Principal amount in *millions* of USD.
    """
    return get_principal_balance_million(note_id, year)


@_make_tool
def compute_annual_interest_expense_tool(principal_million: float, rate_percent: float) -> float:  # noqa: D401,E501
    """Compute annual interest expense in millions of USD.

    Args:
        principal_million: Principal amount already expressed in millions of USD.
        rate_percent: Coupon / interest rate expressed in percent.

    Returns:
        Annual interest expense rounded to one decimal place (millions USD).
    """
    return compute_annual_interest_expense(principal_million, rate_percent)

###############################################################################
# *Supplementary / distractor* tools – not required for the optimal plan
###############################################################################

@_make_tool
def list_issuer_notes_tool(issuer_name: str) -> List[str]:
    """List all note issues for the specified issuer (distraction helper).

    Args:
        issuer_name: Name of the issuer (case-insensitive match).

    Returns:
        A list of note names belonging to the issuer.
    """
    return list_issuer_notes(issuer_name)


@_make_tool
def get_issuer_average_coupon_tool(issuer_name: str, year: int) -> float:
    """Return the issuer's average coupon rate across all notes (noise tool).

    Args:
        issuer_name: Issuer whose notes should be considered.
        year: Fiscal year that bounds the effective-date filter.

    Returns:
        Average coupon rate (percent) across the issuer's notes.
    """
    return get_issuer_average_coupon(issuer_name, year)


@_make_tool
def sample_random_note_names_tool(k: int = 5) -> List[str]:
    """Return *k* random note names from the database (exploration helper).

    Args:
        k: Number of random note names to return. Defaults to 5.

    Returns:
        List of randomly selected note names.
    """
    return sample_random_note_names(k)

###############################################################################
# Factory – create a ToolCallingAgent wired to all the wrappers above
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Initialise and return a *smolagents* ``ToolCallingAgent`` instance.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (OpenAI-compatible).
        api_base: Optional custom API base URL.

    Returns:
        Configured ``ToolCallingAgent`` ready to run.
    """

    tool_registry = [
        find_note_id_by_exact_name_tool,
        get_coupon_rate_percent_tool,
        get_principal_balance_million_tool,
        compute_annual_interest_expense_tool,
        list_issuer_notes_tool,
        get_issuer_average_coupon_tool,
        sample_random_note_names_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=10,              # a modest cap is sufficient for this task
        return_full_result=True,   # capture full trace for debugging/eval
    )

###############################################################################
# Command-line interface
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full agent result")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional non-default API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run --------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(agent_result.output.strip(), encoding="utf-8")

    # Serialise full result (messages, tool calls, etc.) for debugging
    Path(args.output_verbose).write_text(json.dumps(agent_result, default=str, indent=2))


if __name__ == "__main__":
    main()