import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# External dependency – must be available in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for this script. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_code,
    list_committed_amounts,
    list_expected_amounts,
    get_total_obligations,
    sum_amounts,
    calculate_percentage,
)

###############################################################################
# 🔧  Wrap each helper with @tool so the agent can call them dynamically
###############################################################################

@make_tool
def get_category_code_tool(category_name: str) -> str:
    """Return the 3-letter internal code for a contractual-obligation category.

    Args:
        category_name (str): The canonical category name, e.g. "purchase_obligations".

    Returns:
        str: The internal category code (e.g. "PUR").
    """
    return get_category_code(category_name)


@make_tool
def list_committed_amounts_tool(category_code: str, fiscal_year: int) -> List[Tuple[str, float]]:
    """List *committed* sub-category amounts for a category and fiscal year.

    Args:
        category_code (str): Three-letter internal category code (e.g. "PUR").
        fiscal_year (int): Fiscal year of interest (e.g. 2010).

    Returns:
        List[Tuple[str, float]]: Each tuple contains the sub-category name and the
        amount in millions of dollars.
    """
    return list_committed_amounts(category_code, fiscal_year)


@make_tool
def list_expected_amounts_tool(category_code: str, fiscal_year: int) -> List[Tuple[str, float]]:
    """List *expected* (non-committed) sub-category amounts – a distractor.

    Args:
        category_code (str): Three-letter internal category code.
        fiscal_year (int): Fiscal year to query.

    Returns:
        List[Tuple[str, float]]: Sub-category names with amounts (millions).
    """
    return list_expected_amounts(category_code, fiscal_year)


@make_tool
def get_total_obligations_tool(fiscal_year: int) -> float:
    """Return aggregate contractual obligations for the provided fiscal year.

    Args:
        fiscal_year (int): Fiscal year, e.g. 2010.

    Returns:
        float: Total aggregate contractual obligations (millions of USD).
    """
    return get_total_obligations(fiscal_year)


@make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of numeric values.

    Args:
        amounts (List[float]): A list of numbers to add.

    Returns:
        float: Sum of all elements in *amounts*.
    """
    return sum_amounts([float(x) for x in amounts])


@make_tool
def calculate_percentage_tool(numerator: float, denominator: float, round_to: int = 0) -> float:
    """Calculate a percentage and optionally round the result.

    Args:
        numerator (float): The numerator.
        denominator (float): The denominator (must be non-zero).
        round_to (int, optional): Number of decimal places to round to. Defaults to 0.

    Returns:
        float: The computed percentage after rounding.
    """
    return calculate_percentage(float(numerator), float(denominator), int(round_to))

###############################################################################
# 🤖  Build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate and return a *smolagents* ToolCallingAgent wired to our tools."""

    available_tools = [
        get_category_code_tool,
        list_committed_amounts_tool,
        list_expected_amounts_tool,  # intentional distractor
        get_total_obligations_tool,
        sum_amounts_tool,
        calculate_percentage_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=available_tools,
        model=model,
        max_steps=12,
        verbosity_level=2,
        return_full_result=True,
    )
    return agent

###############################################################################
# 🚀  CLI entry-point
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the contractual-obligations QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_payload = {
        "answer": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()