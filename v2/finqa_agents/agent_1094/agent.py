import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# third-party deps (provided by the evaluation environment)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via 'pip install smolagents'."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_report_years,
    list_company_segments,
    get_total_customers_for_segment,
    get_population_served_millions_for_segment,
    # optional / decoy helpers – they enlarge the search space
    list_states,
    get_state_level_customers,
    get_segment_revenue_millions,
)

###############################################################################
#                              TOOL  WRAPPERS
###############################################################################
# smolagents inspects the wrapped function's docstring in order to derive the
# JSON schema passed to the model.  Therefore **each parameter** must be
# documented under an "Args:" section.
###############################################################################


@_tool
def list_available_report_years_tool() -> List[int]:
    """Return every fiscal year for which at least one company-level segment
    summary exists.

    Returns:
        List[int]: All years (ascending).
    """

    return list_available_report_years()


@_tool
def list_company_segments_tool(year: int) -> List[str]:
    """Given a fiscal year, return the list of company segments for which a
    summary row exists.

    Args:
        year (int): Fiscal year of interest (e.g. 2014).

    Returns:
        List[str]: Segment names such as "regulated_businesses".
    """

    return list_company_segments(year)


@_tool
def get_total_customers_for_segment_tool(year: int, segment_name: str) -> int:
    """Return the total number of customers for *segment_name* in *year*.

    Args:
        year (int): Fiscal year (e.g. 2014).
        segment_name (str): Segment identifier (e.g. "regulated_businesses").

    Returns:
        int: Number of customers.
    """

    return get_total_customers_for_segment(year, segment_name)


@_tool
def get_population_served_millions_for_segment_tool(year: int, segment_name: str) -> float:
    """Return the population served, in millions, for the given company segment
    and year.

    Args:
        year (int): Fiscal year (e.g. 2014).
        segment_name (str): Segment identifier (e.g. "regulated_businesses").

    Returns:
        float: Population served (millions of people).
    """

    return get_population_served_millions_for_segment(year, segment_name)


# ----------------------- Decoy / supplementary tools -----------------------
@_tool
def list_states_tool() -> List[str]:
    """Return the list of U.S. state names present in the database.

    Returns:
        List[str]: State names in alphabetical order.
    """

    return list_states()


@_tool
def get_state_level_customers_tool(year: int, state_name: str) -> int:
    """Return the number of regulated-business customers for a *state* and *year*.

    Args:
        year (int): Fiscal year (e.g. 2014).
        state_name (str): Full state name (e.g. "New Jersey").

    Returns:
        int: Customer count for that state.
    """

    return get_state_level_customers(year, state_name)


@_tool
def get_segment_revenue_millions_tool(year: int, segment_name: str) -> float:
    """Return operating revenue (in millions) for the specified segment and year.

    Args:
        year (int): Fiscal year.
        segment_name (str): Segment identifier.

    Returns:
        float: Revenue in millions of USD.
    """

    return get_segment_revenue_millions(year, segment_name)

###############################################################################
#                       AGENT  CONSTRUCTION  HELPER
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure the ToolCallingAgent wired to all available tools.

    Args:
        model_name (str): Chat model identifier understood by smolagents.
        api_key (Optional[str]): API key, if required by the backend.
        api_base (Optional[str]): Custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent instance ready to be run.
    """

    tool_objects = [
        list_available_report_years_tool,
        list_company_segments_tool,
        get_total_customers_for_segment_tool,
        get_population_served_millions_for_segment_tool,
        # decoys below
        list_states_tool,
        get_state_level_customers_tool,
        get_segment_revenue_millions_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,  # generous yet bounded
        verbosity_level=20,  # capture full reasoning trace
        return_full_result=True,
    )
    return agent


###############################################################################
#                                CLI  ENTRY-POINT
###############################################################################

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the provided system prompt and store outputs."""

    parser = argparse.ArgumentParser(description="Run the American-Water QA agent (tool-calling).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run the agent
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    verbose_blob = {
        "output": final_answer,
        "messages": result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_blob, indent=2, default=str))


if __name__ == "__main__":
    main()
