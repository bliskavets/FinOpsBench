import argparse
import json
from pathlib import Path
from typing import List, Any, Optional, Union

# ---------------------------------------------------------------------------
# Third-party dependency supplied by the evaluation harness ------------------
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – provided in the test runner
    raise ImportError(
        "The 'smolagents' package is required to run the agent. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset) -----
# ---------------------------------------------------------------------------
from tools_augmented import (
    # Core tools needed for the gold plan
    get_fiscal_year_id,
    get_ratio_type_id,
    fetch_capital_ratio_by_ids,
    compute_difference,
    format_percentage,
    # Distractor helpers (irrelevant but exposed to increase search-space)
    get_macro_indicator,
    list_available_macro_indicators,
)

###############################################################################
# Tool wrappers exposed to the LLM                                           #
###############################################################################


@_make_tool
def get_fiscal_year_id_tool(year: int) -> int:
    """Convert a calendar fiscal year to its internal database identifier.

    Args:
        year: Calendar fiscal year (e.g., ``2009``).

    Returns:
        Surrogate primary-key from the ``fiscal_years`` table.
    """
    return get_fiscal_year_id(year)


@_make_tool
def get_ratio_type_id_tool(ratio_code: str) -> int:
    """Translate a capital-ratio *code* to its internal identifier.

    Args:
        ratio_code: Machine-readable ratio identifier such as
            ``"tier_1_capital"`` or ``"leverage"``.

    Returns:
        Surrogate primary-key from the ``ratio_types`` lookup table.
    """
    return get_ratio_type_id(ratio_code)


@_make_tool
def fetch_capital_ratio_by_ids_tool(year_id: int, ratio_type_id: int) -> float:
    """Retrieve a numeric capital-ratio value using foreign-key identifiers.

    Args:
        year_id: Identifier obtained via :pyfunc:`get_fiscal_year_id_tool`.
        ratio_type_id: Identifier obtained via :pyfunc:`get_ratio_type_id_tool`.

    Returns:
        The ratio value expressed as a numeric percentage (e.g., ``11.67``).
    """
    return fetch_capital_ratio_by_ids(year_id, ratio_type_id)


@_make_tool
def compute_difference_tool(new_value: Union[int, float], old_value: Union[int, float]) -> float:
    """Compute the arithmetic difference between two numeric values.

    Args:
        new_value: The more recent or *new* numeric value.
        old_value: The earlier or *old* numeric value.

    Returns:
        The value ``new_value – old_value`` rounded to two decimal places.
    """
    return compute_difference(new_value, old_value)


@_make_tool
def format_percentage_tool(change_value: Union[int, float]) -> str:
    """Format a numeric change value into the disclosure-style percentage string.

    Args:
        change_value: Numeric delta (e.g., ``-0.25``) representing a percentage-point change.

    Returns:
        A string formatted in Citigroup's style, e.g., ``"-.25%"``.
    """
    return format_percentage(change_value)

# ---------------------------------------------------------------------------
# Distractor tools – *not* required for the optimal solution -----------------
# ---------------------------------------------------------------------------


@_make_tool
def get_macro_indicator_tool(year: int, indicator_code: str) -> Optional[float]:
    """Return a macro-economic indicator value (irrelevant to the task).

    Args:
        year: Calendar year for which to retrieve the indicator.
        indicator_code: Indicator key such as ``"gdp_growth"``.

    Returns:
        The indicator numeric value, or ``None`` if absent.
    """
    return get_macro_indicator(year, indicator_code)


@_make_tool
def list_available_macro_indicators_tool() -> List[str]:
    """List the distinct macro-economic indicator codes present in the DB.

    Returns:
        A list of indicator code strings (e.g., ``["gdp_growth", "inflation"]``).
    """
    return list_available_macro_indicators()

###############################################################################
# Agent factory                                                              #
###############################################################################

def build_agent(
    *,
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Construct a *smolagents* ``ToolCallingAgent`` wired to our tools."""

    tools = [
        get_fiscal_year_id_tool,
        get_ratio_type_id_tool,
        fetch_capital_ratio_by_ids_tool,
        compute_difference_tool,
        format_percentage_tool,
        # Distractors -------------------------------------------------------
        get_macro_indicator_tool,
        list_available_macro_indicators_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        return_full_result=True,
    )

###############################################################################
# Helper for safe JSON serialisation                                         #
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Any]:
    """Convert *smolagents* message objects into JSON-serialisable dicts."""
    serialised: List[Any] = []
    for msg in messages:
        role = getattr(msg, "role", None)
        content = getattr(msg, "content", None)
        if role is not None and content is not None:
            serialised.append({"role": role, "content": content})
            continue
        if isinstance(msg, dict):
            serialised.append(msg)
            continue
        model_dump = getattr(msg, "model_dump", None)
        if callable(model_dump):
            try:
                serialised.append(model_dump())
                continue
            except Exception:
                pass
        serialised.append(str(msg))
    return serialised

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple script entry point
    """Execute the agent on the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the financial-reasoning agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's full reasoning trail")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="API key for the model (if needed)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read the system prompt ---------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & invoke the agent -------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)

    # 3️⃣  Persist outputs -----------------------------------------------------
    Path(args.output).write_text(result.output.strip(), encoding="utf-8")

    verbose_payload = {
        "output": result.output,
        "messages": _serialise_messages(result.messages),  # type: ignore[attr-defined]
    }
    Path(args.output_verbose).write_text(
        json.dumps(verbose_payload, ensure_ascii=False, indent=2, default=str),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
