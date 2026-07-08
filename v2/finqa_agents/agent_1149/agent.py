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
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation infra will supply
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level primitives we expose as tools (import from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_entity_id as _get_entity_id,
    list_years_for_entity as _list_years_for_entity,
    get_total_return as _get_total_return,
    percentage_change as _percentage_change,
    format_percentage as _format_percentage,
    # --- optional / distraction tools -----------------------------------
    list_entities_by_category as _list_entities_by_category,
    get_macro_indicator as _get_macro_indicator,
    latest_sentiment_score as _latest_sentiment_score,
)

# ---------------------------------------------------------------------------
# smolagents-compatible wrappers (rich docstrings so JSON schema generation works)
# ---------------------------------------------------------------------------


@_tool
def get_entity_id(entity_name: str) -> int:
    """Return the internal numeric identifier for a named entity.

    Args:
        entity_name (str): Human-readable name of the entity (e.g., "peer group").

    Returns:
        int: Primary-key id used inside the database for the specified entity.
    """
    return _get_entity_id(entity_name)


@_tool
def list_years_for_entity(entity_id: int) -> List[int]:
    """List all fiscal years for which the given entity has total-return data.

    Args:
        entity_id (int): Numeric identifier obtained via ``get_entity_id``.

    Returns:
        List[int]: Sorted list of years (e.g., ``[2012, 2013, 2014]``).
    """
    return _list_years_for_entity(entity_id)


@_tool
def get_total_return(entity_id: int, year: int) -> float:
    """Fetch the total-return index value for *entity_id* at a specific year-end.

    Args:
        entity_id (int): Numeric identifier of the entity.
        year (int): Calendar year (e.g., 2014).

    Returns:
        float: Total-return index value where 100 represents the initial $100 investment.
    """
    return _get_total_return(entity_id, year)


@_tool
def percentage_change(start: float, end: float) -> float:
    """Compute the percentage change from *start* to *end*.

    Args:
        start (float): Starting value.
        end (float): Ending value.

    Returns:
        float: Percentage change expressed as a positive or negative number.
    """
    return _percentage_change(start, end)


@_tool
def format_percentage(value: float, decimals: int = 2, truncate: bool = False) -> str:
    """Format a numeric value as a percentage string.

    Args:
        value (float): Numeric percentage (e.g., 27.73).
        decimals (int, optional): Number of decimal places to display. Defaults to 2.
        truncate (bool, optional): If ``True`` the number is truncated rather than rounded. Defaults to ``False``.

    Returns:
        str: Formatted percentage string (e.g., "27.73%").
    """
    return _format_percentage(value, decimals=decimals, truncate=truncate)


# ----------------------------
# Noise / exploration helpers
# ----------------------------


@_tool
def list_entities_by_category(category: str = "index") -> List[str]:
    """Return entity names that belong to a given *category*.

    Args:
        category (str, optional): Category label, defaults to ``"index"``.

    Returns:
        List[str]: Alphabetically-sorted entity names.
    """
    return _list_entities_by_category(category)


@_tool
def get_macro_indicator(indicator_name: str, date: str) -> float:
    """Retrieve a macro-economic indicator value (mostly a distraction).

    Args:
        indicator_name (str): Name of the indicator (e.g., "CPI").
        date (str): ISO date string ``YYYY-MM-DD``.

    Returns:
        float: Value of the requested indicator.
    """
    return _get_macro_indicator(indicator_name, date)


@_tool
def latest_sentiment_score(entity_name: str) -> float:
    """Return the most recent news-sentiment score for the specified entity.

    Args:
        entity_name (str): Name of the entity.

    Returns:
        float: Sentiment score (+1 positive, −1 negative).
    """
    return _latest_sentiment_score(entity_name)


# ---------------------------------------------------------------------------
# Helper – instantiate the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ``ToolCallingAgent`` wired to the tools defined above.

    Args:
        model_name (str): Identifier of the chat model to use (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the model provider.
        api_base (Optional[str]): Alternative API base URL, if required.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    tool_objs = [
        get_entity_id,
        list_years_for_entity,
        get_total_return,
        percentage_change,
        format_percentage,
        # ---- optional / noise tools ----
        list_entities_by_category,
        get_macro_indicator,
        latest_sentiment_score,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-return QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for OpenAI API")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (can also come from env)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # ``ToolCallingAgent.run`` may return either a bare string or an object with ``output``
    if isinstance(result, str):
        final_answer = result.strip()
        messages = []
    else:
        final_answer = str(result.output).strip()
        messages = result.messages

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps({"answer": final_answer, "messages": messages}, default=str))


if __name__ == "__main__":
    main()
