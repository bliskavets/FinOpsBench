import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency :  smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as make_tool
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover – will be available in eval env
    raise ImportError(
        "The 'smolagents' package is required to run the agent.\n"
        "Install with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers from our augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_segment_id,
    get_region_id,
    get_fiscal_year_id,
    get_sales_raw,
    normalize_sales_to_billions,
    compute_percentage,
    list_segments,
    get_total_sales_for_region,
    get_random_motivational_quote,
)

# ---------------------------------------------------------------------------
#  Wrapper helpers – each exposed as a *smolagents* Tool
#  NOTE:  Every docstring explicitly documents **all** parameters so that
#  smolagents can auto-derive the JSON schema without errors.
# ---------------------------------------------------------------------------


@make_tool
def get_segment_id_tool(segment_name: str) -> int:
    """Return the internal ID for a business segment.

    Args:
        segment_name: Exact textual name of the segment (e.g. "Industrial Packaging").

    Returns:
        Integer identifier that uniquely represents the requested segment inside
        the database.
    """
    return get_segment_id(segment_name)


@make_tool
def get_region_id_tool(region_name: str) -> int:
    """Return the internal ID for a geographic region.

    Args:
        region_name: Exact textual name of the region (e.g. "North America", "Global").

    Returns:
        Integer identifier for the specified region.
    """
    return get_region_id(region_name)


@make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Return the internal ID for a fiscal year.

    Args:
        year: Four-digit fiscal year (e.g. 2011).

    Returns:
        Integer identifier for the fiscal year.
    """
    return get_fiscal_year_id(year)


@make_tool
def get_sales_raw_tool(segment_id: int, region_id: int, fiscal_year_id: int) -> List[float]:
    """Return the raw sales record for a given (segment, region, year).

    Args:
        segment_id: Internal ID obtained from ``get_segment_id_tool``.
        region_id:  Internal ID obtained from ``get_region_id_tool``.
        fiscal_year_id: Internal ID obtained from ``get_fiscal_year_id_tool``.

    Returns:
        A two-element list ``[amount, unit_multiplier]`` where:
            • amount – numeric value stored in the DB;
            • unit_multiplier – factor to convert the stored *amount* into billions
              of USD (``1``   → already billions; ``1_000`` → value is in millions).
    """
    amount, unit = get_sales_raw(segment_id, region_id, fiscal_year_id)
    # smolagents insists on JSON-serialisable values; list ok, tuple not
    return [amount, unit]


@make_tool
def normalize_sales_to_billions_tool(amount: float, unit_multiplier: int) -> float:
    """Convert a raw sales amount to billions of USD.

    Args:
        amount: Numeric sales amount retrieved from the DB.
        unit_multiplier: Multiplier that indicates the scale of *amount*.
            • 1      → amount already in billions.
            • 1_000  → amount is in millions (divide by 1_000).

    Returns:
        The sales amount expressed in billions of USD (float).
    """
    return normalize_sales_to_billions(amount, unit_multiplier)


@make_tool
def compute_percentage_tool(part: float, whole: float) -> int:
    """Compute a percentage representation.

    Args:
        part:  Numerator value.
        whole: Denominator value (must be non-zero).

    Returns:
        Integer percentage (rounded to the nearest whole number) indicating what
        fraction *part* is of *whole*.
    """
    return compute_percentage(part, whole)


# ---------------------------------------------------------------------------
#  Optional / exploratory tools – not needed for the optimal plan
# ---------------------------------------------------------------------------


@make_tool
def list_segments_tool() -> List[str]:
    """Return all segment names present in the database.

    Args:
        None

    Returns:
        A list of strings – each the name of a business segment.
    """
    return list_segments()


@make_tool
def get_total_sales_for_region_tool(region_name: str, year: int) -> float:
    """Return combined sales for *all* segments in a region & year (billions).

    Args:
        region_name: Name of the geographic region (e.g. "Europe").
        year:        Fiscal year (e.g. 2019).

    Returns:
        Total sales across all segments for the specified region and year,
        expressed in billions of USD.
    """
    return get_total_sales_for_region(region_name, year)


@make_tool
def get_random_motivational_quote_tool() -> str:
    """Return a random motivational quote (fun but irrelevant).

    Args:
        None

    Returns:
        A short motivational quote string.
    """
    return get_random_motivational_quote()


# ---------------------------------------------------------------------------
#  Helper: build the ToolCallingAgent wired to our tools
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a smolagents.ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key:    API key for the provider (may be ``None`` if not required).
        api_base:   Custom base URL for the API endpoint (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready to process the system prompt.
    """

    tool_objects = [
        get_segment_id_tool,
        get_region_id_tool,
        get_fiscal_year_id_tool,
        get_sales_raw_tool,
        normalize_sales_to_billions_tool,
        compute_percentage_tool,
        # Exploratory / decoy tools
        list_segments_tool,
        get_total_sales_for_region_tool,
        get_random_motivational_quote_tool,
    ]

    llm = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tool_objects,
        model=llm,
        max_steps=12,
        verbosity_level=1,
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
#  CLI entry-point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="Run the financial QA Tool-Calling agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool-call history",
    )
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_dict = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_dict, indent=2))


if __name__ == "__main__":
    main()
