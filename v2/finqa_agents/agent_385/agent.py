import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py.  Import the raw Python
# callables and wrap each of them with the @tool decorator so that the LLM can
# invoke them by *name*.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_fiscal_year_id,
    get_balance_thousands,
    list_available_fiscal_years,
    get_movements_breakdown,
    get_first_open_tax_year,
    calculate_percentage_change,
)

###############################################################################
# 1️⃣  Wrap low-level functions as *smolagents* Tool objects.
#     Each docstring **must** include parameter descriptions; otherwise the
#     library cannot auto-derive a JSON schema.
###############################################################################

@_make_tool
def get_fiscal_year_id_tool(fiscal_year: int) -> int:
    """Return the database surrogate key for a fiscal year.

    Args:
        fiscal_year (int): Four-digit fiscal year (e.g., ``2011``).

    Returns:
        int: Internal identifier used throughout the database for the supplied
        fiscal year.
    """
    return get_fiscal_year_id(fiscal_year)


@_make_tool
def get_balance_thousands_tool(fiscal_year_id: int, balance_type: str) -> int:
    """Fetch the opening or closing balance (in *thousands* of USD).

    Args:
        fiscal_year_id (int): Primary-key value from the ``fiscal_years`` table.
        balance_type (str): Either ``"opening"`` or ``"closing"`` (case-insensitive).

    Returns:
        int: Amount in thousands of U.S. dollars.
    """
    return get_balance_thousands(fiscal_year_id, balance_type)


@_make_tool
def list_available_fiscal_years_tool() -> List[int]:
    """List every fiscal year present in the synthetic database.

    Returns:
        List[int]: Sorted list of fiscal-year numbers (e.g., ``[2009, 2010, …]``).
    """
    return list_available_fiscal_years()


@_make_tool
def get_movements_breakdown_tool(fiscal_year_id: int) -> Dict[str, int]:
    """Return the reconciliation line-item amounts for a fiscal year.

    Args:
        fiscal_year_id (int): Surrogate key for the desired fiscal year.

    Returns:
        Dict[str, int]: Mapping from movement category to amount (thousands USD).
    """
    return get_movements_breakdown(fiscal_year_id)


@_make_tool
def get_first_open_tax_year_tool(jurisdiction: str) -> int:
    """Retrieve the earliest tax year still open for a jurisdiction (distractor).

    Args:
        jurisdiction (str): Jurisdiction name, case-insensitive (e.g., ``"Canada"``).

    Returns:
        int: Earliest open tax year.
    """
    return get_first_open_tax_year(jurisdiction)


@_make_tool
def calculate_percentage_change_tool(start_amount: float, end_amount: float) -> float:
    """Compute percentage change from *start_amount* to *end_amount*.

    Args:
        start_amount (float): Starting value.
        end_amount   (float): Ending value.

    Returns:
        float: Percentage change rounded to one decimal place.
    """
    return calculate_percentage_change(start_amount, end_amount)

###############################################################################
# 2️⃣  Construct the agent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our finance tools."""

    tool_objects = [
        get_fiscal_year_id_tool,
        get_balance_thousands_tool,
        list_available_fiscal_years_tool,
        get_movements_breakdown_tool,
        get_first_open_tax_year_tool,
        calculate_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,          # generous upper-bound on reasoning turns
        verbosity_level=20,    # include tool-call traces in verbose output
        return_full_result=True,
    )
    return agent

###############################################################################
# 3️⃣  CLI entry-point
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Dict[str, Any]]:  # pragma: no cover
    """Safely serialise smolagents Message objects (version-agnostic)."""
    serialised = []
    for m in messages:
        if hasattr(m, "model_dump"):
            serialised.append(m.model_dump())
        elif hasattr(m, "dict"):
            serialised.append(m.dict())  # type: ignore[attr-defined]
        else:
            serialised.append(str(m))
    return serialised


def main() -> None:  # noqa: D401
    """Run the LLM agent with the provided system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Optional non-default OpenAI API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt from disk
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & run agent
    # ------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _serialise_messages(run_result.messages),
    }

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
