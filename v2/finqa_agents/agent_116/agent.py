import argparse
import json
import sys
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party library (shipped in the evaluation image)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – evaluation image should ship smolagents
    raise ImportError(
        "The ‘smolagents’ package is required for the agent to run. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific back-end logic (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    get_total_return_value,
    calculate_percentage_change,
    list_calendar_dates_between,
    get_economic_indicator_value,
)

###############################################################################
# Tool wrappers – exposed to the language model                               #
###############################################################################


@_tool
def list_all_entities_tool() -> List[str]:
    """Return every entity that has total-return data.

    Returns:
        list[str]: A list of entity names such as “hum”, “s&p 500”, “peer group”, …
    """

    return list_all_entities()


@_tool
def get_total_return_value_tool(entity_name: str, valuation_date: str) -> float:
    """Fetch the *total-return* value for an entity on a specific date.

    Args:
        entity_name (str): The exact entity name, e.g. ``"hum"``.
        valuation_date (str): Valuation date in ISO format ``YYYY-MM-DD``.

    Returns:
        float: The numeric total-return value for that entity on that date.
    """

    return get_total_return_value(entity_name, valuation_date)


@_tool
def calculate_percentage_change_tool(initial_value: float, later_value: float) -> float:
    """Calculate the percentage change between two numeric values.

    Args:
        initial_value (float): The starting amount (denominator).
        later_value (float): The amount after change (numerator).

    Returns:
        float: Percentage change. Positive → gain; negative → loss.
    """

    return calculate_percentage_change(initial_value, later_value)


@_tool
def list_calendar_dates_between_tool(start_date: str, end_date: str) -> List[str]:
    """List stored calendar dates in an interval (inclusive).

    Args:
        start_date (str): Start of the interval, ISO ``YYYY-MM-DD``.
        end_date (str): End of the interval, ISO ``YYYY-MM-DD``.

    Returns:
        list[str]: All calendar dates between *start_date* and *end_date*.
    """

    return list_calendar_dates_between(start_date, end_date)


@_tool
def get_economic_indicator_value_tool(indicator: str, date: str) -> float:
    """Return a macro-economic indicator value (mostly distraction).

    Args:
        indicator (str): Name of the indicator, e.g. ``"cpi"``.
        date (str): ISO date ``YYYY-MM-DD`` for which to fetch the value.

    Returns:
        float: The indicator’s numeric value on that date.
    """

    return get_economic_indicator_value(indicator, date)

###############################################################################
# Helper utilities                                                            #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and wire up a *smolagents* ``ToolCallingAgent`` instance.

    Args:
        model_name (str): Underlying chat-model name (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key (str | None): API key for the model provider.
        api_base (str | None): Alternative base URL for OpenAI-compatible endpoints.

    Returns:
        ToolCallingAgent: A ready-to-run agent configured with our toolset.
    """

    toolset = [
        list_all_entities_tool,
        get_total_return_value_tool,
        calculate_percentage_change_tool,
        list_calendar_dates_between_tool,
        get_economic_indicator_value_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=toolset,
        model=llm,
        max_steps=12,
        return_full_result=True,
        verbosity_level=20,
    )


def _serialise_messages(messages: List[Any]) -> List[str]:
    """Convert “message” objects returned by *smolagents* to plain strings.

    Args:
        messages (list[Any]): Raw message objects.

    Returns:
        list[str]: Human-readable serialised versions of the messages.
    """

    return [str(m) for m in messages]

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI entry-point
    parser = argparse.ArgumentParser(description="Run the tool-enabled financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer to.")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store reasoning and tool calls.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name for the LLM backend.")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if required).")
    parser.add_argument("--api_base", default=None, help="Custom base URL for compatible LLM deployments.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt text
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Run the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    answer: str = result.output.strip()

    verbose_payload: dict[str, Any] = {
        "answer": answer,
        "messages": _serialise_messages(result.messages),
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    # Ensure stdout is UTF-8 even if the parent environment is not configured.
    try:
        sys.stdout.reconfigure(encoding="utf-8")  # type: ignore[attr-defined]
    except Exception:
        pass
    main()
