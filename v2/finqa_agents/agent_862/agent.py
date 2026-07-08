import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents ----------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise SystemExit(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific low-level functions (tool back-end) ------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_share_type_names,
    get_share_type_id_by_name,
    get_year_end_nonvested_shares_by_id,
    get_in_year_nonvested_share_movements_by_id,
    get_total_option_intrinsic_value,
    get_cash_received_from_option_exercises,
)

# ---------------------------------------------------------------------------
# Wrap each low-level function with the smolagents @tool decorator -----------
# ---------------------------------------------------------------------------

@_make_tool
def list_share_type_names_tool() -> List[str]:
    """Return all *share-type* names available in the database."""

    return list_share_type_names()


@_make_tool
def get_share_type_id_by_name_tool(name: str) -> int:
    """Return the internal numeric ID for a given share-type name.

    Args:
        name: Share-type name (e.g. ``"incentive_performance_unit"``).

    Returns:
        The integer primary-key ID corresponding to the supplied share type.
    """

    return get_share_type_id_by_name(name)


@_make_tool
def get_year_end_nonvested_shares_by_id_tool(share_type_id: int, fiscal_year: int) -> int:
    """Return year-end *non-vested* share balance (in thousands).

    Args:
        share_type_id: Numeric ID returned by ``get_share_type_id_by_name``.
        fiscal_year:   Fiscal year for which to retrieve the balance (e.g. 2013).

    Returns:
        Shares outstanding (in thousands) for the given type and year.
    """

    return get_year_end_nonvested_shares_by_id(share_type_id, fiscal_year)


@_make_tool
def get_in_year_nonvested_share_movements_by_id_tool(
    share_type_id: int, fiscal_year: int
) -> List[Tuple[str, int]]:
    """Return the list of in-year movements for a share type.

    Args:
        share_type_id: Numeric ID of the share type.
        fiscal_year:   Year whose movements you wish to inspect.

    Returns:
        A list of tuples ``(movement_type, amount_thousands)``.
    """

    return get_in_year_nonvested_share_movements_by_id(share_type_id, fiscal_year)


# -------------------- Distraction / noise tools ----------------------------

@_make_tool
def get_total_option_intrinsic_value_tool(year: int) -> int:
    """Return total intrinsic value (USD millions) of options exercised.

    Args:
        year: Fiscal year of interest.

    Returns:
        Intrinsic value of options exercised (USD millions).
    """

    return get_total_option_intrinsic_value(year)


@_make_tool
def get_cash_received_from_option_exercises_tool(year: int) -> int:
    """Return cash received (USD millions) from option exercises.

    Args:
        year: Fiscal year of interest.

    Returns:
        Cash received from option exercises (USD millions).
    """

    return get_cash_received_from_option_exercises(year)


# Collect wrapped tool objects so they can be passed to the agent ----------
_TOOL_OBJECTS = [
    list_share_type_names_tool,
    get_share_type_id_by_name_tool,
    get_year_end_nonvested_shares_by_id_tool,
    get_in_year_nonvested_share_movements_by_id_tool,
    # Noise tools -----------------------------------------------------------
    get_total_option_intrinsic_value_tool,
    get_cash_received_from_option_exercises_tool,
]


# ---------------------------------------------------------------------------
# Helper: build the ToolCallingAgent ----------------------------------------
# ---------------------------------------------------------------------------

def _build_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to our finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=15,  # generous step budget
        verbosity_level=20,  # include thought & tool use in verbose log
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Main CLI entry-point ------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the finance Q&A agent with tool-calling abilities.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model ID")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent -------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs ---------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()