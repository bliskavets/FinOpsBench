import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependency – smolagents ------------------------------------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the evaluation environment must have smolagents
    raise ImportError(
        "The `smolagents` package is required but not installed. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset) ------------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_bp_shifts,
    get_scenario_id_for_shift,
    list_years_for_scenario,
    get_core_interest_increase_mil,
    get_jv_interest_increase_mil,  # distracting but exposed
    calculate_average,
    list_debt_instruments,  # pure noise
)

###############################################################################
#                              Tool wrappers                                  #
###############################################################################
# Each helper is wrapped with the @tool decorator so the LLM can invoke it.    #
# Doc-strings follow the format expected by smolagents: every argument that    #
# appears in the signature is documented under an "Args:" section.            #
###############################################################################


@_tool
def list_available_bp_shifts_tool() -> List[int]:
    """Return every basis-point shift magnitude for which a scenario exists."""

    return list_available_bp_shifts()


@_tool
def get_scenario_id_for_shift_tool(bp_shift: int) -> int:
    """Resolve the internal *scenario identifier* for a given rate shift.

    Args:
        bp_shift: Magnitude of the parallel interest-rate shift in basis points
            (e.g. ``100``).

    Returns:
        Integer identifier that other tools use to reference this scenario.
    """

    return get_scenario_id_for_shift(bp_shift)


@_tool
def list_years_for_scenario_tool(scenario_id: int) -> List[int]:
    """List fiscal years that have data for the supplied scenario.

    Args:
        scenario_id: The identifier obtained from
            ``get_scenario_id_for_shift_tool``.

    Returns:
        A sorted list of years (e.g. ``[2010, 2011, 2012]``).
    """

    return list_years_for_scenario(scenario_id)


@_tool
def get_core_interest_increase_mil_tool(year: int, scenario_id: int) -> float:
    """Fetch the consolidated increase in annual interest cost (USD millions).

    Args:
        year: Fiscal year for which the sensitivity is requested (e.g. ``2011``).
        scenario_id: Identifier of the interest-rate scenario (see
            ``get_scenario_id_for_shift_tool``).

    Returns:
        Increase in *consolidated* interest expense expressed in millions.
    """

    return get_core_interest_increase_mil(year, scenario_id)


@_tool  # distractor – not required for the optimal plan
def get_jv_interest_increase_mil_tool(year: int, scenario_id: int) -> float:
    """Return the *joint-venture* portion of the interest-cost sensitivity.

    Args:
        year: Fiscal year.
        scenario_id: Scenario identifier.

    Returns:
        Joint-venture interest-expense impact in millions of USD.
    """

    return get_jv_interest_increase_mil(year, scenario_id)


@_tool
def calculate_average_tool(values: List[float]) -> float:
    """Compute the arithmetic mean of the supplied numeric values.

    Args:
        values: List of numbers to average (e.g. ``[12.3, 11.0]``).

    Returns:
        The average of the input numbers. Returns ``0.0`` for an empty list.
    """

    return calculate_average(values)


@_tool  # extra distraction
def list_debt_instruments_tool() -> List[str]:
    """List the names of various outstanding debt instruments (irrelevant).

    Provided solely to increase the search space for the agent; not needed for
    the correct solution.
    """

    return list_debt_instruments()


###############################################################################
#                           Agent construction                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to all wrappers defined above."""

    tool_objects = [
        list_available_bp_shifts_tool,
        get_scenario_id_for_shift_tool,
        list_years_for_scenario_tool,
        get_core_interest_increase_mil_tool,
        get_jv_interest_increase_mil_tool,  # distractor
        calculate_average_tool,
        list_debt_instruments_tool,  # distractor
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )


###############################################################################
#                              CLI entry-point                                #
###############################################################################

def main() -> None:
    """Run the agent with a system prompt and record the outputs."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning and tool-use history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")

    args = parser.parse_args()

    # 1️⃣  Read the system prompt that defines the task
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs – final answer & verbose trace
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_answer": result.output.strip(),
        "messages": [str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
