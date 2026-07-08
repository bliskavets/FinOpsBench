import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "    pip install smolagents\n"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions implemented in our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_award_categories,
    get_vested_fair_value,
    add_numbers,
)

###############################################################################
# smolagents – wrappers that expose the low-level Python functions as tools   #
###############################################################################


@_make_tool
def list_award_categories_tool(with_description: bool = False) -> List:
    """Return the list of award category identifiers that exist in the DB.

    Args:
        with_description (bool, optional): If ``True`` the returned list
            contains dictionaries with both the *name* and a human-readable
            *description* for every award category.  Defaults to ``False``.

    Returns
    -------
    list
        Either a list of strings (category identifiers) or – if
        *with_description* is ``True`` – a list of dictionaries with keys
        ``name`` and ``description``.
    """

    return list_award_categories(with_description)


@_make_tool
def get_vested_fair_value_tool(category_name: str, year: int) -> float:
    """Return the total fair value that **vested** in a given year.

    Args:
        category_name (str): A category identifier obtained from
            :pyfunc:`list_award_categories_tool` (e.g. ``"restricted_stock"``).
        year (int): Calendar year of interest (e.g. ``2013``).

    Returns
    -------
    float
        Total fair value (in USD *millions*) that vested for *category_name*
        during *year*.
    """

    return get_vested_fair_value(category_name, year)


@_make_tool
def add_numbers_tool(a: float, b: float) -> float:
    """Return *a + b* (simple arithmetic helper).

    Args:
        a (float): First addend.
        b (float): Second addend.

    Returns
    -------
    float
        The arithmetic sum *a + b*.
    """

    return add_numbers(a, b)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent wired to the three tools above
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a :class:`smolagents.ToolCallingAgent` with our finance tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=[
            list_award_categories_tool,
            get_vested_fair_value_tool,
            add_numbers_tool,
        ],
        model=model,
        max_steps=10,  # The optimal chain is ~6 tool calls, so 10 is generous.
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


###############################################################################
#                                CLI entry-point                             #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM agent given a system prompt file and persist the outputs."""

    parser = argparse.ArgumentParser(description="Invoke the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to dump full reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (e.g. gpt-4o)")
    parser.add_argument("--api_key", default=None, help="OpenAI (or compatible) API key")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the API")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build the agent & obtain an answer
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # result is a smolagents.RunResult (has .output & .messages)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist answer and verbose trace
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [str(m) for m in result.messages],  # ensure JSON-serialisable
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
