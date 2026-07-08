import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel       # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation env provides it
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_obligation_ids_by_keyword,
    get_opening_balance_for_year,
    compute_arithmetic_mean,
    # –– supplementary / noise ––
    list_all_obligation_codes,
    get_inflation_rate_for_year,
    get_total_adjustment_for_year,
)

###############################################################################
# Wrap plain Python functions into smolagents «Tool» objects
###############################################################################


@_make_tool  # type: ignore
def find_obligation_ids_by_keyword_tool(keyword: str) -> List[int]:
    """Locate obligation account identifiers that describe *keyword*.

    Args:
        keyword (str): Case-insensitive term that must appear in either the
            ``obligation_code`` or the ``description`` column of an account.

    Returns:
        List[int]: A list (possibly empty) of matching ``obligation_id`` values.
    """
    return find_obligation_ids_by_keyword(keyword)


@_make_tool  # type: ignore
def get_opening_balance_for_year_tool(obligation_id: int, fiscal_year: int) -> Optional[float]:
    """Retrieve the January-1 opening balance for a given obligation & year.

    Args:
        obligation_id (int): Primary-key of the obligation account.
        fiscal_year (int):  Calendar year whose January-1 balance is required
            (for example ``2003``).

    Returns:
        Optional[float]: The balance in *millions* of USD, or ``None`` when no
            record exists.
    """
    return get_opening_balance_for_year(obligation_id, fiscal_year)


@_make_tool  # type: ignore
def compute_arithmetic_mean_tool(value_a: float, value_b: float) -> float:
    """Compute the simple (unweighted) mean of two numbers.

    Args:
        value_a (float): First numeric value.
        value_b (float): Second numeric value.

    Returns:
        float: The arithmetic mean of *value_a* and *value_b*.
    """
    return compute_arithmetic_mean(value_a, value_b)


# ---------------------------------------------------------------------------
# Extra / distraction tools – exported to increase the action space
# ---------------------------------------------------------------------------

@_make_tool  # type: ignore
def list_all_obligation_codes_tool() -> List[Tuple[int, str]]:
    """Return every obligation account id alongside its code.

    Returns:
        List[Tuple[int, str]]: A list of ``(obligation_id, obligation_code)``.
    """
    return list_all_obligation_codes()


@_make_tool  # type: ignore
def get_inflation_rate_for_year_tool(year: int) -> Optional[float]:
    """Fetch the stored inflation rate for *year* (mostly noise).

    Args:
        year (int): Calendar year of interest.

    Returns:
        Optional[float]: Inflation rate in percent, or ``None`` if absent.
    """
    return get_inflation_rate_for_year(year)


@_make_tool  # type: ignore
def get_total_adjustment_for_year_tool(obligation_id: int, year: int) -> float:
    """Sum interim adjustment deltas for an obligation within a year.

    Args:
        obligation_id (int): Obligation account identifier.
        year (int): Calendar year whose adjustments are aggregated.

    Returns:
        float: The total adjustment amount (positive or negative) in millions
            of USD.
    """
    return get_total_adjustment_for_year(obligation_id, year)


###############################################################################
# Helper – construct the ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* and register all tools."""

    tool_objects: List[Tool] = [
        find_obligation_ids_by_keyword_tool,
        get_opening_balance_for_year_tool,
        compute_arithmetic_mean_tool,
        # –– noise ––
        list_all_obligation_codes_tool,
        get_inflation_rate_for_year_tool,
        get_total_adjustment_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,        # sufficient for a 2- or 3-hop chain
        verbosity_level=20,  # include reasoning trace in verbose output
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-calling LLM agent and save results to disk."""

    parser = argparse.ArgumentParser(description="Execute the financial-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for reasoning / call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI / compatible API key")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer)

    # 4️⃣  Persist verbose reasoning / messages for debugging
    def _serialise(obj):
        if hasattr(obj, "_asdict"):
            return obj._asdict()
        if hasattr(obj, "__dict__"):
            return obj.__dict__
        return str(obj)

    verbose_payload = {
        "output": final_answer,
        "messages": json.loads(json.dumps(run_result.messages, default=_serialise)),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
