import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – required in the evaluation env
    raise ImportError(
        "The `smolagents` package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (augmented tool layer)
# ---------------------------------------------------------------------------
import tools_augmented as t  # noqa: E402 – patch DB path immediately after import

_EXPECTED_DB = Path(__file__).parent / "synthetic_finance.db"
if getattr(t, "_DB_PATH", None) != _EXPECTED_DB:
    t._DB_PATH = _EXPECTED_DB  # type: ignore[attr-defined]
    # Clear the cached connection so subsequent calls open the correct file
    if hasattr(t, "_get_connection") and hasattr(t._get_connection, "cache_clear"):
        t._get_connection.cache_clear()

# Public helper functions (after DB path fix)
from tools_augmented import (  # noqa: E402
    find_executive_id_by_name,
    get_option_grant_details,
    get_exercise_price_for_year,
    compute_dollar_value,
    convert_to_millions,
    # Distractors to enlarge the search space – *not* needed for the answer
    list_equity_plans,
    get_total_other_compensation,
)

# ---------------------------------------------------------------------------
# Wrap each helper in a @tool decorator so smolagents can create JSON schemas.
# ---------------------------------------------------------------------------


@_tool
def find_executive_id_by_name_tool(name: str) -> Optional[int]:
    """Resolve an executive's *internal* identifier.

    Args:
        name: The executive's full name as it appears in the report text.

    Returns:
        Numerical ``executive_id`` if a match is found, otherwise **None**.
    """
    return find_executive_id_by_name(name)


@_tool
def get_option_grant_details_tool(executive_id: int, grant_year: int) -> Optional[Dict[str, Any]]:
    """Fetch stock-option grant metadata for a specific executive and year.

    Args:
        executive_id: Identifier obtained via ``find_executive_id_by_name_tool``.
        grant_year:   Calendar year of interest (e.g., ``2008``).

    Returns:
        A dictionary that always includes the key ``"option_count"`` or **None**
        if no grants exist for that year.
    """
    return get_option_grant_details(executive_id, grant_year)


@_tool
def get_exercise_price_for_year_tool(year: int) -> float:
    """Return the official exercise price that applies to grants made in *year*.

    Args:
        year: Calendar year for which the exercise price is requested (e.g., 2008).

    Returns:
        The exercise price in US-dollar terms for the specified calendar year.
    """
    return get_exercise_price_for_year(year)


@_tool
def compute_dollar_value_tool(option_count: int, exercise_price: float) -> float:
    """Calculate the gross dollar value of an option grant.

    Args:
        option_count: Number of option shares.
        exercise_price: Exercise price per share (USD).

    Returns:
        ``option_count × exercise_price`` expressed in US dollars.
    """
    return compute_dollar_value(option_count, exercise_price)


@_tool
def convert_to_millions_tool(dollar_amount: float, precision: int = 1) -> float:
    """Convert a dollar amount to millions, rounded to *precision* decimal places.

    Args:
        dollar_amount: Amount in US dollars.
        precision: Number of decimal places to retain (default **1**).

    Returns:
        The amount expressed in millions of dollars.
    """
    return convert_to_millions(dollar_amount, precision)


# -------------------------
# Distractor wrappers – optional
# -------------------------


@_tool
def list_equity_plans_tool() -> List[List[Any]]:
    """Return ``[plan_id, plan_name]`` for every equity plan (distractor)."""
    return list_equity_plans()


@_tool
def get_total_other_compensation_tool(executive_id: int, year: int) -> float:
    """Return an executive's *other* compensation for *year* (distractor).

    Args:
        executive_id: Internal identifier of the executive.
        year: Calendar year of interest.

    Returns:
        Total non-equity compensation paid during *year* (USD).
    """
    return get_total_other_compensation(executive_id, year)


# ---------------------------------------------------------------------------
# Helper – construct a ToolCallingAgent wired with the above tools
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        find_executive_id_by_name_tool,
        get_option_grant_details_tool,
        get_exercise_price_for_year_tool,
        compute_dollar_value_tool,
        convert_to_millions_tool,
        # Distractors
        list_equity_plans_tool,
        get_total_other_compensation_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=10,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# JSON-serialisation helper – fall back to ``str(obj)`` when default fails
# ---------------------------------------------------------------------------

def _json_dumps_safe(payload: Any, path: Path) -> None:
    """Dump *payload* to *path* as JSON, falling back to ``str`` for unknown types."""

    def _default(o):  # noqa: D401 – nested helper
        return str(o)

    path.write_text(json.dumps(payload, indent=2, default=_default))


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent and save outputs
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – script-style docstring not needed
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="System prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL")
    parser.add_argument("--output", required=True, help="File to write the final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the final answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose trace in a JSON-serialisable way
    verbose_payload = {
        "output": result.output,
        "messages": result.messages,  # may contain ChatMessage objects
        "tool_calls": getattr(result, "tool_calls", []),
    }
    _json_dumps_safe(verbose_payload, Path(args.output_verbose))


if __name__ == "__main__":
    main()