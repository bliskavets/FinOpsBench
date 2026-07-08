import argparse
import json
from pathlib import Path
from typing import List, Optional, Dict, Any

from smolagents.models import OpenAIModel

# ---------------------------------------------------------------------------
# External dependency – the smolagents core package.
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
except ImportError as exc:  # pragma: no cover – evaluation infra provides it
    raise ImportError(
        "The 'smolagents' package is required. Install via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helpers imported from the *augmented* toolbox.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_capex_category_codes,
    get_category_description,
    filter_codes_by_keyword,
    get_capex_value,
    calculate_percentage,
    get_year_id,
    list_kpi_metrics,
    get_kpi_value,
    add,
    subtract,
)

from smolagents.tools import tool as _make_tool

# ---------------------------------------------------------------------------
# Tool wrappers – every function MUST have a full docstring (Google style) so
# that `smolagents` can auto-generate a JSON schema for function calling.
# ---------------------------------------------------------------------------


@_make_tool
def list_available_years_tool() -> List[int]:
    """Return all fiscal years contained in the finance database.

    Returns:
        List[int]: A list of fiscal-year integers (e.g. ``[2013, 2014, 2015]``).
    """

    return list_available_years()


@_make_tool
def list_capex_category_codes_tool(year: int) -> List[str]:
    """List CAPEX category *codes* that hold numeric values for a given year.

    Args:
        year (int): Fiscal year of interest (e.g. ``2015``).

    Returns:
        List[str]: Category codes such as ``["INV_AFF_UNCON", "CAPEX_GAAP"]``.
    """

    return list_capex_category_codes(year)


@_make_tool
def get_category_description_tool(code: str) -> Optional[str]:
    """Translate a category *code* into its human-readable description.

    Args:
        code (str): Machine-readable category code (e.g. ``"CAPEX_GAAP"``).

    Returns:
        Optional[str]: The description string, or ``None`` if the code is unknown.
    """

    return get_category_description(code)


@_make_tool
def filter_codes_by_keyword_tool(codes: List[str], keyword: str) -> List[str]:
    """Filter *codes* down to those whose description contains *keyword*.

    Args:
        codes (List[str]): Candidate category codes.
        keyword (str): Case-insensitive keyword to look for in the description.

    Returns:
        List[str]: A subset of *codes* whose descriptions include *keyword*.
    """

    return filter_codes_by_keyword(codes, keyword)


@_make_tool
def get_capex_value_tool(year: int, category_code: str) -> Optional[float]:
    """Fetch the CAPEX numeric value for ``(year, category_code)``.

    Args:
        year (int): Fiscal year (e.g. ``2015``).
        category_code (str): Category code (e.g. ``"CAPEX_GAAP"``).

    Returns:
        Optional[float]: Amount in USD millions, or ``None`` if not available.
    """

    return get_capex_value(year, category_code)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, decimals: int = 2) -> float:
    """Compute ``(part / whole) × 100`` and round.

    Args:
        part (float): Numerator value.
        whole (float): Denominator value (must be non-zero).
        decimals (int, optional): Number of decimal places in the result. Defaults to ``2``.

    Returns:
        float: The calculated percentage.
    """

    return calculate_percentage(part, whole, decimals)

# ---------------------------------------------------------------------------
# Supplementary (mostly distracting) tools.  Still need proper docstrings.
# ---------------------------------------------------------------------------


@_make_tool
def get_year_id_tool(fiscal_year: int) -> Optional[int]:
    """Return the internal row identifier for a given fiscal year.

    Args:
        fiscal_year (int): Fiscal year, e.g. ``2015``.

    Returns:
        Optional[int]: Internal ``year_id`` integer, or ``None`` if missing.
    """

    return get_year_id(fiscal_year)


@_make_tool
def list_kpi_metrics_tool(year: int) -> List[str]:
    """List the KPI metric names stored for *year* (noise helper).

    Args:
        year (int): Fiscal year.

    Returns:
        List[str]: KPI metric names such as ``["EBITDA", "Net_Profit_Margin"]``.
    """

    return list_kpi_metrics(year)


@_make_tool
def get_kpi_value_tool(year: int, metric_name: str) -> Optional[float]:
    """Retrieve the KPI value for ``(year, metric_name)``.

    Args:
        year (int): Fiscal year.
        metric_name (str): Name of the metric (e.g. ``"EBITDA"``).

    Returns:
        Optional[float]: Metric value, or ``None`` if absent.
    """

    return get_kpi_value(year, metric_name)


@_make_tool
def add_tool(a: float, b: float) -> float:
    """Return the arithmetic sum ``a + b``.

    Args:
        a (float): First operand.
        b (float): Second operand.

    Returns:
        float: The sum.
    """

    return add(a, b)


@_make_tool
def subtract_tool(a: float, b: float) -> float:
    """Return the arithmetic difference ``a − b``.

    Args:
        a (float): Minuend.
        b (float): Subtrahend.

    Returns:
        float: The result of ``a - b``.
    """

    return subtract(a, b)

# ---------------------------------------------------------------------------
# AGENT FACTORY
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *ToolCallingAgent* wired to every available tool.

    Args:
        model_name (str): OpenAI chat-model ID.
        api_key (Optional[str]): OpenAI API key.
        api_base (Optional[str]): Alternative base URL (e.g. Azure / OpenRouter).

    Returns:
        ToolCallingAgent: Ready-to-run agent.
    """

    tools = [
        list_available_years_tool,
        list_capex_category_codes_tool,
        get_category_description_tool,
        filter_codes_by_keyword_tool,
        get_capex_value_tool,
        calculate_percentage_tool,
        # supplementary / noise
        get_year_id_tool,
        list_kpi_metrics_tool,
        get_kpi_value_tool,
        add_tool,
        subtract_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,  # include reasoning/tool calls in verbose output
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# CLI ENTRY-POINT
# ---------------------------------------------------------------------------

def main() -> None:
    """Run the LLM agent with the provided system prompt and write outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--output", required=True, help="Path to file for the agent's final answer.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="Path to JSON file for the agent's reasoning / message history.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI chat model ID.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key.")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI base URL (e.g. Azure).")
    args = parser.parse_args()

    # 1️⃣  Ingest the system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run the agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist artefacts
    final_answer: str = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
