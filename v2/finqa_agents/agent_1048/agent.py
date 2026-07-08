import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it with\n"
        "    pip install smolagents\n"
        "before executing this script."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from the augmented toolset)
# ---------------------------------------------------------------------------
import tools_augmented as ta

# ---------------------------------------------------------------------------
# Tool wrappers – expose the DB abstractions to the language-model agent
# ---------------------------------------------------------------------------

@_make_tool
def list_available_metrics_tool() -> List[str]:
    """Return every metric name stored in the finance database."""
    return ta.list_available_metrics()


@_make_tool
def list_fiscal_years_for_metric_tool(metric_name: str) -> List[int]:
    """List the fiscal years for which *metric_name* has a stored value.

    Args:
        metric_name: The exact metric identifier as returned by
            ``list_available_metrics_tool``.

    Returns:
        A list of fiscal years (e.g., ``[2018, 2017, 2016]``).
    """
    return ta.list_fiscal_years_for_metric(metric_name)


@_make_tool
def get_metric_amount_tool(metric_name: str, fiscal_year: int) -> float:
    """Return the numeric amount recorded for *metric_name* in *fiscal_year*.

    Args:
        metric_name: The metric identifier you want a value for.
        fiscal_year: The fiscal year (calendar year) of interest, e.g. ``2017``.

    Returns:
        The value stored in the database (typically in USD millions).
    """
    return ta.get_metric_amount(metric_name, fiscal_year)


@_make_tool
def get_stock_based_compensation_tool(year: int) -> float:
    """Pre-tax stock-based compensation expense for *year*.

    Args:
        year: Fiscal year (e.g., 2016).

    Returns:
        Stock-based compensation expense (USD millions).
    """
    return ta.get_stock_based_compensation(year)


@_make_tool
def get_income_tax_benefit_on_stock_comp_tool(year: int) -> float:
    """Income-tax benefit related to stock-based compensation for *year*.

    Args:
        year: Fiscal year (e.g., 2016).

    Returns:
        The income-tax benefit (typically a negative number, USD millions).
    """
    return ta.get_income_tax_benefit_on_stock_comp(year)


# A distraction / non-essential tool ------------------------------------------------
@_make_tool
def get_marketing_tax_benefit_tool(year: int) -> float:
    """Income-tax benefit associated with marketing expenses.

    This tool is *not* required to answer the main question but is provided to
    enlarge the search space.

    Args:
        year: Fiscal year of interest.

    Returns:
        Marketing-related income-tax benefit (USD millions).
    """
    return ta.get_marketing_tax_benefit(year)


# ---------------------------------------------------------------------------
# Helper – assemble the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create a smolagents.ToolCallingAgent wired to the finance tools."""

    tools = [
        list_available_metrics_tool,
        list_fiscal_years_for_metric_tool,
        get_metric_amount_tool,
        get_stock_based_compensation_tool,
        get_income_tax_benefit_on_stock_comp_tool,
        get_marketing_tax_benefit_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,        # Allow some exploration
        return_full_result=True,
        verbosity_level=1,   # Keep console noise low; full trace saved separately
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the financial-analysis LLM agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name (OpenAI)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI API base URL (optional)")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and invoke the agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)

    # 3️⃣  Persist results
    Path(args.output).write_text(agent_result.output.strip())

    verbose_payload: Dict[str, Any] = {
        "output": agent_result.output,
        "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in agent_result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
