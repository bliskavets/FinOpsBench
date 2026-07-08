import argparse
import json
from pathlib import Path
from typing import List, Tuple, Optional

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _register_tool
except ImportError as exc:  # pragma: no cover – available in evaluation env
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_last_n_fiscal_years,
    get_period_id_by_year,
    get_measure_amount,
    convert_millions_to_billions,
    get_collateral_total_for_year,   # distraction
    list_noise_measures_for_year,    # distraction
)

# ---------------------------------------------------------------------------
# Wrapper functions exposed to the LLM (must include type hints!)
# ---------------------------------------------------------------------------

@_register_tool
def list_last_n_fiscal_years_tool(n: int = 4) -> List[int]:
    """Return the most recent *n* fiscal years stored in the database.

    Args:
        n: Number of fiscal years to return (default: 4).  Years are sorted in
           descending order, e.g. ``[2010, 2009, 2008, 2007]``.
    Returns:
        A list of fiscal-year integers.
    """
    return list_last_n_fiscal_years(n)


@_register_tool
def get_period_id_by_year_tool(year: int) -> int:
    """Translate a fiscal year into its internal *period_id*.

    Args:
        year: Fiscal year (e.g. 2010).
    Returns:
        The internal reporting-period identifier.
    """
    return get_period_id_by_year(year)


@_register_tool
def get_measure_amount_tool(period_id: int, measure_type: str) -> int:
    """Fetch the monetary amount (in millions) for a specific measure.

    Args:
        period_id: Reporting-period identifier obtained from
            ``get_period_id_by_year_tool``.
        measure_type: Risk-measure name (e.g. ``"carrying_value"``).
    Returns:
        Amount (millions of USD) corresponding to the measure.
    """
    return get_measure_amount(period_id, measure_type)


@_register_tool
def convert_millions_to_billions_tool(value_millions: float) -> float:
    """Convert a monetary figure from millions to billions.

    Args:
        value_millions: Value expressed in millions.
    Returns:
        Same value in billions.
    """
    return convert_millions_to_billions(value_millions)


@_register_tool
def get_collateral_total_for_year_tool(year: int, direction: str = "received") -> int:
    """Return total collateral flows (in millions) for the given year.

    Args:
        year: Fiscal year.
        direction: Either ``"received"`` or ``"posted"`` (case-insensitive).
    Returns:
        Total collateral amount (millions) for the chosen direction.
    """
    return get_collateral_total_for_year(year, direction)


@_register_tool
def list_noise_measures_for_year_tool(year: int) -> List[Tuple[str, int]]:
    """List *non-carrying-value* risk measures for the supplied year.

    Args:
        year: Fiscal year to query.
    Returns:
        A list of tuples ``(measure_name, amount_millions)``.
    """
    return list_noise_measures_for_year(year)

# ---------------------------------------------------------------------------
# Helper to construct the agent instance
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create and return a ToolCallingAgent wired to our wrappers."""

    tool_objects = [
        list_last_n_fiscal_years_tool,
        get_period_id_by_year_tool,
        get_measure_amount_tool,
        convert_millions_to_billions_tool,
        # decoys
        get_collateral_total_for_year_tool,
        list_noise_measures_for_year_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=1,
        return_full_result=True,
    )

# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM-powered agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent’s final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if needed)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)

    final_answer: str = agent_result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": agent_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, default=str, indent=2))


if __name__ == "__main__":
    main()