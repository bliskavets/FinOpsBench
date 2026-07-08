import argparse
import json
from pathlib import Path
from typing import List, Optional

from smolagents import ToolCallingAgent  # type: ignore
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as _tool  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_benchmark_id_by_name,
    get_price_cents,
    convert_cents_to_dollars,
    calculate_percentage_change,
    list_benchmarks_by_category,
    get_regional_demand_index,
)

# ---------------------------------------------------------------------------
# Wrap helper functions as smolagents Tool objects
# ---------------------------------------------------------------------------


@_tool
def get_benchmark_id_by_name_tool(benchmark_name: str) -> int:
    """Return the unique identifier for *benchmark_name*.

    Args:
        benchmark_name: Exact commodity benchmark name (e.g. "wti crude oil").

    Returns:
        Integer ID used internally by the database for the given benchmark.
    """
    return get_benchmark_id_by_name(benchmark_name)


@_tool
def get_price_cents_tool(benchmark_id: int, year: int) -> int:
    """Return the average yearly price **in U.S. cents**.

    Args:
        benchmark_id: Internal identifier obtained from ``get_benchmark_id_by_name``.
        year: Calendar year for which the average price is requested (e.g. 2012).

    Returns:
        Average price expressed in cents.
    """
    return get_price_cents(benchmark_id, year)


@_tool
def convert_cents_to_dollars_tool(price_cents: int) -> float:
    """Convert a price from cents to dollars.

    Args:
        price_cents: Price expressed in cents (e.g. 9415).

    Returns:
        Price expressed in U.S. dollars (e.g. 94.15).
    """
    return convert_cents_to_dollars(price_cents)


@_tool
def calculate_percentage_change_tool(start_price: float, end_price: float) -> float:
    """Calculate the percentage change from *start_price* to *end_price*.

    Args:
        start_price: Starting value (e.g. 79.61).
        end_price:   Ending value (e.g. 94.15).

    Returns:
        Percentage change, positive for increases and negative for decreases.
    """
    return calculate_percentage_change(start_price, end_price)


# -----------------------  Optional / decoy tools  -------------------------
@_tool
def list_benchmarks_by_category_tool(category: str) -> List[str]:
    """List all benchmark names belonging to *category*.

    Args:
        category: Commodity category such as "crude" or "gas".

    Returns:
        A list of benchmark names that fall under the specified category.
    """
    return list_benchmarks_by_category(category)


@_tool
def get_regional_demand_index_tool(region: str, year: int) -> float:
    """Retrieve the synthetic regional demand index (decoy).

    Args:
        region: Region code (e.g. "EMEA").
        year:   Calendar year.

    Returns:
        Synthetic demand index value.
    """
    return get_regional_demand_index(region, year)


# ---------------------------------------------------------------------------
# Utility for building the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""

    tool_objects = [
        get_benchmark_id_by_name_tool,
        get_price_cents_tool,
        convert_cents_to_dollars_tool,
        calculate_percentage_change_tool,
        list_benchmarks_by_category_tool,
        get_regional_demand_index_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL, if any")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "final_answer": final_answer,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
