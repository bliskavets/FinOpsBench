import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# 1) Make sure the **augmented** synthetic DB exists so that every subsequent
#    tool-call succeeds.  We rebuild it on every run – it is fast and prevents
#    stale / partial schemas left by other scripts in the harness.
# ---------------------------------------------------------------------------
import sqlite3
from synthetic_db_generator_augmented import build_schema as _build_augmented_db

def _ensure_fresh_augmented_db() -> None:
    """(Re)create the augmented SQLite database used by every tool.

    The function is idempotent – it drops existing tables and re-creates them
    via ``build_schema`` so the schema always matches expectations.
    """
    db_path = Path(__file__).with_name("synthetic_finance.db")
    conn = sqlite3.connect(str(db_path))  # RW connection; file is created if absent.
    try:
        _build_augmented_db(conn)
    finally:
        conn.close()

# Do the check/build *before* any tool imports (they open the DB in read-only
# mode and would fail if the schema were missing).
_ensure_fresh_augmented_db()

# ---------------------------------------------------------------------------
# 2) Import business-logic helpers from *tools_augmented.py*  ➜  wrap them with
#    `smolagents.tools.tool` so that the LLM can invoke them.  Each wrapper
#    MUST have a fully-specified Google-style docstring so that smolagents can
#    autogenerate the JSON schema without throwing ``DocstringParsingException``.
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_metric_value,
    get_share_count,
    get_standard_sensitivity_libor_shift,
    get_annual_interest_expense_impact,
    convert_millions_to_ten_thousand_units,
    list_libor_shift_narratives,
    list_fx_currencies,
    get_fx_forward_contracts_for_currency,
)

try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the eval env must provide it
    raise ImportError("The 'smolagents' package is required but not installed.") from exc

###############################################################################
#                                CORE TOOLS                                  #
###############################################################################

@_make_tool
def get_metric_value_tool(metric_name: str, year: int) -> float:
    """Return the value of a financial *metric* for a specific *year*.

    Args:
        metric_name: The canonical name of the metric (e.g., ``"diluted_eps"``,
            ``"revenue"``).
        year: Four-digit fiscal year (e.g., ``2008``).

    Returns:
        The value associated with *metric_name* for the given *year*.
    """
    return get_metric_value(metric_name, year)


@_make_tool
def get_share_count_tool(class_name: str, year: int, share_type: str = "basic") -> float:
    """Return the weighted-average share count (in millions) for a class/year.

    Args:
        class_name: Share-class identifier – normally ``"common"`` or
            ``"preferred"``.
        year: Fiscal year for which the share count is requested.
        share_type: Either ``"basic"`` or ``"diluted"``.  Defaults to
            ``"basic"``.

    Returns:
        Share count expressed in **millions** of shares.
    """
    return get_share_count(class_name, year, share_type)

###############################################################################
#                             DECOY / EXTRA TOOLS                            #
###############################################################################

@_make_tool
def get_standard_sensitivity_libor_shift_tool() -> int:
    """Return the basis-point shift used in the company's LIBOR sensitivity.

    Returns:
        The standard parallel shift (in basis points) applied to LIBOR when the
        company discloses interest-rate sensitivity in its filings.  Historically
        this is **100**.
    """
    return get_standard_sensitivity_libor_shift()


@_make_tool
def get_annual_interest_expense_impact_tool(year: int, shift_bp: int) -> float:
    """Return the change in interest expense (in millions) for a LIBOR move.

    Args:
        year: Fiscal year for the calculation (e.g., ``2009``).
        shift_bp: Magnitude of the hypothetical LIBOR move (basis points).

    Returns:
        Estimated change in annual interest expense (USD millions).
    """
    return get_annual_interest_expense_impact(year, shift_bp)


@_make_tool
def convert_millions_to_ten_thousand_units_tool(amount_millions: float) -> int:
    """Convert millions → tens-of-thousands of dollars.

    Args:
        amount_millions: Dollar amount expressed in **millions**.

    Returns:
        The amount converted to *tens of thousands* of dollars (rounded).
    """
    return convert_millions_to_ten_thousand_units(amount_millions)


@_make_tool
def list_libor_shift_narratives_tool() -> Dict[int, str]:
    """Return boiler-plate disclosure texts for ±LIBOR shifts.

    Returns:
        Mapping: shift (basis points) → narrative sentence.
    """
    return list_libor_shift_narratives()


@_make_tool
def list_fx_currencies_tool() -> List[str]:
    """List ISO currency codes present in the fictitious FX table.

    Returns:
        A list of 3-letter ISO currency codes.
    """
    return list_fx_currencies()


@_make_tool
def get_fx_forward_contracts_for_currency_tool(currency_code: str) -> List[Dict[str, Any]]:
    """Return fabricated FX-forward contracts for *currency_code*.

    Args:
        currency_code: ISO currency code (e.g., ``"USD"``).

    Returns:
        A list of dicts, each representing a forward contract.
    """
    return get_fx_forward_contracts_for_currency(currency_code)

###############################################################################
#                          Agent construction helper                          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to all our tool wrappers.

    Args:
        model_name: OpenAI chat-model ID (default ``gpt-3.5-turbo-0613``).
        api_key: OpenAI API key.
        api_base: Alternate OpenAI base URL (if using a proxy-compatible stack).

    Returns:
        A configured ``ToolCallingAgent`` instance ready for ``run(system_prompt)``.
    """
    tool_objs = [
        # Essential tools for solving the task
        get_metric_value_tool,
        get_share_count_tool,
        # Additional / noise tools
        get_standard_sensitivity_libor_shift_tool,
        get_annual_interest_expense_impact_tool,
        convert_millions_to_ten_thousand_units_tool,
        list_libor_shift_narratives_tool,
        list_fx_currencies_tool,
        get_fx_forward_contracts_for_currency_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=0,  # set to 0 → minimal stdout noise during evaluation
        return_full_result=True,
    )
    return agent

###############################################################################
#                                 Main CLI                                   #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent on a system prompt and write results to disk."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool-calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    try:
        result = agent.run(system_prompt)  # LLMResult from smolagents
    except Exception as exc:
        sys.stderr.write(f"[agent.py] Agent execution failed: {exc}\n")
        sys.exit(1)

    # 3️⃣  Persist the assistant's final answer (strip whitespace/newlines)
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist a *verbose* JSON artefact with full message history for debugging
    verbose_payload = {
        "output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":  # pragma: no cover
    main()
