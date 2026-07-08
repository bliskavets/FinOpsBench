import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# 3rd-party – lightweight agent framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – ensured in the eval env
    raise ImportError(
        "The 'smolagents' package is required but missing. Install it with\n"
        "    pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific primitives (wrap the helpers from *tools_augmented.py*)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_year_id,
    get_category_id,
    get_excluded_shares_million,
    compute_absolute_difference,
    list_all_years,
    list_categories,
    sample_random_exclusion_note,
    get_exclusion_record,
)

###############################################################################
# Tool wrappers – every function below **must** have Google-style docstrings  #
# describing all parameters so that *smolagents* can auto-generate JSON schema #
###############################################################################


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Return the internal database identifier for a calendar *year*.

    Args:
        year: The calendar year to translate (e.g. ``2016``).

    Returns:
        The surrogate integer primary-key used inside the database that
        represents the supplied *year*.
    """
    return get_year_id(year)


@_make_tool
def get_category_id_tool(category_name: str) -> int:
    """Translate a share *category* name to its internal identifier.

    Args:
        category_name: Human-readable share category such as ``"Restricted"``.

    Returns:
        The integer primary-key for the given *category_name* in the database.
    """
    return get_category_id(category_name)


@_make_tool
def get_excluded_shares_million_tool(year_id: int, category_id: int) -> float:
    """Look up the number of excluded shares for a year/category pair.

    Args:
        year_id: Surrogate identifier from the ``fiscal_years`` table.
        category_id: Surrogate identifier from the ``share_categories`` table.

    Returns:
        The number of excluded shares (in *millions*) recorded for the given
        (*year_id*, *category_id*) tuple.
    """
    return get_excluded_shares_million(year_id, category_id)


@_make_tool
def compute_absolute_difference_tool(value_a: float, value_b: float) -> float:
    """Return the absolute difference between *value_a* and *value_b*.

    Args:
        value_a: First numeric operand.
        value_b: Second numeric operand.

    Returns:
        ``|value_a − value_b|`` rounded to one decimal place.
    """
    return compute_absolute_difference(value_a, value_b)


# ---------------------------------------------------------------------------
# Supplementary / distraction tools – not needed for the optimal solution
# ---------------------------------------------------------------------------


@_make_tool
def list_all_years_tool() -> List[int]:
    """List every fiscal year stored in the database.

    Returns:
        A list of years (ascending order) present in the *fiscal_years* table.
    """
    return list_all_years()


@_make_tool
def list_categories_tool() -> List[str]:
    """Return all share-category names found in the database.

    Returns:
        A list of share-category strings sorted alphabetically.
    """
    return list_categories()


@_make_tool
def sample_random_exclusion_note_tool() -> str:
    """Retrieve a random, purely informational *note* from the database.

    Returns:
        An arbitrary note string from the ``exclusions_meta`` table. The value
        is *not* relevant to the main question – it exists only to increase
        action-space size.
    """
    note = sample_random_exclusion_note()
    return note if note is not None else ""


@_make_tool
def get_exclusion_record_tool(year: int, category_name: str) -> Tuple[int, str, float]:
    """Convenience wrapper that bundles several primitive lookups.

    Args:
        year: Calendar year of interest (e.g. ``2015``).
        category_name: Share-category name (e.g. ``"Restricted"``).

    Returns:
        A 3-tuple ``(year, category_name, excluded_shares_million)`` if a
        matching record exists.  Raises a ``ValueError`` if the combination is
        missing in the database.
    """
    record = get_exclusion_record(year, category_name)
    if record is None:
        raise ValueError("No matching exclusion record found for the provided inputs.")
    return record


###############################################################################
# Helper – build the ToolCallingAgent wired with the above tools
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model to use (OpenAI-compatible).
        api_key: API key for the model provider.
        api_base: Optional custom base URL for the API endpoint.

    Returns:
        A configured ``ToolCallingAgent`` ready to process the system prompt.
    """

    tool_objs = [
        get_year_id_tool,
        get_category_id_tool,
        get_excluded_shares_million_tool,
        compute_absolute_difference_tool,
        list_all_years_tool,
        list_categories_tool,
        sample_random_exclusion_note_tool,
        get_exclusion_record_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,          # allow a reasonable chain-of-thought/tool calls
        verbosity_level=10,    # emit intermediate reasoning for debugging
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:
    """Run the agent on the provided prompt and persist the answer/results."""

    parser = argparse.ArgumentParser(description="Run the shares-variation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (OpenAI format)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ------------------------------------------------------------------
    # 2️⃣  Build and run agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)

    # The *smolagents* API may return either a plain string or an object with
    # ``.output`` / ``.messages`` attributes.  Handle both cases gracefully.
    if isinstance(result, str):
        final_answer = result
        verbose_payload = {"output": result, "messages": []}
    else:
        final_answer = getattr(result, "output", str(result))
        verbose_payload = {
            "output": final_answer,
            "messages": [str(m) for m in getattr(result, "messages", [])],
        }

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs for the grader
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer.strip())
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
