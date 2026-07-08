import argparse
import json
from pathlib import Path
from typing import List, Optional, Any

# ---------------------------------------------------------------------------
# smolagents (LLM + agent orchestration)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business logic implemented in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_single_year_labels_between as _list_single_year_labels_between,
    map_year_label_to_id as _map_year_label_to_id,
    get_category_id as _get_category_id,
    get_lease_obligation_amount as _get_lease_obligation_amount,
    compute_range as _compute_range,
    # optional / distractor helpers
    list_all_categories as _list_all_categories,
    get_sublease_income_amount as _get_sublease_income_amount,
    random_guarantee_amount as _random_guarantee_amount,
)

###############################################################################
#                                TOOL WRAPPERS                               #
###############################################################################
# We expose each underlying Python function to the LLM by decorating it with
# @tool.  The **docstrings must explicitly document every parameter** so that
# smolagents can auto-generate the JSON schema required for function calling.
###############################################################################


@_make_tool
def list_single_year_labels_between(start_year: int, end_year: int) -> List[str]:
    """Return 4-digit fiscal-year labels that fall inside the inclusive range.

    Args:
        start_year: Earliest fiscal year (e.g. 2008).
        end_year:   Latest fiscal year (e.g. 2012).

    Returns:
        A list of year labels (strings) sorted in ascending order.  Labels that
        are not exactly 4 digits (for example, "2013 and thereafter") are
        excluded.
    """
    return _list_single_year_labels_between(start_year, end_year)


@_make_tool
def map_year_label_to_id(label: str) -> int:
    """Convert a fiscal-year *label* into its internal database identifier.

    Args:
        label: Fiscal-year label (e.g. "2010").

    Returns:
        The integer *id* used internally to reference that fiscal year.
    """
    return _map_year_label_to_id(label)


@_make_tool
def get_category_id(category_name: str) -> int:
    """Retrieve the internal identifier for a lease category.

    Args:
        category_name: Human-readable category name (e.g. "office").

    Returns:
        Integer ID of the category in the database.
    """
    return _get_category_id(category_name)


@_make_tool
def get_lease_obligation_amount(
    fiscal_year_id: int, category_id: int, obligation_type: str
) -> float:
    """Fetch the numeric amount for a lease obligation.

    Args:
        fiscal_year_id: The internal *id* of the fiscal year (see
            ``map_year_label_to_id``).
        category_id:    The internal *id* of the lease category (see
            ``get_category_id``).
        obligation_type: The type of obligation requested – common values are
            "rent", "sublease_income", or "maintenance".

    Returns:
        The obligation amount as a floating-point number.
    """
    return _get_lease_obligation_amount(fiscal_year_id, category_id, obligation_type)


@_make_tool
def compute_range(values: List[float]) -> float:
    """Compute *max(values) − min(values)*.

    Args:
        values: List of numeric values.

    Returns:
        The mathematical range of the supplied values.
    """
    return _compute_range(values)

# ---------------------------------------------------------------------------
# Optional / distraction tools (not required for the optimal plan)
# ---------------------------------------------------------------------------


@_make_tool
def list_all_categories() -> List[str]:
    """List every lease category name present in the database.

    Returns:
        A list of category names.
    """
    return _list_all_categories()


@_make_tool
def get_sublease_income_amount(fiscal_year_id: int, category_id: int) -> float:
    """Retrieve the *sub-lease income* amount (can be negative).

    Args:
        fiscal_year_id: Internal fiscal-year ID.
        category_id:    Internal category ID.

    Returns:
        Sub-lease income amount for the specified combination.
    """
    return _get_sublease_income_amount(fiscal_year_id, category_id)


@_make_tool
def random_guarantee_amount(year_label: str, subsidiary: str) -> float:
    """Return a guarantee amount for a subsidiary in a given year (decoy).

    Args:
        year_label: 4-digit fiscal-year label.
        subsidiary: Name of the subsidiary.

    Returns:
        A floating-point guarantee amount.  This information is unrelated to
        the primary question and exists only to add noise.
    """
    return _random_guarantee_amount(year_label, subsidiary)


###############################################################################
#                               AGENT FACTORY                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a ``ToolCallingAgent`` wired to all available tools.

    Args:
        model_name: Name of the OpenAI chat model to employ.
        api_key:    OpenAI API key (if required in the execution environment).
        api_base:   Alternative base URL for the OpenAI-compatible endpoint.

    Returns:
        A configured ``ToolCallingAgent`` instance ready for inference.
    """

    tool_objects = [
        list_single_year_labels_between,
        map_year_label_to_id,
        get_category_id,
        get_lease_obligation_amount,
        compute_range,
        # distractors
        list_all_categories,
        get_sublease_income_amount,
        random_guarantee_amount,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                   CLI                                      #
###############################################################################

def main() -> None:
    """Entry-point executed by the evaluation framework."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system-prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="File where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that will contain the agent's reasoning & tool-call history",
    )
    parser.add_argument(
        "--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name to use"
    )
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(result.output.strip())

    # 4️⃣  Persist verbose reasoning / tool-call transcript
    verbose_payload: dict[str, Any] = {
        "answer": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
