import argparse
import json
from pathlib import Path
from typing import List, Optional, Any, Dict

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent, Tool  # type: ignore
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as _make_tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented tool layer) ---------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_issuer_id,
    fetch_instrument_id,
    list_issuance_amounts,
    aggregate_amounts,
    list_all_issuers,
    list_instruments_for_issuer,
    thousand_to_absolute,
)

###############################################################################
# 1. Wrap every helper with @tool so that smolagents can expose them to the LLM
###############################################################################


@_make_tool
def fetch_issuer_id_tool(issuer_name: str) -> Optional[int]:
    """Return the internal numeric *issuer_id* for a given issuer name.

    Args:
        issuer_name: Exact legal name of the issuer (e.g. "Kilimanjaro Re Ltd.").
    Returns:
        The integer issuer_id, or ``None`` if the issuer name is not present in
        the database.
    """
    return fetch_issuer_id(issuer_name)


@_make_tool
def fetch_instrument_id_tool(instrument_type: str) -> Optional[int]:
    """Return the internal numeric *instrument_id* for a given instrument type.

    Args:
        instrument_type: Instrument category such as "notes" or "reinsurance".
    Returns:
        The integer instrument_id, or ``None`` if the instrument type does not
        exist in the database.
    """
    return fetch_instrument_id(instrument_type)


@_make_tool
def list_issuance_amounts_tool(
    issuer_id: int,
    instrument_id: int,
    start_year: int,
    end_year: int,
) -> List[int]:
    """List issuance amounts (in *thousands* of USD) that satisfy **all** filters.

    Args:
        issuer_id: Numeric primary key for the issuer.
        instrument_id: Numeric primary key for the instrument type.
        start_year: First fiscal year (inclusive).
        end_year: Last fiscal year (inclusive).
    Returns:
        A list of integers where each element is an ``amount_thousand`` value.
    """
    return list_issuance_amounts(issuer_id, instrument_id, start_year, end_year)


@_make_tool
def aggregate_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of *amounts*.

    Args:
        amounts: List of integers expressed in *thousands* of USD.
    Returns:
        Integer sum of the provided list.
    """
    return aggregate_amounts(amounts)


# ------------------------- Optional / exploratory helpers --------------------


@_make_tool
def list_all_issuers_tool() -> List[str]:
    """Return an alphabetically sorted list of issuer names present in the DB."""
    return list_all_issuers()


@_make_tool
def list_instruments_for_issuer_tool(issuer_id: int) -> List[str]:
    """List every *instrument_type* that a given issuer has ever issued.

    Args:
        issuer_id: Numeric primary key corresponding to an issuer in the
            ``issuers`` table.
    Returns:
        A list of distinct instrument type strings (e.g., ["notes", "reinsurance"]).
    """
    return list_instruments_for_issuer(issuer_id)


@_make_tool
def thousand_to_absolute_tool(amount_thousand: int) -> int:
    """Convert a value expressed *in thousands* of USD to absolute dollars.

    Args:
        amount_thousand: Amount expressed in thousands (e.g., 450000).
    Returns:
        The absolute dollar value (e.g., 450000000).
    """
    return thousand_to_absolute(amount_thousand)


###############################################################################
# 2. Build the ToolCallingAgent ------------------------------------------------
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our financial tools."""

    tool_list: List[Tool] = [
        fetch_issuer_id_tool,
        fetch_instrument_id_tool,
        list_issuance_amounts_tool,
        aggregate_amounts_tool,
        # exploratory helpers (noise)
        list_all_issuers_tool,
        list_instruments_for_issuer_tool,
        thousand_to_absolute_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        model=model,
        tools=tool_list,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
# 3. Utility – serialise ChatMessage objects so they can be written as JSON
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Dict[str, Any]]:  # noqa: ANN401
    """Convert a list of ChatMessage-like objects into JSON-serialisable dicts."""
    serialised: List[Dict[str, Any]] = []
    for m in messages:
        if hasattr(m, "to_dict"):
            try:
                serialised.append(m.to_dict())
                continue
            except Exception:  # pragma: no cover – best-effort fallback
                pass
        serialised.append({
            "role": getattr(m, "role", None),
            "content": getattr(m, "content", str(m)),
        })
    return serialised


###############################################################################
# 4. CLI entry-point -----------------------------------------------------------
###############################################################################

def main() -> None:  # noqa: D401 – simple script wrapper
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not via env var)")
    parser.add_argument("--api_base", default=None, help="Alternative OpenAI base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build & invoke the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    final_answer_str = str(result.output).strip()
    Path(args.output).write_text(final_answer_str)

    verbose_payload = {
        "final_answer": final_answer_str,
        "messages": _serialise_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
