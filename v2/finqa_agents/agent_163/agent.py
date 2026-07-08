import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – will exist in eval image
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic tools (Step-6 public API)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_facility_category_id,
    get_metric_value,
    compute_ratio,
    list_all_categories,
    list_available_metric_names,
    get_approximate_number,
)

# ---------------------------------------------------------------------------
# Wrap the above functions with the smolagents @tool decorator so the LLM can
# call them dynamically.  Each wrapper MUST contain a full Google-style
# docstring describing *all* parameters so that smolagents can generate a JSON
# schema without raising DocstringParsingException.
# ---------------------------------------------------------------------------


@make_tool
def get_facility_category_id_tool(facility_name: str) -> int:
    """Return the internal *category_id* for the given facility name.

    Args:
        facility_name: Human-readable facility name (e.g., "warehouses").

    Returns:
        Integer category identifier.
    """
    return get_facility_category_id(facility_name)


@make_tool
def get_metric_value_tool(category_id: int, metric_name: str) -> int:
    """Return the metric value for a given category and metric name.

    Args:
        category_id: The internal facility identifier obtained from
            ``get_facility_category_id_tool``.
        metric_name: Name of the metric to retrieve (e.g.,
            "approximate_size_sqft").

    Returns:
        The requested metric value as an integer.
    """
    return get_metric_value(category_id, metric_name)


@make_tool
def compute_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute ``numerator ÷ denominator`` rounded to one decimal place.

    Args:
        numerator: The value that will be divided *by* ``denominator``.
        denominator: The value that divides the ``numerator``. **Must not be
            zero.**

    Returns:
        The computed ratio rounded to a single decimal place.
    """
    return compute_ratio(numerator, denominator)


@make_tool
def list_all_categories_tool() -> list:
    """Return a list of ``(category_id, category_name)`` tuples for all facilities."""
    return list_all_categories()


@make_tool
def list_available_metric_names_tool() -> list:
    """Return a list of all distinct metric names present in the database."""
    return list_available_metric_names()


@make_tool
def get_approximate_number_tool(category_id: int) -> int:
    """Return the ``approximate_number`` for the specified facility category.

    Args:
        category_id: Internal identifier for the facility category.

    Returns:
        The ``approximate_number`` metric value as an integer.
    """
    return get_approximate_number(category_id)


# ---------------------------------------------------------------------------
# Helper that constructs the ToolCallingAgent wired up with our tools.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a configured *smolagents* ToolCallingAgent instance."""

    tools = [
        get_facility_category_id_tool,
        get_metric_value_tool,
        compute_ratio_tool,
        list_all_categories_tool,
        list_available_metric_names_tool,
        get_approximate_number_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,      # ample for this task
        verbosity_level=0, # silence internal logs; raise for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the LLM agent on the synthetic financial environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Underlying chat-model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)  # smolagents.AgentOutput

    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Prepare a JSON-serialisable view of the messages
    messages_serialisable = []
    for msg in result.messages:
        try:
            messages_serialisable.append(msg.to_dict())
        except AttributeError:
            messages_serialisable.append(str(msg))

    verbose_payload = {
        "answer": final_answer,
        "messages": messages_serialisable,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()