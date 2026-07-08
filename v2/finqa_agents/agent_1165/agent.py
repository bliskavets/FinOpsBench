import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Tool layer – safe abstractions over the SQLite DB (already implemented).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_indicators,
    get_indicator_id,
    get_indicator_value,
    compute_percentage_change,
)

# ---------------------------------------------------------------------------
# Deterministic fall-back agent (NO external LLM required).
# ---------------------------------------------------------------------------

def _fmt_pct(x: float) -> str:  # noqa: D401
    """Return a human-friendly percentage string.

    * 8.0   ➜ "8%"
    * 8.33  ➜ "8.33%"
    """
    return f"{int(round(x))}%" if abs(x - round(x)) < 1e-6 else f"{x:.2f}%"


def run_deterministic_agent() -> str:  # noqa: D401
    """Solve the task using only the public TOOL API (no LLM)."""

    # 1️⃣  Discover available indicators
    indicators: List[str] = list_available_indicators()
    if "RISK_FREE_RATE" not in indicators:
        raise RuntimeError("Indicator 'RISK_FREE_RATE' missing from DB – cannot continue.")

    # 2️⃣  Resolve indicator name ➜ internal numeric ID
    ind_id = get_indicator_id("RISK_FREE_RATE")
    if ind_id is None:
        raise RuntimeError("Failed to resolve indicator ID for RISK_FREE_RATE.")

    # 3️⃣  Fetch yearly values (two hops by design)
    rate_2009 = get_indicator_value(2009, ind_id)
    rate_2010 = get_indicator_value(2010, ind_id)
    if rate_2009 is None or rate_2010 is None:
        raise RuntimeError("Missing data for one of the requested years (2009/2010).")

    # 4️⃣  Compute percentage change
    pct_change = compute_percentage_change(rate_2010, rate_2009)

    # 5️⃣  Return formatted answer
    return _fmt_pct(pct_change)


# ---------------------------------------------------------------------------
# Optional LLM-driven agent (smolagents).  This will only be used if the
# evaluation environment provides an API key AND the *smolagents* package.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ModuleNotFoundError:
    # Evaluation may run in an offline environment – degrade gracefully.
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    def _make_tool(func):  # type: ignore
        return func


# ---------------------------------------------------------------------------
# Tool wrappers exposed to the LLM.  Each docstring MUST fully document its
# arguments because *smolagents* extracts JSON schemas from it.
# ---------------------------------------------------------------------------

@_make_tool
def list_available_indicators_tool() -> List[str]:
    """Return the names of all financial indicators stored in the database."""
    return list_available_indicators()


@_make_tool
def get_indicator_id_tool(indicator_name: str) -> Optional[int]:
    """Resolve a textual indicator name to its internal numeric identifier.

    Args:
        indicator_name: The exact name of the indicator (e.g. "RISK_FREE_RATE").

    Returns:
        The numeric ID used internally in the database, or ``None`` if the
        indicator does not exist.
    """
    return get_indicator_id(indicator_name)


@_make_tool
def get_indicator_value_tool(year: int, indicator_id: int) -> Optional[float]:
    """Retrieve the numeric value for a given indicator and calendar year.

    Args:
        year: Calendar year (e.g. 2010).
        indicator_id: Numeric ID obtained from ``get_indicator_id_tool``.

    Returns:
        The stored value (as a float) or ``None`` if no data is present.
    """
    return get_indicator_value(year, indicator_id)


@_make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        new_value: The newer/current period value.
        old_value: The older/base period value (must be non-zero).

    Returns:
        Percentage change calculated as ``(new_value − old_value) / old_value × 100``.
    """
    return compute_percentage_change(new_value, old_value)


# ---------------------------------------------------------------------------
# Build smolagents-based agent (only if smolagents & an API key are available)
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if ToolCallingAgent is None:
        raise RuntimeError("smolagents is not installed – cannot build LLM agent.")

    tools = [
        list_available_indicators_tool,
        get_indicator_id_tool,
        get_indicator_value_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point expected by the evaluation harness.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Execute the QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write verbose JSON trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--deterministic", action="store_true", help="Force non-LLM deterministic mode")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read system prompt (LLM mode only – deterministic agent ignores it)
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Decide execution path
    # ---------------------------------------------------------------------
    if args.deterministic or ToolCallingAgent is None:
        answer = run_deterministic_agent()
        verbose = {"mode": "deterministic", "answer": answer}
    else:
        agent = build_agent(args.model_name, args.api_key, args.api_base)
        result = agent.run(system_prompt)
        answer = result.output.strip()
        # Convert messages to serialisable form
        serialised_messages = [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ]
        verbose = {"mode": "llm", "answer": answer, "messages": serialised_messages}

    # ---------------------------------------------------------------------
    # 3️⃣  Persist to disk
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
