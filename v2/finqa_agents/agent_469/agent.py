import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# smolagents imports ---------------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The `smolagents` package is required for `agent.py` but is not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – we merely wrap the functions defined in
# `tools_augmented.py` so that `smolagents` can expose them to an LLM.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years as _list_available_years,
    get_movements_for_year as _get_movements_for_year,
    filter_movements_by_type as _filter_movements_by_type,
    calculate_absolute_change as _calculate_absolute_change,
    calculate_percentage_change as _calculate_percentage_change,
    list_product_lines as _list_product_lines,
    get_total_claims_for_product_line_year as _get_total_claims_for_product_line_year,
    count_unresolved_claims as _count_unresolved_claims,
)

###############################################################################
# Tool wrappers — every public helper from `tools_augmented` is wrapped by the
# `@tool` decorator **with a fully-featured Google-style docstring** so that
# `smolagents` can auto-generate the JSON schema.
###############################################################################

@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the synthetic database.

    Returns:
        List[int]: A list of fiscal years sorted in ascending order.
    """
    return _list_available_years()


@_make_tool
def get_movements_for_year_tool(year: int) -> List[Dict]:
    """Retrieve the detailed warranty-reserve movements for a given year.

    Args:
        year (int): The fiscal year whose movements you would like to inspect.

    Returns:
        List[Dict]: A list of dictionaries, each containing the keys
            ``sequence``, ``movement_type`` and ``amount``.  The list is
            ordered by the *sequence* column so callers can replay the
            movements chronologically.
    """
    return _get_movements_for_year(year)


@_make_tool
def filter_movements_by_type_tool(movements: List[Dict], movement_type: str) -> List[float]:
    """Filter a movement list so that only amounts of the desired type remain.

    Args:
        movements (List[Dict]): The movement list previously obtained via
            :pyfunc:`get_movements_for_year_tool`.
        movement_type (str): The type you are interested in, e.g.
            ``"balance_end"`` or ``"warranty_expense"``.

    Returns:
        List[float]: The *amount* values (as floats) corresponding to the
        requested movement type.  The list can be empty if the type is absent
        from *movements*.
    """
    return _filter_movements_by_type(movements, movement_type)


@_make_tool
def calculate_absolute_change_tool(old_value: float, new_value: float) -> float:
    """Calculate the arithmetic difference *new_value − old_value*.

    Args:
        old_value (float): The starting value.
        new_value (float): The value at the end of the period.

    Returns:
        float: The absolute change (can be negative).
    """
    return _calculate_absolute_change(old_value, new_value)


@_make_tool
def calculate_percentage_change_tool(old_value: float, new_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): The starting value.
        new_value (float): The value at the end of the period.

    Returns:
        float: Percentage change expressed as a plain number – e.g. 42.0 means
        42 %.
    """
    return _calculate_percentage_change(old_value, new_value)

###############################################################################
# Supplementary / distraction tools – not required for solving the main task
###############################################################################

@_make_tool
def list_product_lines_tool() -> List[str]:
    """Return the names of all product lines available in the database.

    Returns:
        List[str]: Product-line names sorted alphabetically.
    """
    return _list_product_lines()


@_make_tool
def get_total_claims_for_product_line_year_tool(product_line: str, year: int) -> Optional[float]:
    """Return the total warranty-claim amount for a product line & year.

    Args:
        product_line (str): The product-line name as returned by
            :pyfunc:`list_product_lines_tool`.
        year (int): Fiscal year of interest.

    Returns:
        Optional[float]: The aggregate claim amount (USD) or ``None`` if no
        claims are recorded for the given combination.
    """
    return _get_total_claims_for_product_line_year(product_line, year)


@_make_tool
def count_unresolved_claims_tool(year: int) -> int:
    """Count how many warranty claims remain unresolved for *year*.

    Args:
        year (int): Fiscal year you would like to inspect.

    Returns:
        int: Number of unresolved warranty claims.
    """
    return _count_unresolved_claims(year)


# ---------------------------------------------------------------------------
# Helper to build the smolagents *ToolCallingAgent*
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct and return a `ToolCallingAgent` wired to our toolset.

    Args:
        model_name (str): Chat-model identifier, e.g. ``"gpt-3.5-turbo-0613"``.
        api_key (Optional[str]): API key if required by the backend.
        api_base (Optional[str]): Alternate base URL for compatible providers.

    Returns:
        ToolCallingAgent: A ready-to-use agent instance.
    """
    tool_registry = [
        list_available_years_tool,
        get_movements_for_year_tool,
        filter_movements_by_type_tool,
        calculate_absolute_change_tool,
        calculate_percentage_change_tool,
        list_product_lines_tool,
        get_total_claims_for_product_line_year_tool,
        count_unresolved_claims_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry point – adheres to the interface required by the evaluation
# harness described in the task specification.
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the tool-calling agent on the provided system prompt."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model backend")
    parser.add_argument("--api_base", default=None, help="Alternate base URL for the model backend")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning and tool-call trace will be stored",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent -------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # The verbose file will contain the final answer **and** the message trace
    verbose_payload = {
        "final_answer": final_answer,
        "messages": [
            m.to_openai_dict() if hasattr(m, "to_openai_dict") else str(m)
            for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()