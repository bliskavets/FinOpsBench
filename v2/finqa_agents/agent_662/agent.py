import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple

# ---------------------------------------------------------------------------
# External dependencies (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – evaluation environment must have smolagents
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (augmented environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_category_ids,
    get_category_details,
    get_category_id_by_name,
    list_fiscal_years_for_category,
    get_capital_expenditure,
    calculate_percentage_decrease,
    list_projects,
    get_project_total_expenditures,
)

###############################################################################
#                           Thin wrappers for tools                          #
###############################################################################
# NOTE: smolagents inspects Python *type hints* to build the JSON schema that
#       enables tool calling.  Therefore **every** wrapper must include both
#       argument and *return* annotations.  Missing a return annotation will
#       raise `TypeHintParsingException` during agent initialisation.
###############################################################################


@_tool
def list_category_ids_tool(basis_type: Optional[str] = None) -> List[int]:
    """Return the IDs of all expenditure *categories* in the database.

    Args:
        basis_type: Optional filter (e.g., "GAAP" or "Non-GAAP"). When given,
            only categories that match the accounting basis are returned.

    Returns:
        A list of integer ``category_id`` values.  The list can be empty.
    """
    return list_category_ids(basis_type)


@_tool
def get_category_details_tool(category_id: int) -> Dict[str, str]:
    """Retrieve the ``name`` and ``basis_type`` for a category.

    Args:
        category_id: Numeric identifier of the category.

    Returns:
        Dict with keys ``name`` (str) and ``basis_type`` (str).
    """
    return get_category_details(category_id)


@_tool
def get_category_id_by_name_tool(name: str, basis_type: str) -> int:
    """Look up a category ID using its *name* and *basis_type*.

    Args:
        name: Case-insensitive category name.
        basis_type: Accounting basis (e.g., "GAAP").

    Returns:
        The integer ``category_id`` corresponding to the criteria.
    """
    return get_category_id_by_name(name, basis_type)


@_tool
def list_fiscal_years_for_category_tool(category_id: int) -> List[int]:
    """List all fiscal years that contain data for a given category.

    Args:
        category_id: ID of the expenditure category.

    Returns:
        Sorted list of fiscal-year integers.
    """
    return list_fiscal_years_for_category(category_id)


@_tool
def get_capital_expenditure_tool(category_id: int, fiscal_year: int) -> float:
    """Return the expenditure *amount* for a category in a specific year.

    Args:
        category_id: ID of the expenditure category.
        fiscal_year: Fiscal year (e.g., 2016).

    Returns:
        Amount in millions of USD.
    """
    return get_capital_expenditure(category_id, fiscal_year)


@_tool
def calculate_percentage_decrease_tool(previous_value: float, current_value: float) -> float:
    """Compute the percentage decrease from *previous* to *current* value.

    Args:
        previous_value: Earlier numeric value (denominator).
        current_value: Later numeric value.

    Returns:
        Percentage decrease rounded to two decimals.
    """
    return calculate_percentage_decrease(previous_value, current_value)


# --------------------------- Distractor tools ------------------------------ #
@_tool
def list_projects_tool() -> List[Tuple[int, str]]:
    """Return a list of projects in the database (distractor information).

    Returns:
        List of tuples ``(project_id, project_name)``.
    """
    return list_projects()


@_tool
def get_project_total_expenditures_tool(project_id: int) -> float:
    """Return total spending recorded for a project (distractor information).

    Args:
        project_id: Identifier of the project.

    Returns:
        Total amount in millions of USD.
    """
    return get_project_total_expenditures(project_id)

###############################################################################
#                               Agent builder                                #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a *ToolCallingAgent* wired with our wrappers."""

    tools = [
        list_category_ids_tool,
        get_category_details_tool,
        get_category_id_by_name_tool,
        list_fiscal_years_for_category_tool,
        get_capital_expenditure_tool,
        calculate_percentage_decrease_tool,
        list_projects_tool,                   # distractor
        get_project_total_expenditures_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,          # guardrail against infinite loops
        verbosity_level=10,    # include reasoning in `run` result
        return_full_result=True,
    )

###############################################################################
#                                   main                                     #
###############################################################################

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and persist the outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-completion model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning trace")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & run the agent
    # ------------------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = str(run_result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()