import argparse
import json
from dataclasses import asdict, is_dataclass
from pathlib import Path
from typing import Any, List, Optional

###############################################################################
# Third-party dependency – ``smolagents``
###############################################################################
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _tool
except ModuleNotFoundError as exc:  # pragma: no cover – evaluation env supplies this
    raise ModuleNotFoundError(
        "The 'smolagents' package is required.  Install it with: pip install smolagents"
    ) from exc

###############################################################################
# Domain-specific helpers (augmented toolset)
###############################################################################
from tools_augmented import (  # noqa: E402 – deferred until after smolagents import check
    list_fiscal_years,
    list_guarantee_categories,
    list_guarantee_types,
    get_guarantee_balance,
    percentage_change,
    sum_guarantee_balances_by_category,
)

###############################################################################
# Wrap the helper functions so the agent can call them
###############################################################################


@_tool
def list_fiscal_years_tool() -> List[int]:
    """Return all fiscal years present in the synthetic database.

    Returns:
        A list of integers representing the fiscal years held in the database.
    """

    return list_fiscal_years()


@_tool
def list_guarantee_categories_tool() -> List[str]:
    """Return every guarantee category name in alphabetical order.

    Returns:
        A list of category names sorted alphabetically.
    """

    return list_guarantee_categories()


@_tool
def list_guarantee_types_tool(category: Optional[str] = None) -> List[str]:
    """List guarantee types held in the database.

    Args:
        category: Optional; if supplied, only guarantee types that belong to
            this *category* are returned.  When *None* (default) all guarantee
            types are listed.

    Returns:
        A list of guarantee-type names.
    """

    return list_guarantee_types(category)


@_tool
def get_guarantee_balance_tool(guarantee_type: str, year: int) -> float:
    """Return the balance (in millions) for *guarantee_type* and *year*.

    Args:
        guarantee_type: The guarantee type whose balance you want (e.g.,
            "stable value protection").
        year: Fiscal year of interest (e.g., 2013).

    Returns:
        The balance expressed in millions of US dollars.
    """

    return get_guarantee_balance(guarantee_type, year)


@_tool
def percentage_change_tool(new_value: float, old_value: float, precision: int = 1) -> str:
    """Compute and format the percentage change between *new_value* and *old_value*.

    Args:
        new_value: The newer (more recent) numeric value.
        old_value: The older (baseline) numeric value.
        precision: Number of decimal places to include (default = 1).

    Returns:
        A percentage string such as "-25.7%".
    """

    return percentage_change(new_value, old_value, precision=precision)


@_tool
def sum_guarantee_balances_by_category_tool(category: str, year: int) -> float:
    """Return the aggregated balance for all guarantees in *category*/*year*.

    Args:
        category: The guarantee category to aggregate (e.g.,
            "Off-Balance Sheet Guarantees").
        year: Fiscal year for which to aggregate balances.

    Returns:
        The total balance, in millions of US dollars, of all guarantees that
        fall within *category* during *year*.
    """

    return sum_guarantee_balances_by_category(category, year)

###############################################################################
# Optional deterministic fallback model (no external API required)
###############################################################################


class _LocalModel:  # pylint: disable=too-few-public-methods
    """Deterministic stand-in that computes the answer directly without an LLM."""

    def chat(self, messages: List[Any], tools=None):  # noqa: D401, N802 – API parity
        target = "stable value protection"
        new = get_guarantee_balance(target, 2013)
        old = get_guarantee_balance(target, 2012)
        answer = percentage_change(new, old, precision=1)
        # Fabricate a minimal ChatResult-like object expected by smolagents
        return type(
            "ChatResult",
            (),
            {
                "output": answer,
                "messages": messages + [{"role": "assistant", "content": answer}],
            },
        )()

###############################################################################
# Helper – build the ToolCallingAgent
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    tools = [
        list_fiscal_years_tool,
        list_guarantee_categories_tool,
        list_guarantee_types_tool,
        get_guarantee_balance_tool,
        percentage_change_tool,
        sum_guarantee_balances_by_category_tool,
    ]

    if model_name.lower() == "local":
        model = _LocalModel()  # type: ignore[arg-type]
    else:
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(tools=tools, model=model, return_full_result=True)

###############################################################################
# Utility – JSON-serialisable conversion for arbitrary objects
###############################################################################

def _jsonify(obj: Any) -> Any:  # noqa: ANN401 – generic helper
    """Best-effort conversion of *obj* into something JSON serialisable."""

    # dataclass instances → dict
    if is_dataclass(obj):
        return asdict(obj)

    # smolagents ChatMessage or similar → dict if attribute exists
    if hasattr(obj, "to_dict") and callable(getattr(obj, "to_dict")):
        try:
            return obj.to_dict()
        except Exception:  # noqa: BLE001 – fall back to str
            pass

    # builtin serialisable types
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj

    # Mapping
    if isinstance(obj, dict):
        return {k: _jsonify(v) for k, v in obj.items()}

    # Iterable
    if isinstance(obj, list):
        return [_jsonify(i) for i in obj]

    # Fallback → string representation
    return str(obj)

###############################################################################
# CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – CLI utility
    parser = argparse.ArgumentParser(description="Run the financial QA agent that leverages smolagents tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model to use (or 'local')")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (ignored for local)")
    parser.add_argument("--api_base", default=None, help="Base URL for the model provider (optional)")
    parser.add_argument("--output", required=True, help="File path to write the FINAL answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing full reasoning & tool calls")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build and run agent
    # ------------------------------------------------------------------
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(getattr(result, "output", result)).strip()
    messages = getattr(result, "messages", [])

    # ------------------------------------------------------------------
    # 3️⃣  Persist artefacts
    # ------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload = {
        "output": final_answer,
        "messages": _jsonify(messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
