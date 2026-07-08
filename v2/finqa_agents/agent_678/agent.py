import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ======================================================================
#  3rd-party dependency provided by evaluation harness
# ======================================================================
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ======================================================================
#  Domain-specific python functions (augmented toolset)
# ======================================================================
from tools_augmented import (
    get_entity_id,
    list_debt_instruments,
    get_instrument_maturity,
    calculate_percent_change,
    format_percentage,
    get_average_interest_rate,  # distraction
)

###############################################################################
#               Thin wrappers with FULL docstrings for smolagents             #
###############################################################################
# NOTE:  The smolagents *@tool* decorator inspects the function docstring to
#        build a JSON schema.  Every parameter **must** be documented under an
#        "Args:" section.  The absence of such documentation was the root cause
#        of the previous runtime failure.  We therefore provide explicit
#        docstrings for every wrapper below.
###############################################################################


@_tool
def get_entity_id_tool(entity_name: str) -> int:
    """Return the numeric identifier of a reporting entity.

    Args:
        entity_name: The exact name of the entity as stored in the database
            (for example, "Citigroup Parent Company").

    Returns:
        The primary-key *id* associated with *entity_name*.
    """
    return get_entity_id(entity_name)


@_tool
def list_debt_instruments_tool(
    entity_id: int,
    instrument_type: Optional[str] = None,
) -> List[Tuple[int, str]]:  # type: ignore[type-arg]
    """List the debt instruments issued by an entity.

    Args:
        entity_id: Numeric identifier of the entity whose instruments should
            be listed.
        instrument_type: Optional filter – e.g. "Fixed" or "Floating".  When
            *None*, all instrument types are returned.

    Returns:
        A list of tuples *(instrument_id, instrument_name)*.
    """
    return list_debt_instruments(entity_id, instrument_type)


@_tool
def get_instrument_maturity_tool(instrument_id: int, year: int) -> int:
    """Retrieve the scheduled maturity amount for one instrument and year.

    Args:
        instrument_id: Primary-key of the debt instrument.
        year: Calendar year for which the maturity amount is requested.

    Returns:
        The maturity amount expressed in millions of U.S. dollars.
    """
    return get_instrument_maturity(instrument_id, year)


@_tool
def calculate_percent_change_tool(
    old_value: float, new_value: float, decimals: int = 1
) -> float:
    """Compute the percentage change between two numeric values.

    Args:
        old_value: The base-period value.
        new_value: The comparison-period value.
        decimals: Number of decimal places to round the result to.  Defaults
            to 1.

    Returns:
        The percentage change from *old_value* to *new_value*, rounded to the
        requested precision.
    """
    return calculate_percent_change(old_value, new_value, decimals)


@_tool
def format_percentage_tool(value: float) -> str:
    """Format a floating-point number as a percentage string.

    Args:
        value: Numeric value representing a percent (e.g., 13.3).

    Returns:
        A string with exactly one decimal place and a trailing percent sign,
        e.g. "13.3%".
    """
    return format_percentage(value)


@_tool
def get_average_interest_rate_tool(entity_name: str) -> float:
    """Return a mocked-up average interest rate for the given entity.

    This is a *distraction* tool – it is **not** required to solve the target
    question but is exposed to increase the search space.

    Args:
        entity_name: Name of the reporting entity.

    Returns:
        A pseudo-random interest rate (percentage) associated with the entity.
    """
    return get_average_interest_rate(entity_name)


###############################################################################
#                           Agent construction helper                         #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and configure a *ToolCallingAgent* wired to our wrappers.

    Args:
        model_name: The chat-model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key: OpenAI API key, or *None* if provided via environment.
        api_base: Custom API base URL for on-prem / proxy deployments.

    Returns:
        An initialised ``ToolCallingAgent`` instance ready for inference.
    """

    tools = [
        get_entity_id_tool,
        list_debt_instruments_tool,
        get_instrument_maturity_tool,
        calculate_percent_change_tool,
        format_percentage_tool,
        get_average_interest_rate_tool,  # distraction
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
#                                  CLI                                        #
###############################################################################

def main() -> None:  # noqa: D401 – simple command-line handler
    """Run the LLM agent and persist both the answer and verbose trace."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent.")
    parser.add_argument(
        "--system_prompt_file", required=True, help="Path to the system prompt text file"
    )
    parser.add_argument(
        "--output", required=True, help="Path to file where the agent's final answer will be written"
    )
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing reasoning & tool calls",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if not set via env)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt text
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Write the *final answer* (strip any extraneous whitespace)
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    # 4️⃣  Persist a verbose JSON trace (tool calls & messages as strings)
    verbose_payload = {
        "output": result.output,
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
