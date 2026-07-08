import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency (shipped in the evaluation image)                   
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – helpful runtime error
    raise ImportError(
        "The 'smolagents' package is required. Install it with\n" "   pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from *our* augmented toolset              
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_intangible_categories as _list_all_intangible_categories,
    get_category_id as _get_category_id,
    list_fiscal_years_for_category as _list_fiscal_years_for_category,
    get_latest_fiscal_year_for_category as _get_latest_fiscal_year_for_category,
    get_weighted_average_useful_life_for_category_and_year as _get_life_for_cat_year,
    compute_average as _compute_average,
    # Decoy helpers – not required by the optimal plan but exposed on purpose
    get_full_lifecycle_for_category as _get_full_lifecycle_for_category,
    get_number_of_categories as _get_number_of_categories,
)

###############################################################################
# 1️⃣  Wrap each Python function as a *smolagents* tool                       #
###############################################################################


@_make_tool
def list_all_intangible_categories_tool() -> List[str]:
    """Return the names of every intangible-asset category stored in the DB.

    Returns
    -------
    List[str]
        Sorted list with all category names.
    """

    return _list_all_intangible_categories()


@_make_tool
def get_category_id_tool(category_name: str) -> int:  # noqa: D401 – imperative mood fine here
    """Translate a category name into its internal identifier.

    Args:
        category_name: Exact (case-insensitive) name of the intangible-asset category.

    Returns
    -------
    int
        Numeric primary-key value for *category_name* in the database.
    """

    return _get_category_id(category_name)


@_make_tool
def list_fiscal_years_for_category_tool(category_name: str) -> List[int]:
    """List all fiscal years that have data for *category_name*.

    Args:
        category_name: Intangible-asset category whose fiscal-year list is required.

    Returns
    -------
    List[int]
        Ascending list of fiscal years with available data.
    """

    return _list_fiscal_years_for_category(category_name)


@_make_tool
def get_latest_fiscal_year_for_category_tool(category_name: str) -> int:
    """Return the most recent fiscal year for which data exist.

    Args:
        category_name: Intangible-asset category of interest.

    Returns
    -------
    int
        Latest fiscal year present in the database for *category_name*.
    """

    return _get_latest_fiscal_year_for_category(category_name)


@_make_tool
def get_weighted_average_useful_life_for_category_and_year_tool(
    category_name: str, fiscal_year: int
) -> float:
    """Fetch the weighted-average useful life (in years).

    Args:
        category_name: Intangible-asset category name.
        fiscal_year: Fiscal year for which the metric is requested.

    Returns
    -------
    float
        Weighted-average useful life expressed in years.
    """

    return _get_life_for_cat_year(category_name, fiscal_year)


@_make_tool
def compute_average_tool(values: List[float]) -> float:  # noqa: D401
    """Compute the arithmetic mean of *values*.

    Args:
        values: Non-empty list with numeric values.

    Returns
    -------
    float
        Arithmetic average of *values*.
    """

    return _compute_average(values)

# ---------------------------------------------------------------------------
# Decoy / distraction tools – included to raise task difficulty              
# ---------------------------------------------------------------------------


@_make_tool
def get_full_lifecycle_for_category_tool(category_name: str) -> List[Tuple[int, float]]:
    """Return the complete (year, life) history for *category_name*.

    Args:
        category_name: Intangible-asset category whose history is requested.

    Returns
    -------
    List[Tuple[int, float]]
        All (fiscal_year, weighted_average_useful_life) pairs sorted by year.
    """

    return _get_full_lifecycle_for_category(category_name)


@_make_tool
def get_number_of_categories_tool() -> int:
    """Return how many distinct intangible-asset categories exist in the DB.

    Returns
    -------
    int
        Number of unique categories in the database.
    """

    return _get_number_of_categories()

###############################################################################
# 2️⃣  Helper to instantiate a configured *ToolCallingAgent*                 #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to every tool defined above.

    Args:
        model_name: Chat-model identifier (e.g., ``gpt-3.5-turbo-0613``).
        api_key: API key for the model provider.
        api_base: Alternative base URL for the API (optional).

    Returns
    -------
    ToolCallingAgent
        Configured agent ready to run.
    """

    toolset = [
        list_all_intangible_categories_tool,
        get_category_id_tool,
        list_fiscal_years_for_category_tool,
        get_latest_fiscal_year_for_category_tool,
        get_weighted_average_useful_life_for_category_and_year_tool,
        compute_average_tool,
        # Decoys
        get_full_lifecycle_for_category_tool,
        get_number_of_categories_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=toolset,
        model=model,
        max_steps=10,
        verbosity_level=20,  # emit reasoning/tool-call traces
        return_full_result=True,
    )

###############################################################################
# 3️⃣  CLI entry-point                                                        #
###############################################################################

def _messages_to_jsonable(messages: List[Any]) -> List[Dict[str, Any]]:
    """Best-effort conversion of ChatMessages to JSON-serialisable dicts."""
    jsonable: List[Dict[str, Any]] = []
    for m in messages:
        role = getattr(m, "role", "?")
        content = getattr(m, "content", str(m))
        jsonable.append({"role": role, "content": content})
    return jsonable


def main() -> None:  # noqa: D401 – CLI entry-point
    parser = argparse.ArgumentParser(description="Run the intangible-assets QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="JSON file with detailed reasoning & tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (optional).")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional).")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # 1️⃣  Load system prompt
    # --------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # --------------------------------------------------------------
    # 2️⃣  Build & execute agent
    # --------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # The *smolagents* runner returns an object whose ``output`` attribute is
    # the assistant’s final message (string) and ``messages`` is the full chat
    # transcript (list of ChatMessages).
    final_answer: str = result.output.strip()

    # --------------------------------------------------------------
    # 3️⃣  Persist outputs (plain + verbose JSON)
    # --------------------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "answer": final_answer,
        "messages": _messages_to_jsonable(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
