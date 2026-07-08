import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents.models import OpenAIModel
from smolagents import ToolCallingAgent
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_instruments,
    get_instrument_id_by_name,
    list_available_dates,
    get_date_id_by_text,
    get_instrument_value_by_ids,
    get_value_for_instrument_on_date,
    calculate_percentage_change,
    compute_average_value_over_period,
)

###############################################################################
# 1.  Wrap helpers with smolagents.tool                                        #
###############################################################################

@_make_tool
def list_all_instruments_tool() -> List[str]:
    """Return the names of every instrument stored in the warehouse.

    Returns:
        List[str]: A lexicographically-sorted list containing the *exact* names
            of all financial instruments (indices, equities, etc.).
    """

    return list_all_instruments()


@_make_tool
def get_instrument_id_by_name_tool(name: str) -> int:  # noqa: D401
    """Translate an instrument *name* to its internal numeric identifier.

    Args:
        name (str): Exact instrument name (e.g. "amex airline index").

    Returns:
        int: Primary-key identifier from the `instruments` table.
    """

    return get_instrument_id_by_name(name)


@_make_tool
def list_available_dates_tool() -> List[str]:
    """Return every distinct date string present in the warehouse.

    Returns:
        List[str]: Date strings (MM/DD/YYYY) sorted ascending.
    """

    return list_available_dates()


@_make_tool
def get_date_id_by_text_tool(date_text: str) -> int:  # noqa: D401
    """Translate a human-readable date string to its internal id.

    Args:
        date_text (str): A date in MM/DD/YYYY format (e.g. "12/31/2013").

    Returns:
        int: Primary-key identifier from the `dates` table.
    """

    return get_date_id_by_text(date_text)


@_make_tool
def get_instrument_value_by_ids_tool(instrument_id: int, date_id: int) -> float:  # noqa: D401
    """Return the numeric value for a given (instrument_id, date_id) pair.

    Args:
        instrument_id (int): Primary-key from the `instruments` table.
        date_id (int): Primary-key from the `dates` table.

    Returns:
        float: Value recorded in `instrument_values`.
    """

    return get_instrument_value_by_ids(instrument_id, date_id)


@_make_tool
def get_value_for_instrument_on_date_tool(name: str, date_text: str) -> float:  # noqa: D401
    """Convenience wrapper that fetches a value directly via *name* and *date*.

    Args:
        name (str): Exact instrument name.
        date_text (str): Date in MM/DD/YYYY format.

    Returns:
        float: Numeric value for that instrument on that date.
    """

    return get_value_for_instrument_on_date(name, date_text)


@_make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float) -> int:  # noqa: D401
    """Compute the rounded percentage change between two numeric values.

    Args:
        start_value (float): Initial/reference value.
        end_value (float): Final value.

    Returns:
        int: Percentage change rounded to the nearest whole number.
    """

    return calculate_percentage_change(start_value, end_value)


@_make_tool
def compute_average_value_over_period_tool(name: str, date_texts: List[str]) -> float:  # noqa: D401
    """Return the arithmetic mean of an instrument’s values over dates.

    Args:
        name (str): Exact instrument name.
        date_texts (List[str]): Collection of dates over which to average.

    Returns:
        float: Average value for the instrument across the specified dates.
    """

    return compute_average_value_over_period(name, date_texts)

###############################################################################
# 2.  Build the ToolCallingAgent                                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a smolagents.ToolCallingAgent wired with domain tools.

    Args:
        model_name (str, optional): Chat model identifier. Defaults to
            ``"gpt-3.5-turbo-0613"``.
        api_key (str, optional): OpenAI API key. If ``None`` the environment
            variable ``OPENAI_API_KEY`` will be used.
        api_base (str, optional): Custom base URL for OpenAI-compatible API.

    Returns:
        ToolCallingAgent: Configured agent ready to solve the task.
    """

    tool_objects = [
        list_all_instruments_tool,
        get_instrument_id_by_name_tool,
        list_available_dates_tool,
        get_date_id_by_text_tool,
        get_instrument_value_by_ids_tool,
        get_value_for_instrument_on_date_tool,
        calculate_percentage_change_tool,
        compute_average_value_over_period_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,  # Capture reasoning for debugging
        return_full_result=True,
    )

###############################################################################
# 3.  CLI entry-point                                                         #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed agent run output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env fallback if omitted)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL, if any")
    args = parser.parse_args()

    # 1⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2⃣  Build & execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = run_result.output.strip()

    # 3⃣  Persist artefacts
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": run_result.output,
        "messages": [str(m) for m in run_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
