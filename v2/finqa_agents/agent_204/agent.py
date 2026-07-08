import argparse
import json
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency: smolagents                                            
# ---------------------------------------------------------------------------
try:
    from smolagents.models import OpenAIModel  # type: ignore
    from smolagents import ToolCallingAgent   # type: ignore
    from smolagents.tools import tool as _make_tool  # type: ignore
except ImportError as exc:  # pragma: no cover – evaluation environment should have it
    raise ImportError(
        "The 'smolagents' package is required. Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic imported from our augmented toolset                    
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_repurchase_reserve_balance,
    get_repurchase_reserve_components,  # distractor
    get_warranty_reserve_balance_end,   # distractor
    compute_difference,
)

###############################################################################
#                                TOOL WRAPPERS                                #
###############################################################################

@_make_tool
def list_fiscal_years_tool() -> List[int]:
    """Return a chronologically ordered list of fiscal years.

    Returns:
        A list of fiscal years available in the synthetic database, ordered
        from oldest to newest.
    """
    return list_fiscal_years()


@_make_tool
def get_repurchase_reserve_balance_tool(year: int, balance_type: str = "end") -> int:  # noqa: D401
    """Fetch the repurchase-reserve balance for *year*.

    Args:
        year: Fiscal year for which to retrieve the balance (e.g., 2009).
        balance_type: Either ``"begin"`` or ``"end"`` (default is ``"end"``).

    Returns:
        The requested balance in **millions** of dollars.
    """
    return get_repurchase_reserve_balance(year, balance_type=balance_type)


@_make_tool
def compute_difference_tool(value_later: int, value_earlier: int) -> int:
    """Compute the arithmetic difference between two values.

    Args:
        value_later: The later-period value (minuend).
        value_earlier: The earlier-period value (subtrahend).

    Returns:
        The result of ``value_later - value_earlier``.
    """
    return compute_difference(value_later, value_earlier)

###############################################################################
# Distraction / supplementary tools                                           #
###############################################################################

@_make_tool
def get_repurchase_reserve_components_tool(year: int) -> List[Tuple[str, int]]:  # type: ignore[override]
    """Return the reconciliation components for the reserve in *year*.

    This tool is **not** required to answer the primary question but is
    provided to increase the search space for the agent.

    Args:
        year: Fiscal year for which to retrieve the components.

    Returns:
        A list of ``(component_type, amount)`` tuples, where *amount* is in
        millions of dollars.
    """
    return get_repurchase_reserve_components(year)


@_make_tool
def get_warranty_reserve_balance_end_tool(year: int) -> int:
    """Return the year-end balance of the *warranty* reserve (distractor).

    Args:
        year: Fiscal year of interest.

    Returns:
        The warranty reserve balance at year-end, expressed in millions of
        dollars.
    """
    return get_warranty_reserve_balance_end(year)

###############################################################################
#                             AGENT CONSTRUCTION                              #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our tools."""

    tool_objects = [
        list_fiscal_years_tool,
        get_repurchase_reserve_balance_tool,
        compute_difference_tool,
        get_repurchase_reserve_components_tool,  # distractor
        get_warranty_reserve_balance_end_tool,   # distractor
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=10,
        verbosity_level=0,  # caller controls verbosity via output_verbose
        return_full_result=True,
    )

###############################################################################
#                               CLI ENTRY-POINT                               #
###############################################################################

def _serialize_run_result(result: Any) -> dict:
    """Convert a *smolagents* RunResult into a JSON-serialisable dict."""
    if hasattr(result, "to_dict") and callable(getattr(result, "to_dict")):
        return result.to_dict()  # type: ignore[arg-type]

    out: dict = {"output": getattr(result, "output", "")}
    if hasattr(result, "messages"):
        out["messages"] = getattr(result, "messages")
    if hasattr(result, "steps"):
        out["steps"] = getattr(result, "steps")
    return out


def main() -> None:  # noqa: D401
    """Run the QA agent and persist both concise and verbose outputs."""

    parser = argparse.ArgumentParser(description="Run the repurchase-reserve QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt TXT file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (e.g., gpt-3.5-turbo-0613)")
    parser.add_argument("--api_key", default=None, help="API key for the model provider (if required)")
    parser.add_argument("--api_base", default=None, help="Alternative API base URL (optional)")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Read system prompt
    # ------------------------------------------------------------------
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ------------------------------------------------------------------
    # 2️⃣  Build & execute agent
    # ------------------------------------------------------------------
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = str(result.output).strip()

    # ------------------------------------------------------------------
    # 3️⃣  Persist outputs
    # ------------------------------------------------------------------
    # Concise answer
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # Verbose diagnostics (tool traces, messages, etc.)
    verbose_payload = _serialize_run_result(result)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str), encoding="utf-8")


if __name__ == "__main__":
    main()
