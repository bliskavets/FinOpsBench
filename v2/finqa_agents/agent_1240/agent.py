import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# External dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ImportError as exc:  # pragma: no cover – package guaranteed in eval env
    raise ImportError(
        "The 'smolagents' package is required but not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level helper functions imported from the augmented tool-set
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_acquisition_id_by_target,
    list_financial_items,
    get_item_amount,
    compute_percentage,
    prettify_percentage,
    # ––– distractions (increase search space) –––
    get_fx_rate,
    list_quarterly_eps,
    acquisition_exists,
)

# ---------------------------------------------------------------------------
# smolagents requires every function wrapped as a Tool object with *proper* type
# annotations. Lack of a return annotation raises a TypeHintParsingException –
# the error we are currently fixing.
# ---------------------------------------------------------------------------


@make_tool
def get_acquisition_id_by_target_tool(target_name: str) -> Optional[int]:
    """Return the internal acquisition identifier for a given target company.

    Args:
        target_name: Name of the acquired company (case-insensitive).

    Returns:
        The acquisition_id if the target exists, otherwise ``None``.
    """
    return get_acquisition_id_by_target(target_name)


@make_tool
def list_financial_items_tool(acquisition_id: int) -> List[Tuple[str, float]]:
    """List all financial line-items for a specific acquisition.

    Args:
        acquisition_id: Primary-key identifier from the *acquisitions* table.

    Returns:
        A list of ``(item_name, amount_millions)`` tuples ordered alphabetically
        by *item_name*.
    """
    return list_financial_items(acquisition_id)


@make_tool
def get_item_amount_tool(acquisition_id: int, item_name: str) -> float:
    """Fetch the dollar amount for a single line-item inside an acquisition.

    Args:
        acquisition_id: Primary-key identifier of the acquisition.
        item_name: Descriptive name of the financial line-item (e.g. "goodwill").

    Returns:
        The numeric amount in millions of USD associated with *item_name*.
    """
    return get_item_amount(acquisition_id, item_name)


@make_tool
def compute_percentage_tool(numerator: float, denominator: float, decimals: int = 1) -> float:
    """Compute ``numerator / denominator × 100`` rounded to *decimals* places.

    Args:
        numerator: The value forming the numerator of the ratio.
        denominator: The value forming the denominator of the ratio (must be non-zero).
        decimals: Number of decimal places to round the final percentage to.  Default is 1.

    Returns:
        The computed percentage as a float.
    """
    return compute_percentage(numerator, denominator, decimals)


@make_tool
def prettify_percentage_tool(value: float) -> str:
    """Convert a numeric percentage into a human-readable string.

    Args:
        value: Numeric percentage (e.g. 39.8).

    Returns:
        Formatted string with a trailing percent sign, e.g. "39.8%".
    """
    return prettify_percentage(value)

# ---- distraction tools ----------------------------------------------------


@make_tool
def get_fx_rate_tool(ccy: str, asof_dt: str) -> Optional[float]:
    """Return the USD/CCY FX rate for a given *as-of* date.

    Args:
        ccy: ISO currency code (e.g. "EUR").
        asof_dt: ISO-formatted date string (YYYY-MM-DD).

    Returns:
        The FX rate as a float, or ``None`` if no data exists.
    """
    return get_fx_rate(ccy, asof_dt)


@make_tool
def list_quarterly_eps_tool() -> List[Tuple[str, float]]:
    """List quarterly diluted EPS figures stored in the database.

    Returns:
        A list of ``(fiscal_qtr, eps_diluted)`` tuples sorted newest-first.
    """
    return list_quarterly_eps()


@make_tool
def acquisition_exists_tool(target_name: str) -> bool:
    """Check whether a company has an acquisition record.

    Args:
        target_name: Name of the potential acquisition target.

    Returns:
        ``True`` if *target_name* appears in the *acquisitions* table, else ``False``.
    """
    return acquisition_exists(target_name)


ALL_TOOLS: List[Tool] = [
    get_acquisition_id_by_target_tool,
    list_financial_items_tool,
    get_item_amount_tool,
    compute_percentage_tool,
    prettify_percentage_tool,
    # distractions
    get_fx_rate_tool,
    list_quarterly_eps_tool,
    acquisition_exists_tool,
]

# ---------------------------------------------------------------------------
# Helper – build the ToolCallingAgent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and return a ToolCallingAgent wired to our tools.

    Args:
        model_name: Name of the chat model (e.g. "gpt-3.5-turbo-0613").
        api_key: Optional API key for the model provider.
        api_base: Optional custom endpoint base URL.

    Returns:
        A configured ToolCallingAgent ready for execution.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=ALL_TOOLS,
        model=model,
        max_steps=12,
        verbosity_level=0,
        return_full_result=True,
    )


# ---------------------------------------------------------------------------
# Utility – serialise messages for JSON logging
# ---------------------------------------------------------------------------

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert ChatMessage objects into JSON-serialisable dictionaries."""
    serialised: List[Any] = []
    for m in messages:
        for attr in ("model_dump", "to_dict", "dict"):
            if hasattr(m, attr) and callable(getattr(m, attr)):
                try:
                    serialised.append(getattr(m, attr)())
                    break
                except Exception:  # pragma: no cover – fall back to str
                    pass
        else:
            serialised.append(str(m))
    return serialised


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Run the autonomous finance agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)
    final_answer = str(run_result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise_messages(run_result.messages),  # type: ignore[attr-defined]
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()