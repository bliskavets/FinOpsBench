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
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions coming from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_asset_classes as _list_asset_classes,
    list_calendar_years as _list_calendar_years,
    get_asset_class_id as _get_asset_class_id,
    get_year_id as _get_year_id,
    get_yearly_amount as _get_yearly_amount,
    conservative_average as _conservative_average,
    # Distractor helpers
    list_top_level_categories as _list_top_level_categories,
    get_quarterly_amount as _get_quarterly_amount,
    random_motivational_finance_quote as _random_quote,
)

###############################################################################
#                                Tool wrappers                               #
###############################################################################

@_make_tool
def list_asset_classes(top_level_category: Optional[str] = None) -> List[str]:
    """Return the asset-class names present in the database.

    Args:
        top_level_category: Optional high-level filter such as "alternative",
            "liquidity", etc.  If provided, only asset classes that belong to
            this broader category are returned.

    Returns:
        A sorted list of asset-class names.
    """
    return _list_asset_classes(top_level_category)


@_make_tool
def list_calendar_years() -> List[int]:
    """Return all calendar years for which any data exists in the database.

    Returns:
        A sorted list of four-digit calendar years (e.g. 2015, 2016).
    """
    return _list_calendar_years()


@_make_tool
def get_asset_class_id(asset_name: str) -> int:
    """Translate a human-readable *asset class name* into its internal id.

    Args:
        asset_name: Exact (case-insensitive) name of the asset class, for
            example "alternative investments" or "equity".

    Returns:
        The surrogate key (integer) of the asset class inside the database.
    """
    return _get_asset_class_id(asset_name)


@_make_tool
def get_year_id(year: int) -> int:
    """Translate a calendar year into its internal identifier.

    Args:
        year: Four-digit calendar year such as 2017.

    Returns:
        The surrogate key (integer) of the year inside the database.
    """
    return _get_year_id(year)


@_make_tool
def get_yearly_amount(asset_class_id: int, year_id: int) -> float:
    """Retrieve the Assets-Under-Supervision value for a given asset/year pair.

    Args:
        asset_class_id: Internal id (from ``get_asset_class_id``) of the asset
            class.
        year_id: Internal id (from ``get_year_id``) of the calendar year.

    Returns:
        The AUS amount expressed in *billions* of U.S. dollars.
    """
    return _get_yearly_amount(asset_class_id, year_id)


@_make_tool
def conservative_average(values: List[float]) -> int:
    """Compute Goldman-style conservative average of a list of numbers.

    Args:
        values: A list of numeric values (floats or ints) expressed in
            billions.  Typically the yearly AUS figures to be averaged.

    Returns:
        An integer representing the conservatively rounded average: if the
        arithmetic mean is an exact integer, 1 is subtracted; otherwise the
        value is rounded to the nearest integer.
    """
    return _conservative_average(values)

# ------------------------------- Distractors -------------------------------

@_make_tool
def list_top_level_categories() -> List[str]:
    """Return broad asset categories (mostly irrelevant for the target task).

    Returns:
        A sorted list of strings such as ["alternative", "liquidity"].
    """
    return _list_top_level_categories()


@_make_tool
def get_quarterly_amount(asset_class_id: int, year: int, quarter: int) -> float:
    """Return quarterly AUS data — *not required* for the main question.

    Args:
        asset_class_id: Internal id of the asset class.
        year: Four-digit calendar year.
        quarter: Fiscal quarter (1, 2, 3 or 4).

    Returns:
        The quarterly AUS value in billions of dollars.
    """
    return _get_quarterly_amount(asset_class_id, year, quarter)


@_make_tool
def random_motivational_finance_quote() -> str:
    """Return a random motivational finance quote (pure distraction).

    Returns:
        A short inspirational quote about investing or finance.
    """
    return _random_quote()

###############################################################################
#                           Agent construction logic                          #
###############################################################################

def _build_agent(model_name: str,
                 api_key: Optional[str] = None,
                 api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate the ToolCallingAgent wired with every available tool.

    Args:
        model_name: Identifier of the chat-completion model (e.g. OpenAI
            "gpt-3.5-turbo-0613").
        api_key: API key for the model provider (if required).
        api_base: Optional custom base URL for the model provider.

    Returns:
        A configured ``ToolCallingAgent`` ready to be executed.
    """
    all_tools = [
        list_asset_classes,
        list_calendar_years,
        get_asset_class_id,
        get_year_id,
        get_yearly_amount,
        conservative_average,
        # Distractors
        list_top_level_categories,
        get_quarterly_amount,
        random_motivational_finance_quote,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
#                                   Main CLI                                  #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL for the model API")
    parser.add_argument("--output", required=True, help="Path where ONLY the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Path to JSON file storing reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and execute the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
