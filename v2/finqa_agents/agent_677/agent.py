import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
#  Third-party dependency:  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation env will provide it
    raise ImportError(
        "The 'smolagents' library is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
#  Domain-specific helper functions that actually hit the SQLite DB
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_dividend_ids_by_record_date,
    list_component_ids_for_dividend,
    get_component_metadata,
    get_component_per_share_cents,
    get_component_aggregate_millions,
    #      – decoy helpers –
    get_dividend_payment_date,
    list_dividend_ids_by_declaration_date,
)

# ---------------------------------------------------------------------------
#  Wrap every low-level helper in a @tool-decorated shim so that smolagents
#  can inspect the signature & docstring and auto-generate a JSON schema.
#  IMPORTANT:  Each docstring **must** describe *all* arguments, otherwise
#  smolagents raises a DocstringParsingException.
# ---------------------------------------------------------------------------

@_make_tool
def list_dividend_ids_by_record_date_tool(record_date: str) -> List[int]:
    """Return dividend IDs whose *record_date* matches the supplied date.

    Args:
        record_date: The record date in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of primary-key IDs (integers) from the ``dividends`` table that
        exactly match *record_date*.  The list is sorted in ascending order.
    """
    return list_dividend_ids_by_record_date(record_date)


@_make_tool
def list_component_ids_for_dividend_tool(dividend_id: int) -> List[int]:
    """List all *component* row IDs that belong to a given dividend.

    Args:
        dividend_id: Primary-key ID of a row in the ``dividends`` table.

    Returns:
        A list of IDs (integers) from ``dividend_components`` that reference
        *dividend_id* via their foreign-key column ``dividend_id``.  Order is
        undefined.
    """
    return list_component_ids_for_dividend(dividend_id)


@_make_tool
def get_component_metadata_tool(component_id: int) -> Dict[str, str]:
    """Return *component_type* and *currency* for the specified component.

    Args:
        component_id: Primary-key ID of a row in ``dividend_components``.

    Returns:
        A dict ``{"component_type": str, "currency": str}`` describing the
        component.
    """
    return get_component_metadata(component_id)


@_make_tool
def get_component_per_share_cents_tool(component_id: int) -> int:
    """Return the per-share amount (in **cents**) for a component.

    Args:
        component_id: Primary-key ID of a row in ``dividend_components``.

    Returns:
        The cash amount per share expressed in **cents** (integer).  Divide by
        ``100.0`` to convert to US-dollars.
    """
    return get_component_per_share_cents(component_id)


@_make_tool
def get_component_aggregate_millions_tool(component_id: int) -> float:
    """Return the aggregate cash amount (USD millions) for a component.

    Args:
        component_id: Primary-key ID of a row in ``dividend_components``.

    Returns:
        The aggregate cash out-flow in *millions* of US-dollars (float).
    """
    return get_component_aggregate_millions(component_id)

# ---------------------------------------------------------------------------
#  Decoy helpers – not needed for the optimal plan but add realism/noise.
# ---------------------------------------------------------------------------

@_make_tool
def get_dividend_payment_date_tool(dividend_id: int) -> str:
    """Return the *payment date* (YYYY-MM-DD) for a dividend.  (Decoy)

    Args:
        dividend_id: Primary-key ID of a row in ``dividends``.

    Returns:
        The ``payment_date`` column value as an ISO formatted string.
    """
    return get_dividend_payment_date(dividend_id)


@_make_tool
def list_dividend_ids_by_declaration_date_tool(declaration_date: str) -> List[int]:
    """Return dividend IDs for a given *declaration date*.  (Decoy)

    Args:
        declaration_date: The declaration date in ISO format ``YYYY-MM-DD``.

    Returns:
        A list of dividend IDs (integers) whose ``declaration_date`` matches
        the supplied value.
    """
    return list_dividend_ids_by_declaration_date(declaration_date)


# Expose all Tool objects that the decorators have produced ------------------
TOOL_OBJECTS = [
    list_dividend_ids_by_record_date_tool,
    list_component_ids_for_dividend_tool,
    get_component_metadata_tool,
    get_component_per_share_cents_tool,
    get_component_aggregate_millions_tool,
    # – decoys –
    get_dividend_payment_date_tool,
    list_dividend_ids_by_declaration_date_tool,
]

# ---------------------------------------------------------------------------
#  Build a ready-to-use ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Return a *smolagents* ToolCallingAgent wired to our tools & LLM.

    Args:
        model_name: Identifier of the chat-model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key:     API key for the model provider (``None`` if not needed).
        api_base:    Custom base URL for the model endpoint (optional).

    Returns:
        An initialised ``ToolCallingAgent`` instance.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=TOOL_OBJECTS,
        model=model,
        max_steps=12,        # plenty for this task
        verbosity_level=20,  # capture full reasoning path
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
#  Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative CLI
    """Run the LLM agent on the dividend question and persist outputs."""

    parser = argparse.ArgumentParser(description="Run the dividend-Q&A LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer (plain text)")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file to store agent's reasoning & tool-call trace",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="LLM API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom base URL to the LLM service")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent ---------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Serialise messages as strings to make them JSON serialisable
    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": [str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
