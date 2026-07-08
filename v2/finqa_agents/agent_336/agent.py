import argparse
import json
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# External dependencies – provided by the evaluation harness
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – installed in the eval image
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_company_names,
    get_company_id,
    get_current_assets,
    get_current_liabilities,
    get_revenue,
    get_operating_income,  # decoy
    get_goodwill,          # decoy
    subtract,
    average,
    ratio,
    round_to_one_decimal,
)

# ---------------------------------------------------------------------------
#  Tool wrappers – every docstring fully documents *all* parameters so that
#  smolagents can generate the JSON schema without raising exceptions.
# ---------------------------------------------------------------------------


@_tool
def list_company_names_tool() -> List[str]:
    """Return the alphabetically-sorted list of company names in the database.

    Returns:
        List[str]: A sorted list of human-readable company names.
    """
    return list_company_names()


@_tool
def get_company_id_tool(name: str) -> int:  # noqa: D401
    """Map a company *name* to its internal numeric identifier.

    Args:
        name (str): Human-readable company name.  The lookup is case-insensitive.

    Returns:
        int: The unique ``company_id`` corresponding to *name*.
    """
    return get_company_id(name)


@_tool
def get_current_assets_tool(company_id: int, year: int) -> int:  # noqa: D401
    """Retrieve current-assets balance.

    Args:
        company_id (int): Numeric identifier of the company.
        year (int): Fiscal year (e.g. ``2015``).

    Returns:
        int: Current assets *in millions of USD* for the requested year.
    """
    return get_current_assets(company_id, year)


@_tool
def get_current_liabilities_tool(company_id: int, year: int) -> int:  # noqa: D401
    """Retrieve current-liabilities balance.

    Args:
        company_id (int): Numeric identifier of the company.
        year (int): Fiscal year (e.g. ``2015``).

    Returns:
        int: Current liabilities *in millions of USD* for the requested year.
    """
    return get_current_liabilities(company_id, year)


# ---------------------------------------------------------------------------
#  Noise / distraction data-fetching tools (not required for the optimal plan)
# ---------------------------------------------------------------------------


@_tool
def get_revenue_tool(company_id: int, year: int) -> int:
    """Return revenue for a company-year pair.

    Args:
        company_id (int): Numeric identifier of the company.
        year (int): Fiscal year.

    Returns:
        int: Revenue in millions of USD.
    """
    return get_revenue(company_id, year)


@_tool
def get_operating_income_tool(company_id: int, year: int) -> int:
    """Return operating income (mostly a red herring).

    Args:
        company_id (int): Numeric identifier of the company.
        year (int): Fiscal year.

    Returns:
        int: Operating income in millions of USD.
    """
    return get_operating_income(company_id, year)


@_tool
def get_goodwill_tool(company_id: int, year: int) -> int:
    """Return goodwill balance (irrelevant to the main task).

    Args:
        company_id (int): Numeric identifier of the company.
        year (int): Fiscal year.

    Returns:
        int: Goodwill in millions of USD.
    """
    return get_goodwill(company_id, year)


# ---------------------------------------------------------------------------
#  Generic arithmetic helpers – keep the reasoning multi-hop
# ---------------------------------------------------------------------------


@_tool
def subtract_tool(minuend: float, subtrahend: float) -> float:
    """Compute *minuend − subtrahend*.

    Args:
        minuend (float): Value from which *subtrahend* is deducted.
        subtrahend (float): Value to subtract.

    Returns:
        float: The arithmetic difference.
    """
    return subtract(minuend, subtrahend)


@_tool
def average_tool(values: List[float]) -> float:
    """Return the arithmetic mean of *values*.

    Args:
        values (List[float]): Sequence of numeric values.  Must not be empty.

    Returns:
        float: The arithmetic mean.
    """
    return average(values)


@_tool
def ratio_tool(numerator: float, denominator: float) -> float:
    """Compute *numerator / denominator*.

    Args:
        numerator (float): Numerator of the fraction.
        denominator (float): Denominator of the fraction (must not be zero).

    Returns:
        float: The division result.
    """
    return ratio(numerator, denominator)


@_tool
def round_to_one_decimal_tool(value: float) -> float:
    """Round *value* to one decimal place.

    Args:
        value (float): Number to round.

    Returns:
        float: Rounded value with a single digit after the decimal point.
    """
    return round_to_one_decimal(value)


# List of all exposed tools
TOOLS: List[Tool] = [
    list_company_names_tool,
    get_company_id_tool,
    get_current_assets_tool,
    get_current_liabilities_tool,
    # Noise tools
    get_revenue_tool,
    get_operating_income_tool,
    get_goodwill_tool,
    # Math helpers
    subtract_tool,
    average_tool,
    ratio_tool,
    round_to_one_decimal_tool,
]


# ---------------------------------------------------------------------------
#  Agent builder
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a ToolCallingAgent wired to *TOOLS* and the requested LLM model.

    Args:
        model_name (str): OpenAI-compatible chat model (e.g. ``gpt-3.5-turbo-0613``).
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Custom base URL for OpenAI-compatible endpoints.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=TOOLS,
        model=model,
        max_steps=12,       # reference plan needs ~8 steps – give the agent headroom
        verbosity_level=20, # keep rich trace for debugging
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
#  CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401 – imperative CLI style
    """Run the tool-calling agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI-compatible base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [m.__dict__ if hasattr(m, "__dict__") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
