import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports (available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script. Install it with\n"
        "    pip install smolagents\n"
        "before running."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_loc_categories,
    get_years_for_category,
    get_loc_secured_percentage,
    calculate_average,
    # Distractors -----------------------------------------------------------
    get_commitment_types,
    get_commitment_amount,
)

###############################################################################
# 1️⃣  Wrap each helper with @tool                                             #
###############################################################################


@_make_tool
def list_loc_categories_tool() -> List[str]:
    """Return all Letter-of-Credit (LOC) category names held in the DB.

    Returns:
        List[str]: Alphabetically-sorted LOC category names.
    """
    return list_loc_categories()


@_make_tool
def get_years_for_category_tool(category_name: str, ascending: bool = False) -> List[int]:
    """List fiscal years for which a given LOC *category* has security data.

    Args:
        category_name (str): Exact LOC category name (e.g. "standby").
        ascending (bool, optional): If True years are oldest→newest. Defaults to False.

    Returns:
        List[int]: Years for which data exists, ordered by *ascending* flag.
    """
    return get_years_for_category(category_name, ascending=ascending)


@_make_tool
def get_loc_secured_percentage_tool(category_name: str, year: int) -> int:
    """Fetch the percentage of a LOC *category* that was secured in *year*.

    Args:
        category_name (str): LOC category name.
        year (int): Fiscal year (e.g. 2008).

    Returns:
        int: Percentage value (e.g. 66 for 66 %).
    """
    return get_loc_secured_percentage(category_name, year)


@_make_tool
def calculate_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers (List[float]): Numeric values.

    Returns:
        float: Arithmetic mean.
    """
    return calculate_average(numbers)

###############################################################################
# Distractor tools – not required for the optimal plan                         #
###############################################################################


@_make_tool
def get_commitment_types_tool() -> List[str]:
    """Return the different commitment types contained in the database.

    Returns:
        List[str]: Commitment type names.
    """
    return get_commitment_types()


@_make_tool
def get_commitment_amount_tool(year: int, commitment_type_name: str) -> float:
    """Return the commitment amount (in millions) for a type and year.

    Args:
        year (int): Fiscal year.
        commitment_type_name (str): Commitment type label.

    Returns:
        float: Dollar amount in millions.
    """
    return get_commitment_amount(year, commitment_type_name)

###############################################################################
# 2️⃣  Helper to construct the LLM agent                                       #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to the wrapped tools.

    Args:
        model_name: OpenAI chat model identifier.
        api_key: API key for the provider.
        api_base: Alternative base URL (optional).

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_objs = [
        # Core tools
        list_loc_categories_tool,
        get_years_for_category_tool,
        get_loc_secured_percentage_tool,
        calculate_average_tool,
        # Distractors
        get_commitment_types_tool,
        get_commitment_amount_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Command-line interface                                                  #
###############################################################################

def _serialise_messages(messages):
    """Convert ChatMessage objects into JSON-serialisable structures."""
    serialised = []
    for m in messages:
        try:
            serialised.append(m.model_dump())  # pydantic v2 style
        except AttributeError:
            # Fallback to dict or str
            serialised.append(getattr(m, "__dict__", str(m)))
    return serialised


def main() -> None:  # noqa: D401 – CLI entry-point
    """Run the LLM agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance-QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's FINAL answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trail")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # ------------------ Read system prompt ------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # ------------------ Build & run agent ------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # ------------------ Persist results --------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": _serialise_messages(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
