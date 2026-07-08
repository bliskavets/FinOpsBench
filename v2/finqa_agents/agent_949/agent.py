import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional, Any

# ---------------------------------------------------------------------------
# External dependency – provided by the evaluation environment               
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package must be installed to run this agent.\n"
        "Install it via:\n    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset                  
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – deferred import after dependency check
    list_numeric_year_labels_between as _list_numeric_year_labels_between,
    list_all_category_names as _list_all_category_names,
    get_category_identifier as _get_category_identifier,
    get_obligation_amount as _get_obligation_amount,
    compute_range as _compute_range,
    get_all_obligations_for_year as _get_all_obligations_for_year,
    average_obligation_between as _average_obligation_between,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################
# NOTE: smolagents builds the JSON schema for function calling from the       #
#       function signature *and* its docstring. Each parameter therefore      #
#       needs a description inside the docstring.                             #
###############################################################################


@_make_tool
def list_numeric_year_labels_between(start_year: int, end_year: int) -> List[str]:
    """Return numeric year labels within a closed interval.

    Args:
        start_year: The first year in the interval (e.g. 2018).
        end_year:   The last  year in the interval (e.g. 2020).

    Returns:
        Sorted list of year label strings s.t. start_year ≤ label ≤ end_year.
    """
    return _list_numeric_year_labels_between(start_year, end_year)


@_make_tool
def list_all_category_names() -> List[str]:
    """List every obligation category stored in the database.

    Returns:
        List of category names, e.g. ["debt_maturity", "lease_obligations", …].
    """
    return _list_all_category_names()


@_make_tool
def get_category_identifier(category_name: str) -> int:
    """Translate a human-readable category name to its internal identifier.

    Args:
        category_name: Name returned by ``list_all_category_names``.

    Returns:
        Integer category_id usable with other tools.
    """
    return _get_category_identifier(category_name)


@_make_tool
def get_obligation_amount(year_label: str, category_id: int) -> int:
    """Fetch the obligation amount (in millions) for a given year & category.

    Args:
        year_label:  Year label such as "2019" or "thereafter".
        category_id: Identifier returned by ``get_category_identifier``.

    Returns:
        Amount in millions of USD.
    """
    return _get_obligation_amount(year_label, category_id)


@_make_tool
def compute_range(values: List[int]) -> int:
    """Compute the mathematical range (max − min) of a list of integers.

    Args:
        values: Non-empty list of integers.

    Returns:
        Difference between maximum and minimum value.
    """
    return _compute_range(values)


# ---------------- Optional / decoy helpers ----------------------------------


@_make_tool
def get_all_obligations_for_year(year_label: str) -> Dict[str, int]:
    """Return mapping {category_name: amount} for every obligation in a year.

    Args:
        year_label: Year label to inspect (e.g. "2018").

    Returns:
        Dictionary of amounts (millions) by category name.
    """
    return _get_all_obligations_for_year(year_label)


@_make_tool
def average_obligation_between(year_label_start: str, year_label_end: str, category_id: int) -> float:
    """Average obligation value for a category across an interval of years.

    Args:
        year_label_start: First year label in interval (inclusive).
        year_label_end:   Last year label in interval (inclusive).
        category_id:      Identifier from ``get_category_identifier``.

    Returns:
        Average obligation amount (millions). May return 0.0 if no data.
    """
    return _average_obligation_between(year_label_start, year_label_end, category_id)

###############################################################################
#                        Agent-construction helper                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the public tool wrappers.

    Args:
        model_name: Chat-model identifier (default: OpenAI gpt-3.5-turbo-0613).
        api_key:    API key for the provider.
        api_base:   Optional custom base URL for API endpoint.

    Returns:
        Configured ``ToolCallingAgent`` instance ready to run.
    """
    public_tools = [
        list_numeric_year_labels_between,
        list_all_category_names,
        get_category_identifier,
        get_obligation_amount,
        compute_range,
        get_all_obligations_for_year,
        average_obligation_between,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=public_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                 Utilities                                   #
###############################################################################

def _serialise_run_result(run_result: Any) -> Dict[str, Any]:
    """Convert *run_result* into a JSON-serialisable dict (best-effort)."""

    output_str = getattr(run_result, "output", str(run_result))
    messages = getattr(run_result, "messages", [])

    # Convert each message to simple string representation to avoid non-serialisable
    # objects (e.g., enums, nested dataclasses).
    serialised_messages = [str(m) for m in messages]

    return {"output": output_str, "messages": serialised_messages}

###############################################################################
#                                    CLI                                      #
###############################################################################

def main() -> None:
    """Command-line entry point to run the agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analytics agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning / tool-call history")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name passed to smolagents")
    parser.add_argument("--api_key", default=None, help="API key for the chosen model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run the agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    run_result = agent.run(system_prompt)
    final_answer: str = getattr(run_result, "output", str(run_result)).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    serialisable_result = _serialise_run_result(run_result)
    Path(args.output_verbose).write_text(json.dumps(serialisable_result, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
