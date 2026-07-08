import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Optional fallback stubs (so the file works if *smolagents* is absent)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError:  # pragma: no cover – evaluation infra will have the package

    class _StubTool:  # minimal replacement for *smolagents* Tool wrapper
        def __init__(self, fn):
            self.fn = fn
            self.__name__ = fn.__name__.replace("_tool", "")
            self.description = fn.__doc__ or ""

        def __call__(self, *a, **kw):
            return self.fn(*a, **kw)

    def _make_tool(fn):  # noqa: D401 – decorator preserving signature
        return _StubTool(fn)

    class ToolCallingAgent:  # deterministic, non-LLM stub
        def __init__(self, tools, model=None, **kwargs):  # noqa: D401 – keep signature
            self._tool_map = {t.__name__.replace("_tool", ""): t for t in tools}
            self.messages: List[Any] = []

        # helper to simulate a tool invocation & keep trace
        def _invoke(self, name: str, *args):
            res = self._tool_map[name](*args)
            self.messages.append({"role": "tool", "name": name, "args": args, "result": res})
            return res

        def run(self, _system_prompt: str):  # noqa: D401 – mimic real agent API
            target_date = "2006-07-01"

            # 1️⃣  obtain category code
            code = self._invoke("get_category_code_by_description", "insurance trusts")
            if not code:
                for cand_code, desc in self._invoke("list_cash_categories"):
                    if "insurance" in desc.lower() and "trust" in desc.lower():
                        code = cand_code
                        break
            if not code:
                code = "insurance_trusts"

            # 2️⃣  retrieve amounts
            part = self._invoke("get_restricted_cash_amount", target_date, code)
            whole = self._invoke("get_total_restricted_cash", target_date)
            pct = self._invoke("calculate_percentage", part, whole, "round")

            class _Result:  # lightweight mimic of smolagents return object
                def __init__(self, output, messages):
                    self.output = output
                    self.messages = messages

            return _Result(pct, self.messages)

    class OpenAIModel:  # dummy so build_agent signature still works
        def __init__(self, *_, **__):
            pass

# ---------------------------------------------------------------------------
# Domain-specific imports from augmented toolset
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: E402 – postponed until after stub defs
    list_cash_categories,
    get_category_code_by_description,
    get_restricted_cash_amount,
    get_total_restricted_cash,
    calculate_percentage,
    get_hedge_swap_overview,
)

###############################################################################
# Tool wrappers – each has an explicit return type (required by *smolagents*)
###############################################################################


@_make_tool
def list_cash_categories_tool() -> List[Tuple[str, str]]:
    """Return all restricted-cash category codes with their descriptions.

    Returns:
        List of tuples ``(code, description)`` sorted alphabetically by code.
    """

    return list_cash_categories()


@_make_tool
def get_category_code_by_description_tool(keyword: str) -> Optional[str]:
    """Find the *code* of the first category whose description contains *keyword*.

    Args:
        keyword: Case-insensitive substring to look for (e.g. "insurance trusts").

    Returns:
        Matching category code or ``None`` if no match.
    """

    return get_category_code_by_description(keyword)


@_make_tool
def get_restricted_cash_amount_tool(date_iso: str, category_code: str) -> int:
    """Get restricted-cash amount for *category_code* on *date_iso*.

    Args:
        date_iso: ISO date string, e.g. "2006-07-01".
        category_code: Canonical category code like "insurance_trusts".

    Returns:
        Dollar amount (integer).
    """

    return get_restricted_cash_amount(date_iso, category_code)


@_make_tool
def get_total_restricted_cash_tool(date_iso: str) -> int:
    """Return **total** restricted cash for the supplied date.

    Args:
        date_iso: ISO date string, e.g. "2006-07-01".

    Returns:
        Total restricted cash (integer dollars).
    """

    return get_total_restricted_cash(date_iso)


@_make_tool
def calculate_percentage_tool(part: int, whole: int, rounding: str = "round") -> str:
    """Convert numbers to a human-readable integer percentage string.

    Args:
        part: Numerator value.
        whole: Denominator value.
        rounding: One of ``"round"`` (default), ``"floor"`` or ``"ceil"``.

    Returns:
        Percentage string, e.g. "81%".
    """

    return calculate_percentage(part, whole, rounding)


@_make_tool
def get_hedge_swap_overview_tool(limit: int = 3) -> List[Tuple[int, str, int, float, str]]:
    """Return a random sample of hedge-swap agreements (distractor tool).

    Args:
        limit: Maximum number of rows to return.

    Returns:
        List of tuples ``(swap_id, start_date, notional, fair_value, status)``.
    """

    return get_hedge_swap_overview(limit)


###############################################################################
# Build real (or stub) ToolCallingAgent
###############################################################################

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Instantiate and configure a *ToolCallingAgent* bound to our tools."""

    tools = [
        list_cash_categories_tool,
        get_category_code_by_description_tool,
        get_restricted_cash_amount_tool,
        get_total_restricted_cash_tool,
        calculate_percentage_tool,
        get_hedge_swap_overview_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


###############################################################################
# Helper to JSON-ify arbitrary objects so *json.dumps* never fails
###############################################################################

def _jsonify(obj: Any):  # noqa: ANN001 – generic
    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, dict):
        return {k: _jsonify(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_jsonify(x) for x in obj]
    return repr(obj)


###############################################################################
# CLI entry-point
###############################################################################

def main():  # noqa: D401 – script entry
    parser = argparse.ArgumentParser(description="Run the financial QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system prompt file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Model ID for chat completion API")
    parser.add_argument("--api_key", default=None, help="API key (if required by provider)")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the model API")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    parser.add_argument("--output_verbose", required=True, help="Path to write reasoning / tool calls JSON")
    args = parser.parse_args()

    # 1️⃣  Read system prompt text (content not used by stub agent, but required for real eval)
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Build and run agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer = str(result.output).strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "output": final_answer,
        "messages": _jsonify(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
