import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# smolagents imports – available in the evaluation environment
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – will exist in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in our environment)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    list_entities_by_category,
    list_dates_for_entity,
    list_dates_in_year,
    get_metric_value,
    get_dividend_yield,
    get_latest_date_for_metric,
)

# ---------------------------------------------------------------------------
# Tool wrappers – every wrapper **must** have a Google-style docstring with
# properly documented arguments so that smolagents can derive a JSON schema.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return the names of **all** entities stored in the database.

    Returns:
        List[str]: Alphabetically sorted list of entity names (companies, indices, funds, etc.).
    """

    return list_all_entities()


@_make_tool
def list_entities_by_category_tool(category: str) -> List[str]:
    """Return entity names that belong to a specific *category*.

    Args:
        category (str): Category filter (case-insensitive), e.g. ``"Company"``, ``"Index"``.

    Returns:
        List[str]: Names of entities whose category matches ``category``.
    """

    return list_entities_by_category(category)


@_make_tool
def list_dates_for_entity_tool(entity_name: str, metric_code: str = "cumulative_return") -> List[str]:
    """List every date for which *metric_code* is available for *entity_name*.

    Args:
        entity_name (str): Target entity whose history should be inspected.
        metric_code (str, optional): Metric identifier (default ``"cumulative_return"``).

    Returns:
        List[str]: Chronologically ordered list of date strings.
    """

    return list_dates_for_entity(entity_name, metric_code=metric_code)


@_make_tool
def list_dates_in_year_tool(year: int) -> List[str]:
    """Return all stored dates that fall within calendar *year*.

    Args:
        year (int): Four-digit calendar year (e.g. ``2017``).

    Returns:
        List[str]: Date strings belonging to the requested year, ordered by month and day.
    """

    return list_dates_in_year(year)


@_make_tool
def get_metric_value_tool(entity_name: str, date_text: str, metric_code: str = "cumulative_return") -> float:
    """Fetch the numeric *value* of a metric for an entity on a given date.

    Args:
        entity_name (str): Name of the entity.
        date_text (str): Date identifier exactly as stored in the DB (e.g. ``"december 31 2017"``).
        metric_code (str, optional): Metric identifier (default ``"cumulative_return"``).

    Returns:
        float: The requested metric value.
    """

    return get_metric_value(entity_name, date_text, metric_code=metric_code)


@_make_tool
def get_dividend_yield_tool(entity_name: str, date_text: str) -> float:
    """Return *dividend yield* for the entity at the given date (primarily a distractor).

    Args:
        entity_name (str): Target entity.
        date_text (str): Date string as stored in the database.

    Returns:
        float: Dividend-yield percentage.
    """

    return get_dividend_yield(entity_name, date_text)


@_make_tool
def get_latest_date_for_metric_tool(entity_name: str, metric_code: str = "cumulative_return") -> str:
    """Return the latest date for which *metric_code* exists for *entity_name*.

    Args:
        entity_name (str): Name of the entity.
        metric_code (str, optional): Metric identifier (default ``"cumulative_return"``).

    Returns:
        str: Date string of the most recent record.
    """

    return get_latest_date_for_metric(entity_name, metric_code=metric_code)


# ---------------------------------------------------------------------------
# Helper for constructing the ToolCallingAgent wired with the above tools
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a *ToolCallingAgent* instance with all domain tools.

    Args:
        model_name (str, optional): Underlying chat-model ID.
        api_key (str, optional): API key for the LLM provider.
        api_base (str, optional): Custom base URL for OpenAI-compatible endpoints.

    Returns:
        ToolCallingAgent: Configured agent ready to receive the system prompt.
    """

    tools = [
        list_all_entities_tool,
        list_entities_by_category_tool,
        list_dates_for_entity_tool,
        list_dates_in_year_tool,
        get_metric_value_tool,
        get_dividend_yield_tool,
        get_latest_date_for_metric_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point (used by the evaluation harness)
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the TSR-difference QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs (plain & verbose)
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()