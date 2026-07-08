import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# External dependency provided by the evaluation infrastructure
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – ensured by evaluation infra
    raise ImportError(
        "The `smolagents` Python package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_cost_categories,
    get_category_cost_for_year,
    compute_percentage_change,
    compute_difference,
    list_acquisitions_after,
)

###############################################################################
#                               TOOL WRAPPERS                                 #
###############################################################################
# NOTE:  The smolagents library parses each tool's docstring to automatically  #
#        derive a JSON-schema representation of the function signature.       #
#        Therefore *every* argument must be documented in an Args: section     #
#        (and the return value in a Returns: section) or an exception will be  #
#        raised.                                                               #
###############################################################################

@make_tool
def list_available_cost_categories_tool() -> List[str]:
    """Return the names of all cost-category buckets stored in the finance database.

    Returns:
        A list with one string per cost category (sorted alphabetically).
    """
    return list_available_cost_categories()


@make_tool
def get_category_cost_for_year_tool(category_name: str, fiscal_year: int) -> float:
    """Return the *nominal* cost amount for the requested category and year.

    Args:
        category_name: The exact name of the cost category (e.g., "data center cost").
        fiscal_year:   Four-digit fiscal year (e.g., 2013).

    Returns:
        The cost value as a floating-point number.  Raises a ValueError if the
        combination of category and year does not exist in the database.
    """
    value = get_category_cost_for_year(category_name, fiscal_year)
    if value is None:
        raise ValueError(
            f"No cost data available for category '{category_name}' in year {fiscal_year}."
        )
    return value


@make_tool
def compute_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The more recent numeric value.
        old_value: The prior numeric value.

    Returns:
        Percentage change expressed in *percentage points* (e.g., 10.0 means 10 %).
    """
    return compute_percentage_change(new_value, old_value)


@make_tool
def compute_difference_tool(value_a: float, value_b: float) -> float:
    """Subtract *value_b* from *value_a* and return the result.

    Args:
        value_a: Minuend.
        value_b: Subtrahend.

    Returns:
        Arithmetic difference (value_a − value_b).
    """
    return compute_difference(value_a, value_b)


# A distractor tool – *not* needed for the optimal reasoning path -------------
@make_tool
def list_acquisitions_after_tool(year: int) -> List[Dict[str, Any]]:
    """Return company acquisitions that closed *after* the specified year.

    Args:
        year: Only acquisitions strictly later than this year are returned.

    Returns:
        A list of dictionaries with the keys ``target_name``, ``acquisition_year``
        and ``cost_million``.  This information is irrelevant to the main
        subscription-cost question and serves purely as background noise.
    """
    rows = list_acquisitions_after(year)
    return [
        {"target_name": r[0], "acquisition_year": r[1], "cost_million": r[2]} for r in rows
    ]

###############################################################################
#                             AGENT FACTORY                                   #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to the defined tools.

    Args:
        model_name: Name of the chat model to use (defaults to OpenAI's 0613 flavour).
        api_key:    API key for the model provider (if required).
        api_base:   Custom API base URL (optional).

    Returns:
        A configured ToolCallingAgent ready to execute the reasoning task.
    """

    tools = [
        list_available_cost_categories_tool,
        get_category_cost_for_year_tool,
        compute_percentage_change_tool,
        compute_difference_tool,
        list_acquisitions_after_tool,  # deliberate distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                         SERIALISATION HELPERS                               #
###############################################################################

def _messages_to_jsonable(messages: List[Any]) -> List[Dict[str, Any]]:
    """Convert `smolagents` ChatMessage objects to plain dicts for JSON serialisation."""
    cleaned: List[Dict[str, Any]] = []
    for msg in messages:
        cleaned.append(
            {
                "role": getattr(msg, "role", None),
                "content": getattr(msg, "content", str(msg)),
                "name": getattr(msg, "name", None),
            }
        )
    return cleaned

###############################################################################
#                                CLI ENTRY                                    #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the tool-augmented LLM agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file storing the agent's reasoning trace and tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt ---------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent ----------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs ------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": _messages_to_jsonable(run_result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
