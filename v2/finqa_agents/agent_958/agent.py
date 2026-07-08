import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                           
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – smolagents expected in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific business-logic functions (our *actual* tools)               
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_indices,
    get_index_id,
    get_year_end_value,
    get_available_years_for_index,
    get_yearly_values_between,
    percentage_return,
    get_average_dividend,
    get_macro_indicator,
)

###############################################################################
# Wrap every low-level python function with the smolagents `@tool` decorator  #
# and make sure **each docstring** conforms to the format required by         #
# smolagents (Args / Returns sections present).                               #
###############################################################################

@_make_tool
def list_all_indices_tool() -> List[str]:
    """Return a list of every index stored in the finance database.

    Returns:
        A list of human-readable index names (all lowercase).
    """
    return list_all_indices()


@_make_tool
def get_index_id_tool(index_name: str) -> int:
    """Translate a human-readable index name to its internal numeric ID.

    Args:
        index_name: The name of the index exactly as stored in the database
            (case-insensitive).

    Returns:
        The primary-key integer identifier for the requested index.
    """
    return get_index_id(index_name)


@_make_tool
def get_year_end_value_tool(index_id: int, year: int) -> float:
    """Return the 31-Dec closing value for a given index and calendar year.

    Args:
        index_id: Integer ID obtained from ``get_index_id``.
        year: Calendar year of interest, e.g. ``2015``.

    Returns:
        The year-end cumulative-return value for the index (float).
    """
    return get_year_end_value(index_id, year)


@_make_tool
def get_available_years_for_index_tool(index_id: int) -> List[int]:
    """List all years for which we have data for the specified index.

    Args:
        index_id: Integer ID of the index (see ``get_index_id``).

    Returns:
        A sorted list of integer years present in the dataset for that index.
    """
    return get_available_years_for_index(index_id)


@_make_tool
def get_yearly_values_between_tool(index_id: int, start_year: int, end_year: int) -> Dict[int, float]:
    """Return a mapping {year: value} for an inclusive year range.

    Args:
        index_id: Integer ID of the index.
        start_year: First year in the desired range (inclusive).
        end_year: Last year in the desired range (inclusive).

    Returns:
        A dictionary that maps each year in the range to its corresponding
        31-Dec value.
    """
    return get_yearly_values_between(index_id, start_year, end_year)


@_make_tool
def percentage_return_tool(initial_value: float, final_value: float) -> str:
    """Compute the percentage change between two values.

    Args:
        initial_value: The starting value (e.g. 100.0).
        final_value: The ending value (e.g. 164.15).

    Returns:
        Percentage return formatted with two decimals and a trailing "%"
        symbol, e.g. ``"64.15%"``.
    """
    return percentage_return(initial_value, final_value)

# ---------------------------------------------------------------------------
# Distraction / decoy tools – *not* necessary for the optimal path            
# ---------------------------------------------------------------------------

@_make_tool
def get_average_dividend_tool(index_name: str, start_year: int, end_year: int) -> float:
    """Return mean dividend for an index – probably irrelevant to the task.

    Args:
        index_name: Human-readable index name.
        start_year: Beginning year of aggregation (inclusive).
        end_year: Ending year of aggregation (inclusive).

    Returns:
        The average dividend amount (float) over the specified period.
    """
    return get_average_dividend(index_name, start_year, end_year)


@_make_tool
def get_macro_indicator_tool(indicator_name: str, year: int) -> float:
    """Fetch a macro-economic indicator (GDP, CPI, …). Mostly a distraction.

    Args:
        indicator_name: Name of the macro indicator (e.g. ``"gdp_growth"``).
        year: Calendar year.

    Returns:
        The indicator value for the given year.
    """
    return get_macro_indicator(indicator_name, year)

###############################################################################
# Helper – construct the ToolCallingAgent                                     #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a smolagents ``ToolCallingAgent`` wired up with our tools.

    Args:
        model_name: OpenAI chat-model ID (default: ``gpt-3.5-turbo-0613``).
        api_key: Optional OpenAI API key. If ``None`` the environment variable
            ``OPENAI_API_KEY`` will be used.
        api_base: Optional custom API base URL.

    Returns:
        A fully-configured ``ToolCallingAgent`` instance.
    """

    tool_funcs = [
        # Core tools (needed for the shortest solution)
        list_all_indices_tool,
        get_index_id_tool,
        get_year_end_value_tool,
        get_available_years_for_index_tool,
        get_yearly_values_between_tool,
        percentage_return_tool,
        # Noise tools
        get_average_dividend_tool,
        get_macro_indicator_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_funcs,
        model=model,
        max_steps=12,  # generous tool-call budget
        verbosity_level=20,  # include reasoning chain in verbose output
        return_full_result=True,
    )
    return agent


###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    """Run the agent on the provided system prompt and persist its answer."""

    parser = argparse.ArgumentParser(description="Execute the tool-calling LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model to use")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set globally)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's *final* answer will be saved")
    parser.add_argument(
        "--output_verbose", required=True, help="JSON file containing the agent's reasoning and tool-call trace"
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & invoke agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    agent_result = agent.run(system_prompt)  # returns a StructuredToolResult

    # smolagents returns an object whose `.output` holds the final text answer.
    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs – plain answer & verbose JSON trace
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
