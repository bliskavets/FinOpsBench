import argparse
import json
from pathlib import Path
from typing import List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency: smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required but not installed. Install it via\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from our augmented toolbox.
# ---------------------------------------------------------------------------
from tools_augmented import (
    fetch_company_id_by_name,
    fetch_baseline_net_revenue,
    fetch_revenue_adjustments,
    sum_amounts,
    compute_percentage_change,
    fetch_supplementary_metric,  # distractor
)

# ---------------------------------------------------------------------------
# Wrap each helper with smolagents' `tool` decorator **with complete docstrings**
# so that JSON schemas for the arguments can be generated.
# ---------------------------------------------------------------------------


@_make_tool
def fetch_company_id_by_name_tool(name: str) -> Optional[int]:
    """Look up a company by its *name* and return the internal identifier.

    Args:
        name (str): Company name (case-insensitive match).

    Returns:
        Optional[int]: The numeric ``company_id`` if the company exists, otherwise
            ``None``.
    """
    return fetch_company_id_by_name(name)


@_make_tool
def fetch_baseline_net_revenue_tool(company_id: int, year: int) -> Optional[float]:
    """Retrieve the *baseline* net-revenue figure for a company/year pair.

    Args:
        company_id (int): The primary-key identifier returned by
            ``fetch_company_id_by_name_tool``.
        year (int): Fiscal year (e.g., ``2003``).

    Returns:
        Optional[float]: Net revenue expressed in *millions* of USD, or ``None``
            if no row is found.
    """
    return fetch_baseline_net_revenue(company_id, year)


@_make_tool
def fetch_revenue_adjustments_tool(company_id: int, year: int) -> List[Tuple[str, float]]:
    """Obtain the list of revenue-adjustment entries for the given year.

    Args:
        company_id (int): Identifier of the company.
        year (int): Fiscal year whose adjustments are requested.

    Returns:
        List[Tuple[str, float]]: Each tuple contains ``(label, amount)`` where
            *amount* is expressed in millions of USD.
    """
    return fetch_revenue_adjustments(company_id, year)


@_make_tool
def sum_amounts_tool(amounts: List[float]) -> float:
    """Return the arithmetic sum of a list of numbers.

    Args:
        amounts (List[float]): A list of numeric values.

    Returns:
        float: The sum of the values. If the list is empty the result is ``0.0``.
    """
    return sum_amounts(amounts)


@_make_tool
def compute_percentage_change_tool(old_value: float, new_value: float, precision: int = 1) -> str:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        old_value (float): Baseline value (denominator).
        new_value (float): Comparison value (numerator).
        precision (int, optional): Number of decimal places to include in the
            returned percentage string. Defaults to ``1``.

    Returns:
        str: Formatted percentage string, e.g., ``"0.1%"``.
    """
    return compute_percentage_change(old_value, new_value, precision)


# A distractor tool – available but *not* required for the optimal reasoning path.
@_make_tool
def fetch_supplementary_metric_tool(company_id: int, year: int, metric_name: str) -> Optional[float]:
    """Fetch an auxiliary financial metric (irrelevant to the main task).

    Args:
        company_id (int): Company identifier.
        year (int): Fiscal year.
        metric_name (str): Name of the supplementary metric, e.g., ``"EBITDA"``.

    Returns:
        Optional[float]: Metric value if present, otherwise ``None``.
    """
    return fetch_supplementary_metric(company_id, year, metric_name)


# ---------------------------------------------------------------------------
# Helper to assemble a ToolCallingAgent wired to the wrapped tools.
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a ``ToolCallingAgent`` instance.

    Args:
        model_name (str): The chat model to employ (e.g., ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the LLM provider.
        api_base (Optional[str]): Optional custom base URL for the API.

    Returns:
        ToolCallingAgent: Configured agent ready to ``run(prompt)``.
    """

    tools = [
        fetch_company_id_by_name_tool,
        fetch_baseline_net_revenue_tool,
        fetch_revenue_adjustments_tool,
        sum_amounts_tool,
        compute_percentage_change_tool,
        fetch_supplementary_metric_tool,  # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,            # ample budget (optimal plan needs < 6)
        verbosity_level=20,      # include reasoning trace in verbose output
        return_full_result=True, # required for debugging
    )


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    """Execute the agent with the provided system prompt and capture outputs."""

    parser = argparse.ArgumentParser(description="Run the Entergy net-revenue growth-rate agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for the full agent trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name to use")
    parser.add_argument("--api_key", default=None, help="API key for the model provider")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build agent & run it
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    # Verbose file contains final answer + full message history for debugging
    Path(args.output_verbose).write_text(
        json.dumps(
            {
                "final_answer": final_answer,
                "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
