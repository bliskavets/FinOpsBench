import argparse
import json
from pathlib import Path
from typing import Dict, List, Tuple, Optional

# ---------------------------------------------------------------------------
# smolagents runtime imports (provided by the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool  # decorator to turn a function into a Tool object
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from the *augmented* toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_segment_aliases,
    resolve_segment_alias,
    list_balance_types,
    get_balance_value,
    convert_unit,
    calculate_percentage_change,
    format_as_percentage,
    get_available_years_for_segment,
)

###############################################################################
#                               TOOL WRAPPERS                                #
###############################################################################
# smolagents requires **all** parameters and the *return value* of a tool
# function to be annotated with Python type hints.  Omitting a return type
# raises `TypeHintParsingException`, which is what happened in the previous
# version.  The fixed implementation below adds the missing annotations.
###############################################################################


@tool
def list_segment_aliases_tool() -> Dict[str, str]:
    """Return a mapping of every textual alias to its canonical segment name.

    Returns:
        Dict[str, str]: A dictionary where each key is an alias (str) and the
        value is the canonical three-letter business-segment code (str).
    """

    return list_segment_aliases()


@tool
def resolve_segment_alias_tool(alias: str) -> str:
    """Resolve a segment *alias* to the canonical segment name.

    Args:
        alias (str): Any textual alias for a business segment (case-insensitive),
            for example ``"CMG"`` or ``"Constituency MG"``.

    Returns:
        str: The canonical three-letter segment code (e.g., ``"CMG"``).
    """

    return resolve_segment_alias(alias)


@tool
def list_balance_types_tool() -> List[str]:
    """Return all balance types available in the database.

    Returns:
        List[str]: A list such as ``["goodwill", "cash", ...]``.
    """

    return list_balance_types()


@tool
def get_balance_value_tool(segment_identifier: str, year: int, balance_type: str) -> Tuple[float, str]:
    """Fetch the numerical balance for a segment / year / type.

    Args:
        segment_identifier (str): Canonical segment code **or** any registered alias.
        year (int): Fiscal year (e.g., 2009).
        balance_type (str): The balance category to retrieve (e.g., ``"goodwill"``).

    Returns:
        Tuple[float, str]: ``(amount, unit)`` where *unit* is typically
        ``"millions"`` or ``"thousands"``.
    """

    return get_balance_value(segment_identifier, year, balance_type)


@tool
def convert_unit_tool(amount: float, from_unit: str, to_unit: str = "millions") -> float:
    """Convert a numeric *amount* between supported units.

    Args:
        amount (float): The original numeric value.
        from_unit (str): Unit of *amount* ("thousands" or "millions").
        to_unit (str, optional): Desired target unit. Defaults to ``"millions"``.

    Returns:
        float: The converted numeric value expressed in the *to_unit*.
    """

    return convert_unit(amount, from_unit, to_unit)


@tool
def calculate_percentage_change_tool(original_value: float, new_value: float) -> float:
    """Compute the percentage decrease from *original_value* to *new_value*.

    Args:
        original_value (float): Starting value.
        new_value (float): Ending value.

    Returns:
        float: Positive → decrease, negative → increase.
    """

    return calculate_percentage_change(original_value, new_value)


@tool
def format_as_percentage_tool(value: float, decimals: int = 2) -> str:
    """Format a float as a human-readable percentage string.

    Args:
        value (float): Numeric percentage (e.g., 1.4669).
        decimals (int, optional): Number of decimal places. Defaults to ``2``.

    Returns:
        str: A string such as ``"1.47%"``.
    """

    return format_as_percentage(value, decimals)


@tool
def get_available_years_for_segment_tool(segment_identifier: str, balance_type: str = "goodwill") -> List[int]:
    """List fiscal years that contain data for a given segment & balance type.

    Args:
        segment_identifier (str): Canonical segment code or alias.
        balance_type (str, optional): Balance type to filter on. Defaults to ``"goodwill"``.

    Returns:
        List[int]: Sorted list of fiscal years.
    """

    return get_available_years_for_segment(segment_identifier, balance_type)


###############################################################################
#                             AGENT CONSTRUCTION                              #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired up to our toolset."""

    toolbox = [
        list_segment_aliases_tool,
        resolve_segment_alias_tool,
        list_balance_types_tool,
        get_balance_value_tool,
        convert_unit_tool,
        calculate_percentage_change_tool,
        format_as_percentage_tool,
        get_available_years_for_segment_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=toolbox,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include chain-of-thought + tool calls
        return_full_result=True,
    )
    return agent


###############################################################################
#                                CLI ENTRY                                   #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the QA agent with tool support.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 4️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
