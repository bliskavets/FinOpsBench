import argparse
import json
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# smolagents imports (expected to be available in the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n        `pip install smolagents` in the evaluation environment.") from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers (imported from the augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_opening_balance,
    get_options_granted,
    get_options_exercised,
    get_options_forfeited,
    compute_net_activity,
    compute_year_end_balance,
    percentage_change,
    get_intrinsic_value_of_options,
)

###############################################################################
#                               Tool wrappers                                #
###############################################################################
# NOTE:  The `@make_tool` decorator from *smolagents* parses function *type
# hints* _and_ docstrings to build an OpenAI-tools JSON schema automatically.
# Every parameter **must** be documented in the docstring.  Missing parameter
# descriptions cause a `DocstringParsingException`, which is exactly the error
# we saw in the previous run.  Therefore each wrapper below follows the
# Google-style docstring format and documents each argument & return value.
###############################################################################


@make_tool
def get_opening_balance_tool(year: int) -> int:
    """Return the outstanding-option balance on 1-Jan of a given year.

    Args:
        year: Fiscal year whose opening balance is requested (e.g., 2005).

    Returns:
        The number of options outstanding at 1-January of *year*.
    """
    return get_opening_balance(year)


@make_tool
def get_options_granted_tool(year: int) -> int:
    """Return the number of options *granted* during a fiscal year.

    Args:
        year: Fiscal year of interest (e.g., 2008).

    Returns:
        Count of options granted in *year*.
    """
    return get_options_granted(year)


@make_tool
def get_options_exercised_tool(year: int) -> int:
    """Return the number of options *exercised* during a fiscal year.

    Args:
        year: Fiscal year of interest.

    Returns:
        Count of options exercised in *year*.
    """
    return get_options_exercised(year)


@make_tool
def get_options_forfeited_tool(year: int) -> int:
    """Return the number of options *forfeited* during a fiscal year.

    Args:
        year: Fiscal year of interest.

    Returns:
        Count of options forfeited in *year*.
    """
    return get_options_forfeited(year)


@make_tool
def compute_net_activity_tool(granted: int, exercised: int, forfeited: int) -> int:
    """Compute net change in outstanding options for a fiscal year.

    The formula applied is:  granted − exercised − forfeited.

    Args:
        granted:  Number of options granted in the period.
        exercised: Number of options exercised in the period.
        forfeited: Number of options forfeited in the period.

    Returns:
        Net change (can be positive or negative).
    """
    return compute_net_activity(granted, exercised, forfeited)


@make_tool
def compute_year_end_balance_tool(opening_balance: int, net_activity: int) -> int:
    """Derive the 31-Dec balance from opening balance and net activity.

    Args:
        opening_balance: Balance at 1-Jan of the year.
        net_activity:    Net change during the year (granted − exercised − forfeited).

    Returns:
        Outstanding-option balance at 31-December.
    """
    return compute_year_end_balance(opening_balance, net_activity)


@make_tool
def percentage_change_tool(initial_value: int, final_value: int, precision: int = 1) -> str:
    """Return percentage change from *initial_value* to *final_value*.

    Args:
        initial_value: Starting numeric value.
        final_value:   Ending numeric value.
        precision:     Number of decimal places to round to (default 1).

    Returns:
        Percentage change formatted as a string with a trailing '%',
        e.g. "-21.5%".
    """
    return percentage_change(initial_value, final_value, precision)


# A deliberately superfluous tool to increase the action space
@make_tool
def get_intrinsic_value_of_options_tool(year: int, status: str = "outstanding") -> str:
    """Return the disclosed intrinsic value of the option pool (decoy).

    Args:
        year:   Fiscal year (e.g., 2008).
        status: Either "outstanding" or "exercisable". Defaults to "outstanding".

    Returns:
        A string such as "$66 million" when available, otherwise a generic
        message.
    """
    return get_intrinsic_value_of_options(year, status)


###############################################################################
#                            Agent construction                               #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a `ToolCallingAgent` wired to the domain tools.

    Args:
        model_name: Name / ID of the chat model (e.g., "gpt-3.5-turbo-0613").
        api_key:    API key for the model provider (can be *None* if the
                     environment already sets it).
        api_base:   Optional base URL for the API endpoint.

    Returns:
        Configured `ToolCallingAgent` instance.
    """

    tools = [
        get_opening_balance_tool,
        get_options_granted_tool,
        get_options_exercised_tool,
        get_options_forfeited_tool,
        compute_net_activity_tool,
        compute_year_end_balance_tool,
        percentage_change_tool,
        get_intrinsic_value_of_options_tool,  # decoy
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=llm,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )


###############################################################################
#                                   CLI                                       #
###############################################################################

def main() -> None:  # noqa: D401
    """Entry-point executed by the evaluation harness."""

    parser = argparse.ArgumentParser(description="Run the stock-options analytics agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="LLM provider API key")
    parser.add_argument("--api_base", default=None, help="LLM provider API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing agent reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
