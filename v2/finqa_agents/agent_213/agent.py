import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – provided by eval container
    raise ImportError(
        "The 'smolagents' package is required but not installed.\n"
        "Install it with  pip install smolagents  before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolbox)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – imported after smolagents shim
    list_statement_years,
    get_statement_id_by_year,
    list_line_item_names,
    get_line_item_amount,
    compute_percentage_change,
)

###############################################################################
#  Wrap every helper in a @_make_tool decorator so that *smolagents* can derive
#  a JSON schema automatically.  Keep the set minimal – only what is needed to
#  obtain the correct answer (plus the arithmetic helper).
###############################################################################

@_make_tool
def list_statement_years_tool() -> List[int]:
    """Return the fiscal years for which a financial statement exists.

    Returns:
        List[int]: Sorted list, e.g. ``[2010, 2011, 2012, …]``.
    """

    return list_statement_years()


@_make_tool
def get_statement_id_by_year_tool(year: int) -> int:  # noqa: D401
    """Obtain the internal *statement_id* for a given ``year``.

    Args:
        year (int): Fiscal year of interest (e.g., ``2017``).

    Returns:
        int: Unique identifier referencing the statement in the DB.
    """

    return get_statement_id_by_year(year)


@_make_tool
def list_line_item_names_tool(statement_id: int) -> List[str]:
    """List all line-item names that belong to *statement_id*.

    Args:
        statement_id (int): Identifier returned by
            :func:`get_statement_id_by_year_tool`.

    Returns:
        List[str]: Alphabetically sorted line-item labels.
    """

    return list_line_item_names(statement_id)


@_make_tool
def get_line_item_amount_tool(statement_id: int, line_item_name: str) -> float:  # noqa: E501
    """Fetch the numeric amount (in millions) for the requested line item.

    Args:
        statement_id (int): ID as obtained from
            :func:`get_statement_id_by_year_tool`.
        line_item_name (str): Exact case-insensitive label, e.g. ``"interest_income"``.

    Returns:
        float: Amount expressed in millions of U.S. dollars.
    """

    return get_line_item_amount(statement_id, line_item_name)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float, digits: int = 1) -> float:
    """Compute the percentage change between ``old_value`` and ``new_value``.

    Args:
        new_value (float): Later / newer figure.
        old_value (float): Earlier / baseline figure.
        digits (int, optional): Decimal places to round to (default ``1``).

    Returns:
        float: Percentage change (positive = growth, negative = decline).
    """

    return compute_percentage_change(new_value, old_value, digits)


# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a :class:`ToolCallingAgent` wired to our finance toolbox."""

    tools = [
        list_statement_years_tool,
        get_statement_id_by_year_tool,
        list_line_item_names_tool,
        get_line_item_amount_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[arg-type]

    return ToolCallingAgent(tools=tools, model=model, max_steps=10, return_full_result=True)


# ---------------------------------------------------------------------------
# JSON serialisation helper for verbose trace
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[dict]:
    """Convert ChatMessage / BaseModel objects into plain serialisable dicts."""

    serialised = []
    for m in messages:
        # pydantic BaseModel (e.g., from openai types) exposes `.model_dump()`
        if hasattr(m, "model_dump"):
            serialised.append(m.model_dump())  # type: ignore[attr-defined]
        # fallback – try to access common attributes
        elif hasattr(m, "role") and hasattr(m, "content"):
            serialised.append({"role": m.role, "content": m.content})  # type: ignore[attr-defined]
        else:
            serialised.append({"repr": repr(m)})
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple command-line driver
    """Run the LLM agent on the provided system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer is written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the verbose trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name for OpenAI")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (if needed)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs (both compact answer and verbose trace)
    final_answer: str = result.output.strip()
    verbose_payload = {
        "output": final_answer,
        "messages": _serialise_messages(getattr(result, "messages", [])),
    }

    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    # If no CLI args are supplied, show a quick usage hint instead of dying
    if len(sys.argv) == 1:
        print(
            "Usage: python agent.py --system_prompt_file PROMPT.txt --output ANSWER.txt --output_verbose TRACE.json",
            file=sys.stderr,
        )
        sys.exit(1)

    main()
