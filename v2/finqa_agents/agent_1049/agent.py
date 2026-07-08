import argparse
import json
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (available in the evaluation container) -------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required to run the agent. Install it via\n"
        "   pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific helper functions (implemented in tools_augmented.py) -------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_symbols,
    list_series_letters,
    get_symbols_for_series_letter,
    list_metric_types,
    get_company_id,
    get_metric_value,
    get_metric_value_by_company,
    list_year_end_dates,
    calculate_percentage_change,
    get_dividend_yield,
    get_all_metrics_for_symbol_on_date,
)

# ---------------------------------------------------------------------------
# Tool wrappers – each must have a fully-specified docstring so that the
#                JSON schema generator inside *smolagents* succeeds. --------
# ---------------------------------------------------------------------------


@make_tool
def list_all_symbols_tool() -> List[str]:
    """Return every ticker symbol present in the synthetic finance database.

    Args:
        None – the tool takes no arguments.

    Returns:
        List[str]: A list of ticker symbols, sorted alphabetically.
    """
    return list_all_symbols()


@make_tool
def list_series_letters_tool() -> List[str]:
    """List the distinct share-class letters that exist in the database.

    Args:
        None – the tool takes no arguments.

    Returns:
        List[str]: The available share-class letters, e.g. ["A", "B", "C"].
    """
    return list_series_letters()


@make_tool
def get_symbols_for_series_letter_tool(letter: str) -> List[str]:
    """Return the ticker symbol(s) associated with a share-class letter.

    Args:
        letter (str): The share-class letter (case-insensitive), such as
            "A", "B" or "C".

    Returns:
        List[str]: The ticker symbols that correspond to the requested
            share-class letter.  For example, input "B" → ["DISCB"].
    """
    return get_symbols_for_series_letter(letter)


@make_tool
def list_metric_types_tool() -> List[str]:
    """Return the set of numeric *metric_type* names stored in the database.

    Args:
        None – the tool takes no arguments.

    Returns:
        List[str]: Metric type names such as ["TOTAL_RETURN", "DIVIDEND_YIELD"].
    """
    return list_metric_types()


@make_tool
def get_company_id_tool(symbol: str) -> int:
    """Resolve a ticker *symbol* to its internal *company_id*.

    Args:
        symbol (str): A ticker symbol, e.g. "DISCB".

    Returns:
        int: The primary-key value from the *companies* table that represents
            the given symbol.
    """
    return get_company_id(symbol)


@make_tool
def get_metric_value_tool(symbol: str, metric_type: str, date: str) -> float:
    """Fetch a numeric metric value for a ticker / metric / date triple.

    Args:
        symbol (str): Ticker symbol, e.g. "DISCB".
        metric_type (str): Name of the metric (e.g. "TOTAL_RETURN").
        date (str): Snapshot date in ISO format "YYYY-MM-DD" (e.g. "2017-12-31").

    Returns:
        float: The requested metric value.
    """
    return get_metric_value(symbol, metric_type, date)


@make_tool
def get_metric_value_by_company_tool(company_id: int, metric_type: str, date: str) -> float:
    """Same as *get_metric_value_tool* but addressed by *company_id*.

    Args:
        company_id (int): Primary-key value from the *companies* table.
        metric_type (str): Metric type, e.g. "TOTAL_RETURN".
        date (str): Snapshot date ("YYYY-MM-DD").

    Returns:
        float: The requested metric value.
    """
    return get_metric_value_by_company(company_id, metric_type, date)


@make_tool
def list_year_end_dates_tool(year: int) -> List[str]:
    """Return all calendar dates flagged as *year-end* for the given *year*.

    Args:
        year (int): The calendar year, e.g. 2017.

    Returns:
        List[str]: The date strings (usually a single entry like "2017-12-31").
    """
    return list_year_end_dates(year)


@make_tool
def calculate_percentage_change_tool(start_value: float, end_value: float, precision: int = 2) -> float:
    """Compute the percentage change from *start_value* to *end_value*.

    Args:
        start_value (float): Starting numeric value.
        end_value (float): Ending numeric value.
        precision (int, optional): Number of decimal places to round to.
            Defaults to ``2``.

    Returns:
        float: The percentage change, rounded to *precision* decimal places.
    """
    return calculate_percentage_change(start_value, end_value, precision=precision)


@make_tool
def get_dividend_yield_tool(symbol: str, date: str) -> float:
    """Return the *DIVIDEND_YIELD* metric – mostly a distraction for agents.

    Args:
        symbol (str): Ticker symbol.
        date (str): Snapshot date "YYYY-MM-DD".

    Returns:
        float: Dividend yield percentage.
    """
    return get_dividend_yield(symbol, date)


@make_tool
def get_all_metrics_for_symbol_on_date_tool(symbol: str, date: str) -> Dict[str, float]:
    """Return **all** metrics that exist for *symbol* on *date*.

    Args:
        symbol (str): Ticker symbol.
        date (str): Snapshot date "YYYY-MM-DD".

    Returns:
        Dict[str, float]: Mapping from metric_type → value.
    """
    return get_all_metrics_for_symbol_on_date(symbol, date)


# ---------------------------------------------------------------------------
# Helper that builds the ToolCallingAgent -----------------------------------
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    *,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Create a *ToolCallingAgent* wired to every public tool defined above.

    Args:
        model_name (str, optional): Chat-model identifier. Defaults to the
            OpenAI 0613 variant of GPT-3.5-Turbo.
        api_key (str, optional): API key for the model provider.
        api_base (str, optional): Alternative API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to answer the prompt.
    """

    tool_objects = [
        list_all_symbols_tool,
        list_series_letters_tool,
        get_symbols_for_series_letter_tool,
        list_metric_types_tool,
        get_company_id_tool,
        get_metric_value_tool,
        get_metric_value_by_company_tool,
        list_year_end_dates_tool,
        calculate_percentage_change_tool,
        get_dividend_yield_tool,               # decoy – keeps environment rich
        get_all_metrics_for_symbol_on_date_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        model=model,
        tools=tool_objects,
        max_steps=12,          # generous limit for the reasoning chain
        verbosity_level=20,    # include detailed reasoning in verbose output
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# CLI entry-point -----------------------------------------------------------
# ---------------------------------------------------------------------------

def main() -> None:  # pragma: no cover – executed in the runtime container
    """Run the tool-enabled LLM agent on the supplied system prompt."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent using smolagents.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file.")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model ID to use.")
    parser.add_argument("--api_key", default=None, help="API key for the selected model provider.")
    parser.add_argument("--api_base", default=None, help="Optional alternative base URL for the API.")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file that captures the agent's reasoning & tool-call history.",
    )

    args = parser.parse_args()

    # 1️⃣  Read the system prompt ------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build and run the agent ----------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)

    result = agent.run(system_prompt)
    final_answer = result.output.strip()

    # 3️⃣  Persist outputs -------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
