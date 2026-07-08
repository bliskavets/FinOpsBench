import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# ---------------------------------------------------------------------------
# 3rd-party dependency (must exist in the evaluation container)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required for running the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_entities,
    list_known_aliases,
    resolve_to_canonical,
    get_entity_type,
    get_initial_cumulative_value,
    get_cumulative_value_on,
    list_available_dates,
    calculate_absolute_return,
    compute_difference,
)

###############################################################################
# 🔧  Wrap *each* Python function with `@tool` so the LLM can call it.        #
#       The docstrings **must** contain an "Args:" section for every arg.    #
###############################################################################

@make_tool
def list_all_entities_tool() -> List[str]:
    """Return the canonical names of every entity stored in the database."""

    return list_all_entities()


@make_tool
def list_known_aliases_tool(entity_or_alias: Optional[str] = None) -> Dict[str, str]:
    """Return alias → canonical mappings.

    Args:
        entity_or_alias: If provided, restrict the mapping to aliases that
            resolve *to* or *from* this string (case-insensitive).  If ``None``
            the complete mapping is returned.
    Returns:
        A dictionary where the **key** is the alias and the **value** is the
        corresponding canonical entity name.
    """

    return list_known_aliases(entity_or_alias)


@make_tool
def resolve_to_canonical_tool(name: str) -> str:
    """Resolve *any* alias (or canonical string) to its canonical form.

    Args:
        name: A string that may be either an alias (e.g. "UPS") or an existing
            canonical entity name (e.g. "united parcel service inc.").
    Returns:
        The canonical entity name recognised by the database.
    """

    return resolve_to_canonical(name)


@make_tool
def get_entity_type_tool(canonical_name: str) -> str:
    """Return the *type* of an entity (company, index, ETF, …).

    Args:
        canonical_name: The canonical entity name as stored in the database.
    Returns:
        A lowercase string describing the entity type (e.g. ``"company"``).
    """

    return get_entity_type(canonical_name)


@make_tool
def get_initial_cumulative_value_tool(canonical_name: str) -> Tuple[str, float]:
    """Return the earliest measurement date and value for an entity.

    Args:
        canonical_name: Canonical name of the entity.
    Returns:
        A tuple ``(date_iso, cumulative_value)`` where ``date_iso`` is the
        earliest period-end date (ISO format) on record and ``cumulative_value``
        is the corresponding dollar amount.
    """

    return get_initial_cumulative_value(canonical_name)


@make_tool
def get_cumulative_value_on_tool(canonical_name: str, date_iso: str) -> float:
    """Return cumulative value for an entity on a specified date.

    Args:
        canonical_name: Canonical entity name.
        date_iso: Target date in ISO format (YYYY-MM-DD).
    Returns:
        The cumulative value (float) representing what $100 invested on the
        base date would have grown to by *date_iso*.
    """

    return get_cumulative_value_on(canonical_name, date_iso)


@make_tool
def list_available_dates_tool(canonical_name: str) -> List[str]:
    """List all measurement dates available for an entity.

    Args:
        canonical_name: Canonical entity name.
    Returns:
        A list of ISO-formatted dates (strings) ordered chronologically.
    """

    return list_available_dates(canonical_name)


@make_tool
def calculate_absolute_return_tool(initial_value: float, final_value: float) -> float:
    """Convert *dollar* values to an absolute return (Δ$).

    Args:
        initial_value: Dollar value at the start date.
        final_value: Dollar value at the end date.
    Returns:
        The arithmetic difference ``final_value − initial_value`` which, given
        the $100 base, is numerically equal to the percentage-point return.
    """

    return calculate_absolute_return(initial_value, final_value)


@make_tool
def compute_difference_tool(a: float, b: float) -> float:
    """Return the arithmetic difference between two numbers.

    Args:
        a: Minuend.
        b: Subtrahend.
    Returns:
        The value ``a − b``.
    """

    return compute_difference(a, b)

###############################################################################
# 🧠  Helper to instantiate the ToolCallingAgent                             #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model to use (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: API key for the model provider (can be ``None`` if the driver
            supports env-var authentication).
        api_base: Optional custom API base URL.
    Returns:
        An initialised ``ToolCallingAgent`` ready to run.
    """

    tool_set = [
        list_all_entities_tool,
        list_known_aliases_tool,
        resolve_to_canonical_tool,
        get_entity_type_tool,
        get_initial_cumulative_value_tool,
        get_cumulative_value_on_tool,
        list_available_dates_tool,
        calculate_absolute_return_tool,
        compute_difference_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_set,
        model=model,
        max_steps=12,       # safeguard against infinite loops
        verbosity_level=20, # include reasoning & tool calls in trace
        return_full_result=True,
    )

###############################################################################
# 🚪  CLI entry-point                                                        #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA tool-calling agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Path where the agent's final answer will be written.")
    parser.add_argument("--output_verbose", required=True, help="Path to a JSON file with the full agent trace.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use.")
    parser.add_argument("--api_key", default=None, help="API key for the model provider.")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL.")
    args = parser.parse_args()

    # 1️⃣  Read system prompt -------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent --------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist results ----------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Save full trace (messages + final answer)
    trace_payload = {
        "answer": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(trace_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
