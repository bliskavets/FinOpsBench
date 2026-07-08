import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents – must be present in the evaluation env.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py.  We *wrap* the needed
# callables with docstrings that satisfy smolagents (they demand an explicit
# return-type annotation and a Google-style docstring).
# ---------------------------------------------------------------------------
import tools_augmented as _t  # noqa: E402

###############################################################################
# Helper: wrap tool functions with compliant docstrings
###############################################################################


@_make_tool
def list_all_canonical_indices() -> List[str]:
    """Return every canonical index/stock name stored in the database.

    Returns:
        List[str]: A list of canonical names.
    """
    return _t.list_all_canonical_indices()


@_make_tool
def list_all_aliases() -> List[str]:
    """Return every known alias or ticker that maps to a canonical index/stock.

    Returns:
        List[str]: A list of alias strings.
    """
    return _t.list_all_aliases()


@_make_tool
def resolve_alias(alias: str) -> str:
    """Resolve *alias* to its canonical index/stock name.

    Args:
        alias (str): Ticker or shorthand (case-insensitive).

    Returns:
        str: Canonical index/stock name corresponding to *alias*.
    """
    return _t.resolve_alias(alias)


@_make_tool
def list_years_for_index(index_name: str) -> List[int]:
    """List fiscal years for which cumulative-return data exist.

    Args:
        index_name (str): Canonical name or alias.

    Returns:
        List[int]: Sorted list of years.
    """
    return _t.list_years_for_index(index_name)


@_make_tool
def list_indices_by_category(category: str) -> List[str]:
    """Return canonical indices belonging to a given category.

    Args:
        category (str): Category such as "equity" or "broad_index".

    Returns:
        List[str]: Canonical names in that category.
    """
    return _t.list_indices_by_category(category)


@_make_tool
def get_average_impact_score(year: int) -> float:
    """Distractor: average macro-event impact_score for *year*.

    Args:
        year (int): Calendar year.

    Returns:
        float: Average impact score.
    """
    return _t.get_average_impact_score(year)


@_make_tool
def get_cumulative_return(index_name: str, year: int) -> float:
    """Retrieve cumulative total return for *index_name* in *year*.

    Args:
        index_name (str): Canonical name or alias.
        year (int): Fiscal year (e.g. 2015).

    Returns:
        float: Cumulative total return value.
    """
    return _t.get_cumulative_return(index_name, year)


@_make_tool
def compute_difference_between_indices(index_a: str, index_b: str, year: int) -> float:
    """Return (index_a – index_b) cumulative return for *year*.

    Args:
        index_a (str): First index (canonical or alias).
        index_b (str): Second index (canonical or alias).
        year (int): Fiscal year.

    Returns:
        float: Numeric difference.
    """
    return _t.compute_difference_between_indices(index_a, index_b, year)


@_make_tool
def list_economic_events_between(start_date: str, end_date: str) -> List[Dict]:
    """Distractor: list macro-economic events between two ISO dates.

    Args:
        start_date (str): Start date in YYYY-MM-DD format.
        end_date (str): End date in YYYY-MM-DD format.

    Returns:
        List[Dict]: Each dict contains keys `event_date`, `description`, `impact_score`.
    """
    return _t.list_economic_events_between(start_date, end_date)

###############################################################################
# Collect tool objects in a list (their *callable* references)
###############################################################################

_TOOL_OBJECTS = [
    list_all_canonical_indices,
    list_all_aliases,
    resolve_alias,
    list_years_for_index,
    get_cumulative_return,
    list_indices_by_category,
    compute_difference_between_indices,
    list_economic_events_between,
    get_average_impact_score,
]

###############################################################################
# Agent factory
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=_TOOL_OBJECTS, model=model, max_steps=12, return_full_result=True)

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the tool-calling agent and save both the final answer and transcript."""
    parser = argparse.ArgumentParser(description="Execute the finance-QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will store the full reasoning / tool-call transcript",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model name for OpenAI-compatible API")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (optional)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    sys_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(sys_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    transcript = {
        "answer": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(transcript, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()