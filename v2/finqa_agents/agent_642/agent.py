import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – handled by evaluation env
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific raw tool functions imported from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_note_ids_by_type,
    list_years_with_expense,
    get_interest_expense,
    add_values,
    # supplementary / distractors
    list_all_note_types,
    get_note_name,
    get_libor_rate,
    convert_currency,
)

# ---------------------------------------------------------------------------
# Wrap raw Python functions into *smolagents* Tool objects.
# IMPORTANT:  The smolagents library expects every argument to be documented
# in the docstring (under an "Args:" section) so that it can auto-generate a
# JSON schema.  Missing descriptions will raise an exception at runtime.
# ---------------------------------------------------------------------------

@_make_tool
def list_note_ids_by_type_tool(note_type: str) -> List[int]:
    """Return DB IDs for all notes whose *note_type* matches *note_type*.

    Args:
        note_type: Exact value of the ``note_type`` column to match (e.g.,
            "long-term subordinated").

    Returns:
        A list of integer ``note_id`` values sorted in ascending order.
    """
    return list_note_ids_by_type(note_type)


@_make_tool
def list_years_with_expense_tool(note_id: int) -> List[int]:
    """List every fiscal year with an interest-expense record for *note_id*.

    Args:
        note_id: Primary-key ID of the note whose expense history is requested.

    Returns:
        A sorted list of fiscal years (integers).
    """
    return list_years_with_expense(note_id)


@_make_tool
def get_interest_expense_tool(note_id: int, year: int) -> int:
    """Return the interest expense (thousands USD) for *note_id* in *year*.

    Args:
        note_id: Primary-key ID of the note.
        year: Fiscal year for which the expense should be fetched (e.g., 2016).

    Returns:
        Interest expense expressed in **thousands of US dollars**.
    """
    return get_interest_expense(note_id, year)


@_make_tool
def add_values_tool(values: List[int]) -> int:
    """Return the arithmetic sum of the supplied integers.

    Args:
        values: A list of integer values to be summed.

    Returns:
        The numeric sum of all elements of *values*.
    """
    return add_values(values)

# ── supplementary / decoy tools ────────────────────────────────────────────

@_make_tool
def list_all_note_types_tool() -> List[str]:
    """Return every distinct ``note_type`` present in the database.

    Returns:
        A list of note-type strings (e.g., ["long-term subordinated", "senior"]).
    """
    return list_all_note_types()


@_make_tool
def get_note_name_tool(note_id: int) -> str:
    """Return the human-readable ``note_name`` for *note_id*.

    Args:
        note_id: Primary-key ID of the note.

    Returns:
        The ``note_name`` string (e.g., "LTSN-2007").
    """
    return get_note_name(note_id)


@_make_tool
def get_libor_rate_tool(fixing_date: str, tenor: str = "3M") -> Optional[float]:
    """Retrieve historical LIBOR rate for *fixing_date* and *tenor*.

    Args:
        fixing_date: ISO-formatted date string (YYYY-MM-DD).
        tenor: LIBOR tenor (default "3M").

    Returns:
        The LIBOR rate in percent, or ``None`` if unavailable.
    """
    return get_libor_rate(fixing_date, tenor)


@_make_tool
def convert_currency_tool(amount: float, from_ccy: str, to_ccy: str, date: str) -> float:
    """Convert *amount* from *from_ccy* to *to_ccy* using the spot FX on *date*.

    Args:
        amount: Monetary amount in the *from_ccy* currency.
        from_ccy: ISO currency code of the amount's original currency.
        to_ccy: ISO currency code of the target currency.
        date: ISO date (YYYY-MM-DD) for which the FX rate should be applied.

    Returns:
        Converted amount expressed in *to_ccy*.
    """
    return convert_currency(amount, from_ccy, to_ccy, date)

# ---------------------------------------------------------------------------
# Helper function to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the OpenAI-compatible service (may be ``None`` if
            the environment variable ``OPENAI_API_KEY`` is set).
        api_base: Optional override for the API's base URL.

    Returns:
        A ready-to-use ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    tools = [
        list_note_ids_by_type_tool,
        list_years_with_expense_tool,
        get_interest_expense_tool,
        add_values_tool,
        # decoys
        list_all_note_types_tool,
        get_note_name_tool,
        get_libor_rate_tool,
        convert_currency_tool,
    ]

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # generous but bounded
        verbosity_level=20,    # capture intermediate reasoning
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the smolagents financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for the chat completion API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env var overrides)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for OpenAI-compatible API")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
