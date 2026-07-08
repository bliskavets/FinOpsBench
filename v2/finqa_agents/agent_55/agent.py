import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _mk_tool  # type: ignore
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (import from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    lookup_entity_id,
    get_cumulative_return_by_id,
    compute_difference,
    format_as_percentage,
    list_entities_by_category,
    get_entity_category,
    get_sector_description,
)

###############################################################################
# smolagents expects every wrapped function to contain a *parsable* docstring
# that includes "Args:" / "Returns:" sections.  Missing descriptions cause the
# JSON-schema generation to fail (see the previous stack-trace).  All wrappers
# below therefore provide complete docstrings so that schema extraction works.
###############################################################################

@_mk_tool
def lookup_entity_id_tool(entity_name: str) -> int:  # noqa: D401
    """Look up the internal identifier for an entity.

    Args:
        entity_name: Company or index name (case-insensitive).

    Returns:
        The integer *id* used as primary key for that entity inside the
        database (table ``entities.id``).
    """
    return lookup_entity_id(entity_name)


@_mk_tool
def get_cumulative_return_by_id_tool(entity_id: int, as_of_date: str) -> float:  # noqa: D401
    """Retrieve the cumulative total-return index value for a specific date.

    Args:
        entity_id: Primary-key of the entity (from ``entities.id``).
        as_of_date: Statement date formatted as ``YYYY-MM-DD`` (e.g.,
            ``"2007-12-31"``).

    Returns:
        The cumulative total-return index (float) recorded for the given
        entity on the supplied date.
    """
    return get_cumulative_return_by_id(entity_id, as_of_date)


@_mk_tool
def compute_difference_tool(value_1: float, value_2: float) -> float:  # noqa: D401
    """Compute *value_1 − value_2* and round to two decimals.

    Args:
        value_1: The minuend.
        value_2: The subtrahend.

    Returns:
        The difference ``value_1 - value_2`` rounded to two decimal places.
    """
    return compute_difference(value_1, value_2)


@_mk_tool
def format_as_percentage_tool(number: float) -> str:  # noqa: D401
    """Format a number as a percentage string with sign.

    Args:
        number: Numeric value to turn into a percentage string.

    Returns:
        A string with two-decimal precision followed by the percent sign.  The
        sign of *number* (``+`` / ``-``) is preserved, e.g. ``"-67.67%"``.
    """
    return format_as_percentage(number)

# ---------------------------------------------------------------------------
# Supplementary / distraction tools – **not required** for the optimal plan
# ---------------------------------------------------------------------------

@_mk_tool
def list_entities_by_category_tool(category: str) -> List[str]:  # noqa: D401
    """List all entities that belong to a given category.

    Args:
        category: Either ``"Company"`` or ``"Index"``.

    Returns:
        A list of entity names that have the specified category.
    """
    return list_entities_by_category(category)


@_mk_tool
def get_entity_category_tool(entity_name: str) -> str:  # noqa: D401
    """Return the category for a specific entity.

    Args:
        entity_name: Name of the entity to inspect.

    Returns:
        The string ``"Company"`` or ``"Index"`` describing the entity.
    """
    return get_entity_category(entity_name)


@_mk_tool
def get_sector_description_tool(entity_name: str) -> str:  # noqa: D401
    """Retrieve the human-readable sector description for an entity.

    Args:
        entity_name: Name of the company or index.

    Returns:
        Textual description of the sector associated with *entity_name*.
    """
    return get_sector_description(entity_name)


# ---------------------------------------------------------------------------
# Helper to build a ToolCallingAgent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # noqa: D401
    """Assemble a *ToolCallingAgent* wired to every tool defined above."""

    tools = [
        lookup_entity_id_tool,
        get_cumulative_return_by_id_tool,
        compute_difference_tool,
        format_as_percentage_tool,
        # supplementary tools
        list_entities_by_category_tool,
        get_entity_category_tool,
        get_sector_description_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,  # plenty of room for reasoning
        verbosity_level=20,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Command-line interface
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the provided system-prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the agent's full trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (self-hosted endpoints)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # Convert messages to string representation for JSON serialisation
    messages_serialisable = [str(m) for m in result.messages]

    verbose_payload = {
        "answer": final_answer,
        "messages": messages_serialisable,
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
