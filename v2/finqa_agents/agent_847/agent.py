import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

from smolagents import ToolCallingAgent
from smolagents.models import OpenAIModel
from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Domain-specific tool functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_refineries,
    list_product_groups,
    get_product_volume,
    get_quarterly_sales_prices,
    compute_simple_average,
    get_yearly_total_volume_from_table,
    get_random_trivia,
)

###############################################################################
#                           Tool wrapper definitions                          #
###############################################################################
#  Every tool is wrapped with `@_make_tool` so that *smolagents* can discover  #
#  it and expose the correct JSON schema to the underlying LLM.               #
###############################################################################

@_make_tool
def list_refineries_tool() -> List[str]:
    """Return the names of all refineries stored in the dataset.

    Returns:
        A list containing the refinery names.
    """
    return list_refineries()


@_make_tool
def list_product_groups_tool() -> List[str]:
    """Return the textual names of every refined-product group.

    Returns:
        A list of product-group names (e.g. "Gasoline").
    """
    return list_product_groups()


@_make_tool
def get_product_volume_tool(refinery: str, product_group: str, year: int) -> int:
    """Return the average daily volume for a single refinery & product group.

    Args:
        refinery: Name of the refinery (e.g. "Robinson").
        product_group: Product group (e.g. "Gasoline").
        year: Calendar year of interest (e.g. 2008).

    Returns:
        Average daily volume expressed in *thousand barrels per day* (kbd).
    """
    return get_product_volume(refinery, product_group, year)


@_make_tool
def get_quarterly_sales_prices_tool(year: int) -> List[float]:
    """Fetch the four quarterly average sales prices for a given year.

    Args:
        year: Calendar year (e.g. 2008).

    Returns:
        A list with exactly four floats representing Q1–Q4 prices in USD/bbl.
    """
    return get_quarterly_sales_prices(year)


@_make_tool
def compute_simple_average_tool(numbers: List[float]) -> float:
    """Compute the arithmetic mean of *numbers*.

    Args:
        numbers: List of numeric values.

    Returns:
        Arithmetic mean as a float.
    """
    return compute_simple_average(numbers)


@_make_tool
def get_yearly_total_volume_from_table_tool(year: int) -> int:
    """Return the pre-aggregated total refined-product volume for *year*.

    Args:
        year: Calendar year (e.g. 2008).

    Returns:
        Total refined-product volume in thousand barrels per day (kbd).
    """
    return get_yearly_total_volume_from_table(year)


@_make_tool
def get_random_trivia_tool() -> str:
    """Return a random piece of refinery-related trivia (distraction).

    Returns:
        A human-readable trivia string.
    """
    return get_random_trivia()

###############################################################################
#                          Agent construction helper                          #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools."""

    tool_objs = [
        list_refineries_tool,
        list_product_groups_tool,
        get_product_volume_tool,
        get_quarterly_sales_prices_tool,
        compute_simple_average_tool,
        get_yearly_total_volume_from_table_tool,
        get_random_trivia_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objs,
        model=model,
        max_steps=12,       # Allow ample reasoning budget
        verbosity_level=20, # Capture intermediate messages for debugging
        return_full_result=True,
    )

###############################################################################
#                              Utility helpers                                #
###############################################################################

def _serialize_messages(messages: List[Any]) -> List[Dict[str, str]]:
    """Convert ChatMessage (or similar) objects to JSON-serialisable dicts."""
    serialised: List[Dict[str, str]] = []
    for m in messages:
        # ChatMessage objects from *smolagents* expose `.role` & `.content`
        role = getattr(m, "role", "unknown")
        content = getattr(m, "content", str(m))
        serialised.append({"role": role, "content": content})
    return serialised

###############################################################################
#                         Command-line entry-point                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the MRO refined-products QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist the plain answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # 4️⃣  Persist verbose artefacts in a JSON-serialisable form
    verbose_payload = {
        "output": final_answer,
        "messages": _serialize_messages(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
