import argparse
import json
import os
from pathlib import Path
from typing import List, Dict, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency (provided by the evaluation infrastructure)
# ---------------------------------------------------------------------------
try:
    from smolagents import Tool, ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from the augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402
    list_all_commodities,
    get_commodity_details,
    list_commodities_by_category,
    list_metrics_for_commodity_year,
    get_yearly_metric_value,
    get_yearly_average_price,
    get_monthly_average_price,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Wrap low-level functions into *smolagents* Tool objects
# The docstrings MUST follow the Google style so that smolagents can build a
# correct JSON schema for each callable.
# ---------------------------------------------------------------------------


@_make_tool
def list_all_commodities_tool() -> List[str]:
    """Return every commodity name stored in the database.

    Returns:
        List[str]: A lexicographically-sorted list of commodity names.
    """

    return list_all_commodities()


@_make_tool
def get_commodity_details_tool(name: str) -> Dict[str, Optional[str]]:
    """Retrieve metadata for a specific commodity.

    Args:
        name (str): Human-readable name of the commodity (e.g. "WTI Oil").

    Returns:
        Dict[str, Optional[str]]: A dictionary with keys ``id``, ``name``,
        ``category`` and ``unit``.
    """

    return get_commodity_details(name)


@_make_tool
def list_commodities_by_category_tool(category: str) -> List[str]:
    """List commodities that belong to a particular category.

    Args:
        category (str): Category label to filter by (case-insensitive),
            for example "Crude Oil".

    Returns:
        List[str]: Commodity names that fall under the given category.
    """

    return list_commodities_by_category(category)


@_make_tool
def list_metrics_for_commodity_year_tool(name_or_id: Union[int, str], year: int) -> List[str]:
    """Return which yearly metrics exist for a commodity in a specific year.

    Args:
        name_or_id (Union[int, str]): Commodity identifier – can be either the
            internal *id* (``int``) or the *name* (``str``).
        year (int): Calendar year to inspect (e.g. ``2017``).

    Returns:
        List[str]: Metric labels such as ``["average", "high", "low"]``.
    """

    return list_metrics_for_commodity_year(name_or_id, year)


@_make_tool
def get_yearly_metric_value_tool(name_or_id: Union[int, str], year: int, metric: str) -> Optional[float]:
    """Fetch the numeric value recorded for *commodity–year–metric*.

    Args:
        name_or_id (Union[int, str]): Commodity identifier (id or name).
        year (int): Calendar year, for example ``2017``.
        metric (str): Metric label, e.g. ``"average"`` or ``"high"``.

    Returns:
        Optional[float]: The stored value, or ``None`` if it is missing.
    """

    return get_yearly_metric_value(name_or_id, year, metric)


@_make_tool
def get_yearly_average_price_tool(name_or_id: Union[int, str], year: int) -> Optional[float]:
    """Convenience wrapper returning the **average** yearly price.

    Args:
        name_or_id (Union[int, str]): Commodity identifier (id or name).
        year (int): Calendar year of interest.

    Returns:
        Optional[float]: The average yearly price, or ``None`` if unavailable.
    """

    return get_yearly_average_price(name_or_id, year)


@_make_tool
def get_monthly_average_price_tool(name_or_id: Union[int, str], year: int, month: int) -> Optional[float]:
    """Return the stored average price for a given month.

    Args:
        name_or_id (Union[int, str]): Commodity identifier (id or name).
        year (int): Calendar year, e.g. ``2018``.
        month (int): Month number in the range 1–12.

    Returns:
        Optional[float]: The average price for the month, or ``None`` if
        missing.
    """

    return get_monthly_average_price(name_or_id, year, month)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 2) -> str:
    """Compute *part ÷ whole × 100* and format as a percentage string.

    Args:
        part (float): Numerator of the ratio.
        whole (float): Denominator of the ratio (must not be zero).
        precision (int, optional): Number of decimal places to include in the
            output string. Defaults to ``2``.

    Returns:
        str: Percentage string, e.g. ``"5.53%"``.
    """

    return calculate_percentage(part, whole, precision)


# ---------------------------------------------------------------------------
# Helper – construct the agent instance
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate the ToolCallingAgent pre-wired with our domain tools.

    Args:
        model_name (str): Identifier of the chat model (e.g.
            ``"gpt-3.5-turbo-0613"``).
        api_key (Optional[str]): API key for the LLM provider. If ``None``, the
            library will look for an environment variable.
        api_base (Optional[str]): Optional custom API base URL.

    Returns:
        ToolCallingAgent: A ready-to-use agent instance.
    """

    tool_objects: List[Tool] = [
        list_all_commodities_tool,
        get_commodity_details_tool,
        list_commodities_by_category_tool,
        list_metrics_for_commodity_year_tool,
        get_yearly_metric_value_tool,
        get_yearly_average_price_tool,
        get_monthly_average_price_tool,
        calculate_percentage_tool,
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

def main() -> None:  # noqa: D401 – imperative mood is fine here
    """Run the LLM agent on the provided system prompt and save the outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-analysis agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File in which to store the agent's final answer")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent's reasoning & tool-call history",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=os.getenv("OPENAI_API_KEY"), help="Provider API key")
    parser.add_argument("--api_base", default=os.getenv("OPENAI_API_BASE"), help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Load system prompt ------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build & run agent -------------------------------------------------
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    full_result = agent.run(system_prompt)
    final_answer: str = full_result.output.strip()

    # 3️⃣  Persist results ---------------------------------------------------
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": [
            m.model_dump() if hasattr(m, "model_dump") else str(m) for m in full_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
