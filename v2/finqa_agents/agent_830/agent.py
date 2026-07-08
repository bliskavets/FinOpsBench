import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – eval harness must supply it
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "`pip install smolagents` (and its deps) before executing this file."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific Python callables (our augmented toolkit)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    get_entity_category,
    list_available_dates,
    fetch_cumulative_value,
    calculate_percentage_return,
    difference_between_two_returns,
)

# ---------------------------------------------------------------------------
# Wrap the toolkit functions with `@tool` so the LLM can invoke them.  The
# doc-strings **must** follow Google style with explicit *Args* sections, as
# smolagents parses them to build JSON schemas.  Omitting argument
# descriptions will raise `DocstringParsingException` – the very error we are
# fixing now.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_entities_tool() -> List[str]:
    """Return every entity present in the database (alphabetical).

    Returns:
        List[str]: A list of entity names sorted alphabetically.
    """

    return list_all_entities()


@_make_tool
def get_entity_category_tool(entity_name: str) -> str:
    """Return the *category* string associated with an entity.

    Args:
        entity_name: The exact name of the entity, e.g. "PMI" or "S&P 500".

    Returns:
        str: The category assigned to the entity (for example, "equity").
    """

    return get_entity_category(entity_name)


@_make_tool
def list_available_dates_tool() -> List[str]:
    """List every date string available in the database (ascending).

    Returns:
        List[str]: Dates such as "december 31 2015" ordered chronologically.
    """

    return list_available_dates()


@_make_tool
def fetch_cumulative_value_tool(entity_name: str, date_text: str) -> float:
    """Fetch the cumulative dollar value for an entity on a given date.

    Args:
        entity_name: Name of the entity (e.g. "PMI").
        date_text: Date string in the same format as stored in the DB
            (e.g. "december 31 2015").

    Returns:
        float: Cumulative dollar value assuming a $100 initial investment.
    """

    return fetch_cumulative_value(entity_name, date_text)


@_make_tool
def calculate_percentage_return_tool(entity_name: str, start_date: str, end_date: str) -> float:
    """Calculate the cumulative percentage return between two dates.

    Args:
        entity_name: Entity to analyse, such as "PMI".
        start_date: Starting date (inclusive) in textual form.
        end_date: Ending date (inclusive) in textual form.

    Returns:
        float: Percentage return rounded to two decimal places.
    """

    return calculate_percentage_return(entity_name, start_date, end_date)


@_make_tool
def difference_between_two_returns_tool(entity_a: str, entity_b: str, start_date: str, end_date: str) -> float:
    """Return the difference – *A minus B* – in cumulative percentage returns.

    Args:
        entity_a: The first entity in the comparison (numerator).
        entity_b: The second entity whose return will be subtracted.
        start_date: Start of the evaluation window (inclusive).
        end_date: End of the evaluation window (inclusive).

    Returns:
        float: Difference in returns, rounded to two decimals.
    """

    return difference_between_two_returns(entity_a, entity_b, start_date, end_date)


# All tool wrappers in a single list so we can wire them into the agent easily
TOOLS = [
    list_all_entities_tool,
    get_entity_category_tool,
    list_available_dates_tool,
    fetch_cumulative_value_tool,
    calculate_percentage_return_tool,
    difference_between_two_returns_tool,
]


# ---------------------------------------------------------------------------
# Helper to build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str] = None, api_base: Optional[str] = None) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent backed by an OpenAI-compatible model."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,  # generous upper bound
        return_full_result=True,
        verbosity_level=20,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – simple script
    parser = argparse.ArgumentParser(
        description="Run the financial-analysis agent with tool support."
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM name")
    parser.add_argument("--api_key", default=None, help="OpenAI or compatible API key")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning & tool calls history")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent and run
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # `run_result` is a StructuredChatResult with `.output` & `.messages`
    final_answer: str = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to plain serialisable dicts when possible
    serialisable_msgs: List[Dict[str, Any]] = []
    for m in run_result.messages:
        # Newer pydantic-compatible objects may expose `.model_dump()`
        if hasattr(m, "model_dump"):
            serialisable_msgs.append(m.model_dump(exclude_none=True))  # type: ignore[attr-defined]
        else:
            serialisable_msgs.append({"role": getattr(m, "role", "unknown"), "content": str(m)})

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": serialisable_msgs,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
