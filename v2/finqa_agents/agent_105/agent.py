import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required to run this script. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_core_reorganization_categories,
    list_all_available_categories,
    get_reorganization_amount,
    sum_amounts,
    compute_percentage,
)

###############################################################################
# Tool wrappers – exposed to the LLM
###############################################################################


@_make_tool
def list_core_reorganization_categories_tool() -> List[str]:
    """Return the canonical list of re-organisation line-item category keys.

    These five keys are the components management uses to compute total
    re-organisation costs (the agent will likely need to iterate over this list
    and query individual amounts).
    """
    return list_core_reorganization_categories()


@_make_tool
def list_all_available_categories_tool() -> List[str]:
    """Return *every* category key present in the database (includes distractors).

    This tool is **not required** for the optimal plan; it merely adds noise.
    """
    return list_all_available_categories()


@_make_tool
def get_reorganization_amount_tool(year: int, category_key: str) -> float:
    """Return the amount (in millions USD) for a given category in a given year.

    Args:
        year: Fiscal year (e.g., ``2013``).
        category_key: One of the keys returned by
            ``list_core_reorganization_categories_tool`` (e.g.,
            ``"labour_related_deemed_claim"``).

    Returns:
        The reported amount for *category_key* in *year*, expressed in millions
        of U.S. dollars.
    """
    return get_reorganization_amount(year, category_key)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        amounts: A list of numeric values (floats) to be summed.

    Returns:
        The total of all values in *amounts*.
    """
    return sum_amounts(amounts)


@_make_tool
def compute_percentage_tool(numerator: float, denominator: float, precision: int = 1) -> str:
    """Compute *numerator / denominator × 100* and format as a percentage.

    Args:
        numerator: The value that will appear in the numerator.
        denominator: The value that will appear in the denominator.
        precision: Number of decimal places to include in the formatted result
            (default: ``1``).

    Returns:
        A percentage string such as ``"65.3%"``.
    """
    return compute_percentage(numerator, denominator, precision=precision)


# All tool objects we will register with the agent
_TOOL_OBJECTS = [
    list_core_reorganization_categories_tool,
    list_all_available_categories_tool,  # distraction tool, still exposed
    get_reorganization_amount_tool,
    sum_amounts_tool,
    compute_percentage_tool,
]


# ---------------------------------------------------------------------------
# Helper to build the agent
# ---------------------------------------------------------------------------

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *smolagents* ``ToolCallingAgent`` wired to our tools."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=12,
        verbosity_level=0,  # set to >0 for local debugging
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save its answer."""

    parser = argparse.ArgumentParser(description="Run the re-organisation QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with the agent's full reasoning trail")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional if using an on-prem model)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure/OpenAI-compatible endpoints)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # ------------------------------------------------------------------
    # 2️⃣  Build agent & run
    # ------------------------------------------------------------------
    agent = build_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()