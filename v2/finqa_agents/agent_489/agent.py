import argparse
import json
from pathlib import Path
from typing import List, Tuple, Dict, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (https://github.com/moyix/smol-agents)
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.tools import tool as _make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' Python package is required but not installed.\n"
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from our augmented toolkit
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_year_id,
    list_reserve_types,
    get_reserve_type_id,
    get_reserve_amount_components,
    sum_amounts,
    # Two *distractor* helpers – not required for the optimal plan, but
    # intentionally exposed so the agent must decide what is useful.
    get_letters_of_credit_total,
    get_all_reserve_components_for_year,
)

###############################################################################
#                               Tool wrappers                                 #
###############################################################################
# The *smolagents* decorator converts each Python function into a JSON-schema
# callable tool.  The library’s docstring parser expects Google-style ``Args:``
# / ``Returns:`` sections with a blurb for every argument, otherwise it raises
# ``DocstringParsingException``.  Therefore each wrapper below follows the
# required format.
###############################################################################


@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return every fiscal year present in the finance database."""

    return list_fiscal_years()


@_make_tool
def get_year_id_tool(year: int) -> int:
    """Map a calendar fiscal year to its internal surrogate key.

    Args:
        year: Calendar year (e.g. ``2008``).

    Returns:
        The integer primary-key value from the *fiscal_years* table.
    """

    return get_year_id(year)


@_make_tool
def list_reserve_types_tool() -> List[str]:
    """List all reserve-type categories stored in the database."""

    return list_reserve_types()


@_make_tool
def get_reserve_type_id_tool(type_name: str) -> int:
    """Convert a textual reserve-type name into its internal identifier.

    Args:
        type_name: Exact reserve-type string (e.g. ``"unfunded_commitments"``).

    Returns:
        The surrogate key from the *reserve_types* table.
    """

    return get_reserve_type_id(type_name)


@_make_tool
def get_reserve_amount_components_tool(
    year_id: int, reserve_type_id: int
) -> List[Tuple[str, int]]:
    """Fetch all component amounts for the given *(year, reserve_type)* pair.

    Args:
        year_id: Surrogate key obtained via :pyfunc:`get_year_id_tool`.
        reserve_type_id: Surrogate key obtained via :pyfunc:`get_reserve_type_id_tool`.

    Returns:
        A list of tuples ``(component_name, amount_in_millions)``.
    """

    return get_reserve_amount_components(year_id, reserve_type_id)


@_make_tool
def sum_amounts_tool(amounts: List[int]) -> int:
    """Return the arithmetic sum of the supplied *amounts*.

    Args:
        amounts: Sequence of integers, each already expressed in *millions* of USD.

    Returns:
        The summed value as an integer.
    """

    return sum_amounts(amounts)


# ---------------------------------------------------------------------------
#                       Distractor / non-essential tools
# ---------------------------------------------------------------------------
@_make_tool
def get_letters_of_credit_total_tool(year: int) -> int:
    """Return the reserve amount related to *letters of credit* for *year*.

    This tool is deliberately included as a distraction – it is **not** needed
    for the optimal solution but increases the search space.

    Args:
        year: Calendar year (e.g. ``2008``).

    Returns:
        Reserve value in millions of USD (may be zero if no data exists).
    """

    return get_letters_of_credit_total(year)


@_make_tool
def get_all_reserve_components_for_year_tool(
    year: int,
) -> Dict[str, List[Tuple[str, int]]]:
    """Return a mapping ``reserve_type -> [(component, amount_millions), …]``.

    An information-dense tool that is mostly noise but can be helpful for wide
    exploratory strategies.

    Args:
        year: Calendar year.

    Returns:
        A dictionary keyed by reserve-type name with lists of component tuples.
    """

    return get_all_reserve_components_for_year(year)


###############################################################################
#                         Helper – build the agent                            #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to our finance tools."""

    tool_objects: List[Tool] = [
        list_fiscal_years_tool,
        get_year_id_tool,
        list_reserve_types_tool,
        get_reserve_type_id_tool,
        get_reserve_amount_components_tool,
        sum_amounts_tool,
        # Distractors
        get_letters_of_credit_total_tool,
        get_all_reserve_components_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
#                             CLI entry-point                                #
###############################################################################

def main() -> None:  # noqa: D401 – imperative entry-point
    """Run the LLM-powered agent and persist both the answer & verbose trace."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning & tool-call history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent: ToolCallingAgent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        # Each message object has *model_dump* in pydantic v2; fall back to str
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()