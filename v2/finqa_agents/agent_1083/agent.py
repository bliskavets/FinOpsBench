import argparse
import json
from pathlib import Path
from typing import List, Dict, Any, Optional

# ---------------------------------------------------------------------------
# Ensure the *augmented* database exists so every tool has data to query.
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import build_database  # noqa: E402

DB_PATH = Path("synthetic_finance.db")
build_database(DB_PATH)

# ---------------------------------------------------------------------------
# Domain-level helper functions coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    get_company_total_mw,
    list_company_totals,
    get_company_energy_breakdown,
    sum_numbers,
    calculate_percentage,
    format_as_percentage,
)

# ---------------------------------------------------------------------------
# smolagents imports – wrapped in a try/except so that helpful message is
# emitted if the library is missing from the runtime environment.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with 'pip install smolagents'."
    ) from exc

###############################################################################
#                       1.  Tool wrappers with type hints                     #
###############################################################################

@_tool
def get_company_total_mw_tool(company_name: str, year: int = 2008) -> float:
    """Return the **owned & leased capability** (MW) for *one* company.

    Args:
        company_name: Exact name of the company (case-insensitive), e.g.
            "Entergy Louisiana".
        year: Fiscal year to query (defaults to **2008**).

    Returns:
        The capability figure in megawatts (float).
    """
    return get_company_total_mw(company_name, year)


@_tool
def list_company_totals_tool(year: int = 2008, include_aggregate: bool = False) -> list:  # noqa: D401,E501
    """List every company's total capability (MW) for a given year.

    Args:
        year: Fiscal year to inspect (default **2008**).
        include_aggregate: If *True* also include the special row named
            "total" that stores the pre-computed system aggregate.

    Returns:
        A list of ``(company_name, total_mw)`` tuples.
    """
    return list_company_totals(year, include_aggregate)


@_tool
def get_company_energy_breakdown_tool(company_name: str, year: int = 2008) -> dict:
    """Return a company's capability split by energy source (MW).

    Args:
        company_name: Exact name of the company (case-insensitive).
        year: Fiscal year to query (default **2008**).

    Returns:
        Dictionary mapping energy-source codes (e.g. "nuclear") to MW figures.
    """
    return get_company_energy_breakdown(company_name, year)


@_tool
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        values: List of numeric values (int/float).

    Returns:
        Sum of the supplied numbers.
    """
    return sum_numbers(values)


@_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 1) -> float:
    """Compute a percentage and round it.

    Args:
        part: Numerator of the ratio.
        whole: Denominator of the ratio.
        decimals: Decimal places to round to (default 1).

    Returns:
        Percentage value rounded to the requested precision.
    """
    return calculate_percentage(part, whole, decimals)


@_tool
def format_as_percentage_tool(value: float, decimals: int = 1) -> str:
    """Format *value* as a percent string, e.g. "26.5%".

    Args:
        value: Numeric percentage (e.g. 26.5).
        decimals: Decimal places to include (default 1).

    Returns:
        Percentage string with trailing "%" sign.
    """
    return format_as_percentage(value, decimals)


# Collection of Tool objects – handy when constructing the agent
_TOOL_OBJECTS = [
    get_company_total_mw_tool,
    list_company_totals_tool,
    get_company_energy_breakdown_tool,   # optional / distraction
    sum_numbers_tool,
    calculate_percentage_tool,
    format_as_percentage_tool,
]

###############################################################################
#                           2.  Agent constructor                             #
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and configure a smolagents ToolCallingAgent.

    Args:
        model_name: Chat-model identifier, e.g. "gpt-3.5-turbo-0613".
        api_key: API key for the model provider (can be ``None`` if the key is
            exposed via environment variables).
        api_base: Optional custom base URL for the provider endpoint.

    Returns:
        A ready-to-run ``ToolCallingAgent`` instance wired to our tools.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_TOOL_OBJECTS,
        model=model,
        max_steps=12,       # finite reasoning budget
        verbosity_level=20, # emit detailed trace useful for debugging
        return_full_result=True,
    )
    return agent

###############################################################################
#                               3.  CLI entry                                 #
###############################################################################

def main():  # pragma: no cover
    parser = argparse.ArgumentParser(description="Run the Entergy capability QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's full reasoning & tool-call trace.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional).")

    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # 1️⃣  Read the system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------------------
    # 2️⃣  Build and invoke the agent
    # ---------------------------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    # ---------------------------------------------------------------------
    # 3️⃣  Persist outputs – plain answer and verbose trace
    # ---------------------------------------------------------------------
    Path(args.output).write_text(result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "output": result.output,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
