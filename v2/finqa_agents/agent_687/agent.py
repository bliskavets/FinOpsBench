import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# smolagents imports – core agent framework
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator to wrap plain python fn → Tool
except ImportError as exc:  # pragma: no cover – evaluation env will have it
    raise ImportError(
        "The 'smolagents' Python package is required but not installed. "
        "Install it with `pip install smolagents` before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific functions imported from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_metric_descriptions,
    get_metric_value,
    list_available_years,
    list_metric_codes,
    calculate_percentage_change,
)

# ---------------------------------------------------------------------------
# Thin wrappers that add docstrings compliant with *smolagents* JSON schema
# ---------------------------------------------------------------------------

@tool
def search_metric_descriptions_tool(keyword: str) -> List[Dict[str, str]]:
    """Search metric catalogue for descriptions containing a keyword.

    Args:
        keyword (str): Word or phrase to look for inside metric descriptions.  The
            search is case-insensitive and supports partial matches.

    Returns:
        List[Dict[str, str]]: Each dict contains ``metric_code``, ``description``,
            and ``unit`` keys corresponding to one metric whose description
            matched the *keyword*.
    """
    return search_metric_descriptions(keyword)


@tool
def get_metric_value_tool(metric_code: str, year: int) -> float:
    """Fetch the numeric value for a specific metric in a given year.

    Args:
        metric_code (str): The unique identifier of the metric (e.g. ``"NG_MKT"``).
        year (int): Calendar year for which the value is requested.

    Returns:
        float: Numeric value stored in the database for *metric_code* in *year*.
    """
    return get_metric_value(metric_code, year)


@tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years present in the warehouse.

    Returns:
        List[int]: Sorted list of years for which any metric data exists.
    """
    return list_available_years()


@tool
def list_metric_codes_tool() -> List[str]:
    """List every metric code that can be queried.

    Returns:
        List[str]: All available ``metric_code`` strings in alphanumeric order.
    """
    return list_metric_codes()


@tool
def calculate_percentage_change_tool(original_value: float, new_value: float) -> str:
    """Compute the percentage change between two numeric values.

    Args:
        original_value (float): Baseline value (denominator of the %-change formula).
        new_value (float): Comparison value whose difference vs. *original_value* is evaluated.

    Returns:
        str: Percentage change rounded to the nearest whole percent and suffixed
            with the ``%`` sign.  A leading ``+`` sign is included for positive
            changes (e.g., ``"+5%"``) while negative values retain their ``-`` sign.
    """
    return calculate_percentage_change(original_value, new_value)


# ---------------------------------------------------------------------------
# Helper – build a ToolCallingAgent wired to our tools and an LLM backend
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a configured ToolCallingAgent."""

    tool_objects = [
        search_metric_descriptions_tool,
        get_metric_value_tool,
        list_available_years_tool,
        list_metric_codes_tool,
        calculate_percentage_change_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,           # generous budget for this simple task
        verbosity_level=20,     # include reasoning & tool calls in trace
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point – run the agent with a system prompt & save outputs
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File that will contain ONLY the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning + tool trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    final_answer: str = str(agent_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Convert messages to serialisable form – fall back to str() if needed
    messages_serialised: List[Any] = []
    for msg in agent_result.messages:
        try:
            messages_serialised.append(msg.to_dict())  # type: ignore[attr-defined]
        except AttributeError:
            messages_serialised.append(str(msg))

    verbose_payload: Dict[str, Any] = {
        "output": final_answer,
        "messages": messages_serialised,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
