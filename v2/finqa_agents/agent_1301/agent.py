import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party – smolagents (available in the evaluation runtime)               
# ---------------------------------------------------------------------------
from smolagents.models import OpenAIModel  # type: ignore
from smolagents import Tool, ToolCallingAgent  # type: ignore
from smolagents.tools import tool as _tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific logic (augmented tool-layer)                               
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_entity_id,
    fetch_cumulative_return_for_entity,
    compute_roi,
    format_percentage,
    list_entities_in_sector,
    fetch_benchmark_id,
    fetch_cumulative_return_for_benchmark,
)

###############################################################################
#                            TOOL WRAPPERS                                    #
###############################################################################
# We expose the Python functions above as *JSON-callable* tools for the LLM.  #
# The smolagents @tool decorator turns an ordinary function into a Tool       #
# object.  **Every argument needs a docstring description** – otherwise the   #
# library cannot auto-generate the JSON schema (the root cause of the crash   #
# we are fixing now).                                                         #
###############################################################################


@_tool
def fetch_entity_id_tool(entity_name: str) -> int:  # noqa: D401 – imperative style OK
    """Return the internal identifier of a company.

    Args:
        entity_name: The official company name (case-insensitive), e.g.
            "State Street Corporation".

    Returns:
        The integer primary-key (``entity_id``) from the ``entities`` table.
    """
    return fetch_entity_id(entity_name)


@_tool
def fetch_cumulative_return_for_entity_tool(entity_id: int, year: int) -> float:  # noqa: D401
    """Get the cumulative shareholder-return for a company in a given year.

    Args:
        entity_id: The numeric identifier obtained from ``fetch_entity_id``.
        year: The calendar year of interest (e.g., ``2009``).

    Returns:
        The cumulative value (base = 100) for the specified *entity/year* pair.
    """
    return fetch_cumulative_return_for_entity(entity_id, year)


@_tool
def compute_roi_tool(initial_value: float, final_value: float) -> float:  # noqa: D401
    """Compute the ROI percentage between two monetary values.

    Args:
        initial_value: Starting amount (e.g., 100.0).
        final_value: Ending amount (e.g., 55.0).

    Returns:
        ROI expressed as a percentage.  For example, -45.0 means a 45 % loss.
    """
    return compute_roi(initial_value, final_value)


@_tool
def format_percentage_tool(value: float, decimals: int = 1) -> str:  # noqa: D401
    """Format a numeric percentage by rounding and appending '%'.

    Args:
        value: The raw percentage value to format (e.g., -45.0).
        decimals: Number of decimal places to keep (default: 1).

    Returns:
        A string such as "-45.0%".
    """
    return format_percentage(value, decimals)

# -------------------------- Optional / distractor tools ---------------------


@_tool
def list_entities_in_sector_tool(sector: str) -> List[str]:  # noqa: D401
    """List all companies whose recorded sector matches *sector*.

    Args:
        sector: Sector name, case-insensitive (e.g., "Banking").

    Returns:
        A list of company names that belong to the requested sector.
    """
    return list_entities_in_sector(sector)


@_tool
def fetch_benchmark_id_tool(benchmark_name: str) -> int:  # noqa: D401
    """Return the internal id for a benchmark index.

    Args:
        benchmark_name: Official name of the benchmark (case-insensitive),
            for example "S&P 500 Index".

    Returns:
        The integer ``benchmark_id`` in the ``benchmarks`` table.
    """
    return fetch_benchmark_id(benchmark_name)


@_tool
def fetch_cumulative_return_for_benchmark_tool(benchmark_id: int, year: int) -> float:  # noqa: D401
    """Retrieve the cumulative value for a benchmark in a specific year.

    Args:
        benchmark_id: Identifier obtained from ``fetch_benchmark_id``.
        year: Calendar year of interest.

    Returns:
        The cumulative return figure (base = 100) for the benchmark/year pair.
    """
    return fetch_cumulative_return_for_benchmark(benchmark_id, year)

###############################################################################
#                          AGENT FACTORY                                      #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our toolset."""

    tool_objs: List[Tool] = [
        fetch_entity_id_tool,
        fetch_cumulative_return_for_entity_tool,
        compute_roi_tool,
        format_percentage_tool,
        # Supplementary tools – serve as distractors
        list_entities_in_sector_tool,
        fetch_benchmark_id_tool,
        fetch_cumulative_return_for_benchmark_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,           # allow for a multi-hop chain
        verbosity_level=20,     # capture reasoning for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
#                               CLI                                           #
###############################################################################


def main() -> None:  # noqa: D401 – imperative description acceptable
    """Run the agent, save the final answer and the verbose reasoning trace."""

    parser = argparse.ArgumentParser(description="Run the ROI question-answering agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer to")
    parser.add_argument("--output_verbose", required=True, help="JSON file to store the full reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / Azure chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if required by the backend)")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (for Azure / local proxies)")
    args = parser.parse_args()

    # 1️⃣  Load the system prompt provided by the evaluation harness
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist results (answer + full trace)
    Path(args.output).write_text(result.output.strip())

    verbose_payload = {
        "final_output": result.output,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()