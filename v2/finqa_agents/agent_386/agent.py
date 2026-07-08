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
        "The 'smolagents' package is required but not installed. Install it with\n        `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_report_dates,
    list_components_for_date,
    get_component_balance,
    get_component_description,
    sum_component_balances,
)

###############################################################################
#  Wrap raw python callables so that *smolagents* can expose them to the LLM
###############################################################################


@_make_tool
def list_available_report_dates_tool() -> List[str]:
    """Return every report date for which AOCI component data exist.

    Returns:
        List[str]: Chronologically-sorted ISO date strings (``YYYY-MM-DD``).
    """

    return list_available_report_dates()


@_make_tool
def list_components_for_date_tool(report_date: str) -> List[str]:
    """List component codes that have a balance on *report_date*.

    Args:
        report_date (str): Reporting date in ISO format (``YYYY-MM-DD``).

    Returns:
        List[str]: Component codes present on the specified date.
    """

    return list_components_for_date(report_date)


@_make_tool
def get_component_balance_tool(report_date: str, component_code: str) -> int:
    """Return the balance (in millions USD) for a component on a date.

    Args:
        report_date (str): Reporting date in ISO format (``YYYY-MM-DD``).
        component_code (str): Component code whose balance is requested.

    Returns:
        int: Balance in millions of USD (can be negative).
    """

    return get_component_balance(report_date, component_code)


@_make_tool
def get_component_description_tool(component_code: str) -> str:
    """Translate a component *code* into a human-readable description.

    Args:
        component_code (str): Component code.

    Returns:
        str: Human-readable description of the component.
    """

    return get_component_description(component_code)


@_make_tool
def sum_component_balances_tool(report_date: str, component_codes: List[str]) -> int:
    """Sum balances for a subset of components on *report_date*.

    Args:
        report_date (str): Reporting date in ISO format (``YYYY-MM-DD``).
        component_codes (List[str]): Component codes to aggregate.

    Returns:
        int: Sum of balances (millions USD) for the provided components.
    """

    return sum_component_balances(report_date, component_codes)


###############################################################################
# Helper: build the ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to the financial-statement tools."""

    tool_objs = [
        list_available_report_dates_tool,
        list_components_for_date_tool,
        get_component_balance_tool,
        get_component_description_tool,
        sum_component_balances_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,          # reasonable upper-bound for this task
        verbosity_level=20,    # capture messages & tool calls
        return_full_result=True,
    )


###############################################################################
# CLI entry-point
###############################################################################

def main():  # noqa: D401
    """Execute the tool-enabled LLM agent and persist its outputs."""

    parser = argparse.ArgumentParser(description="Run the QA agent with tool access.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer (plain text)")
    parser.add_argument("--output_verbose", required=True, help="Where to write JSON reasoning / tool-call log")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Override base URL for the model provider")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # `result.output` can be int, str, or other primitive.  Ensure we coerce to str.
    final_answer_str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer_str)

    # Convert messages to serialisable form if possible
    serialisable_messages = []
    for m in result.messages:
        # Newer *smolagents* messages expose `.model_dump()`
        if hasattr(m, "model_dump"):
            serialisable_messages.append(m.model_dump())
        else:
            # Fallback to str representation
            serialisable_messages.append(str(m))

    verbose_payload = {
        "output": final_answer_str,
        "messages": serialisable_messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
