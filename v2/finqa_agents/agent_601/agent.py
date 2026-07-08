import argparse
import json
from pathlib import Path
from typing import Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents (available in the evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run this script. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level logic (our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_award_types,
    list_end_of_year_balances,
    filter_balances_by_award_type,
    compute_percentage_change,
)

###############################################################################
#  Wrap raw functions with @tool decorators so the LLM can call them          #
###############################################################################


@_make_tool
def list_award_types_tool() -> List[str]:  # type: ignore
    """Return the names of every award type stored in the database."""

    return list_award_types()


@_make_tool
def list_end_of_year_balances_tool(year: int) -> Dict[str, int]:  # type: ignore
    """Retrieve all end-of-year share balances for one fiscal year.

    Args:
        year: Fiscal year (e.g., 2013).

    Returns:
        A dictionary that maps *award-type name* → *balance in thousands*.
    """

    return list_end_of_year_balances(year)


@_make_tool
def filter_balances_by_award_type_tool(balances: Dict[str, int], award_type_name: str) -> int:  # type: ignore
    """Extract a single balance value from a balances dictionary.

    Args:
        balances: The mapping returned by ``list_end_of_year_balances_tool``.
        award_type_name: Exact award-type name whose balance you want.

    Returns:
        The balance (in thousands) corresponding to *award_type_name*.
    """

    return filter_balances_by_award_type(balances, award_type_name)


@_make_tool
def compute_percentage_change_tool(initial_value: int, final_value: int) -> str:  # type: ignore
    """Compute the percentage change between two numeric values.

    Args:
        initial_value: Starting value.
        final_value: Ending value.

    Returns:
        Percentage change formatted with one decimal place and a trailing "%".
    """

    return compute_percentage_change(initial_value, final_value)


###############################################################################
#  Helper factory to construct the ToolCallingAgent                          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our four tools."""

    tools = [
        list_award_types_tool,
        list_end_of_year_balances_tool,
        filter_balances_by_award_type_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
#  CLI entry-point                                                           #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the Snap-on financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI format)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL, if any")
    parser.add_argument("--output", required=True, help="Path to write the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to a JSON file containing the agent's reasoning & tool-call trace",
    )
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = run_result.output.strip()
    verbose_payload = {
        "output": final_answer,
        # For pydantic ≥2 the Message type has .model_dump()
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
