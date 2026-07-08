import argparse
import json
import os
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation env provides it
    raise ImportError(
        "The 'smolagents' package is required at runtime. Install it with:  pip install smolagents"
    ) from exc

# ---------------------------------------------------------------------------
# Local imports – database generator & high-level Python helpers
# ---------------------------------------------------------------------------
from synthetic_db_generator_augmented import main as _build_augmented_db
from tools_augmented import (
    list_restructuring_programs,
    list_years_with_charges,
    get_charge_breakdown,
    sum_numbers,
    get_total_restructuring_charges,
    get_financial_metric,
    get_diluted_eps,
    get_operating_income,
    compute_square_ratio,
    multiply,
    round_to_single_decimal,
)

###############################################################################
# Ensure the SQLite database exists                                           #
###############################################################################
_DB_PATH = "synthetic_finance.db"  # must stay in sync with tools_augmented

def _ensure_db_exists() -> None:
    """Create / refresh the augmented SQLite database if it is missing."""
    if not os.path.exists(_DB_PATH):
        _build_augmented_db(_DB_PATH)

###############################################################################
# Wrap plain Python callables in smolagents-compatible Tool wrappers          #
###############################################################################
_tool_registry: List[Any] = []

def _register(fn):
    """Decorate *fn* with smolagents.tools.tool and track it inside registry."""
    wrapped = _make_tool(fn)
    _tool_registry.append(wrapped)
    return wrapped

# == Discovery helpers ========================================================

@_register
def list_restructuring_programs_tool() -> List[str]:
    """Return the names of every restructuring programme stored in the database.

    Returns:
        A list of programme names sorted alphabetically.
    """
    return list_restructuring_programs()


@_register
def list_years_with_charges_tool(program_name: str) -> List[int]:
    """List fiscal years that contain charge rows for *program_name*.

    Args:
        program_name: Exact name of the restructuring programme (case-sensitive).

    Returns:
        A sorted list of fiscal years (integers).
    """
    return list_years_with_charges(program_name)

# == Charge retrieval =========================================================

@_register
def get_charge_breakdown_tool(program_name: str, year: int) -> List[Tuple[str, float]]:
    """Return cost-category breakdown of charges for a programme/year.

    Args:
        program_name: Name of the restructuring programme.
        year: Fiscal year of interest (e.g. 2009).

    Returns:
        A list of tuples ``(category_name, amount_million)``.
    """
    return get_charge_breakdown(program_name, year)


@_register
def sum_numbers_tool(values: List[float]) -> float:
    """Return the arithmetic sum of *values*.

    Args:
        values: List of numeric values (floats or ints).

    Returns:
        Sum of the input numbers as a float.
    """
    return sum_numbers(values)


@_register
def get_total_restructuring_charges_tool(program_name: str, year: int) -> float:
    """Shortcut to obtain the *total* restructuring charges for a programme and year.

    Args:
        program_name: Name of the restructuring programme.
        year: Fiscal year (e.g. 2010).

    Returns:
        Total restructuring & integration charges (in million USD) as a float.
    """
    return get_total_restructuring_charges(program_name, year)

# == Financial metrics ========================================================

@_register
def get_financial_metric_tool(metric_name: str, year: int) -> float:
    """Retrieve an arbitrary financial metric for a given year.

    Args:
        metric_name: Metric key, e.g. ``"diluted_earnings_per_share"``.
        year: Fiscal year.

    Returns:
        Numeric value of the metric as a float.
    """
    return get_financial_metric(metric_name, year)


@_register
def get_diluted_eps_tool(year: int) -> float:
    """Return the diluted earnings-per-share (EPS) for *year*.

    Args:
        year: Fiscal year.

    Returns:
        Diluted EPS value as a float.
    """
    return get_diluted_eps(year)


@_register
def get_operating_income_tool(year: int) -> float:
    """Fetch operating income (in million USD) for *year* – distractor metric.

    Args:
        year: Fiscal year.

    Returns:
        Operating income as a float.
    """
    return get_operating_income(year)

# == Maths helpers ============================================================

@_register
def compute_square_ratio_tool(numerator: float, denominator: float) -> float:
    """Compute the square of a ratio: (numerator / denominator)².

    Args:
        numerator: Numerator of the ratio.
        denominator: Denominator of the ratio (must be non-zero).

    Returns:
        The squared ratio as a float.
    """
    return compute_square_ratio(numerator, denominator)


@_register
def multiply_tool(a: float, b: float) -> float:
    """Multiply two numbers.

    Args:
        a: First factor.
        b: Second factor.

    Returns:
        Product ``a × b``.
    """
    return multiply(a, b)


@_register
def round_to_single_decimal_tool(value: float) -> float:
    """Round *value* to a single decimal place.

    Args:
        value: Number to round.

    Returns:
        Rounded number with one decimal.
    """
    return round_to_single_decimal(value)

###############################################################################
# Build the Tool-Calling agent                                                #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tool registry."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=_tool_registry,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include intermediate reasoning & tool traces
        return_full_result=True,
    )
    return agent

###############################################################################
# CLI entry-point                                                             #
###############################################################################

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with agent reasoning & tool traces")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI-compatible API key")
    parser.add_argument("--api_base", default=None, help="OpenAI-compatible API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Make sure the database exists before any tool is called
    _ensure_db_exists()

    # 2️⃣  Read system prompt from file
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 3️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    # 4️⃣  Persist outputs
    Path(args.output).write_text(run_result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": run_result.output,
        "messages": run_result.messages,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
