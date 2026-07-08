import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency: *smolagents*
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent, Tool
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover – the evaluation infra installs it
    raise ImportError(
        "The 'smolagents' package is required for running the agent.\n"
        "Install it via `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic (our augmented tool layer)
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_region_id_by_keyword as _find_region_id_by_keyword,
    get_region_name as _get_region_name,
    get_audited_annual_spread as _get_audited_annual_spread,
    get_estimated_annual_spread as _get_estimated_annual_spread,
    get_quarterly_spreads as _get_quarterly_spreads,
    compute_average as _compute_average,
    compute_difference as _compute_difference,
    format_as_currency as _format_as_currency,
)

# ---------------------------------------------------------------------------
# Wrap low-level functions with @tool so the LLM can call them.
# Each docstring MUST describe **all** arguments so that smolagents can
# auto-derive a JSON schema without raising an exception.
# ---------------------------------------------------------------------------


@_make_tool
def find_region_id_by_keyword(keyword: str) -> int:  # noqa: D401
    """Return the *region_id* whose *name* contains **keyword**.

    Args:
        keyword: Sub-string to look for inside the region name (case-insensitive).

    Returns:
        The integer identifier of the first region whose name contains the
        supplied *keyword* when both are compared case-insensitively.
    """
    return _find_region_id_by_keyword(keyword)


@_make_tool
def get_region_name(region_id: int) -> str:  # noqa: D401
    """Resolve a *region_id* into its human-readable **name**.

    Args:
        region_id: Internal numeric identifier of the region/market.

    Returns:
        The full descriptive name that corresponds to *region_id*.
    """
    return _get_region_name(region_id)


@_make_tool
def get_audited_annual_spread(region_id: int, year: int) -> float:  # noqa: D401
    """Fetch the *audited* annual crack-spread for a region and year.

    Args:
        region_id: Internal numeric identifier of the region.
        year: Calendar/fiscal year of interest (e.g. 2008).

    Returns:
        The audited average crack spread for the specified region and year,
        expressed in dollars per barrel.
    """
    return _get_audited_annual_spread(region_id, year)


@_make_tool
def get_estimated_annual_spread(region_id: int, year: int) -> Optional[float]:  # noqa: D401
    """Fetch an *unaudited* or *estimated* annual crack-spread value.

    Args:
        region_id: Internal numeric identifier of the region.
        year: Target calendar/fiscal year.

    Returns:
        The estimated crack spread value if available; otherwise **None**.
    """
    return _get_estimated_annual_spread(region_id, year)


@_make_tool
def get_quarterly_spreads(region_id: int, year: int) -> List[float]:  # noqa: D401
    """Return the list of quarterly crack-spreads for *region_id* and *year*.

    Args:
        region_id: Internal numeric identifier of the region.
        year: Calendar/fiscal year (e.g. 2008).

    Returns:
        A list of four floats corresponding to Q1–Q4 crack spreads.
    """
    return _get_quarterly_spreads(region_id, year)


@_make_tool
def compute_average(values: List[float]) -> float:  # noqa: D401
    """Compute the arithmetic mean of **values**.

    Args:
        values: A list of numeric values.

    Returns:
        The arithmetic average of the supplied numbers.
    """
    return _compute_average(values)


@_make_tool
def compute_difference(a: float, b: float) -> float:  # noqa: D401
    """Return *a − b*.

    Args:
        a: Minuend.
        b: Subtrahend.

    Returns:
        The arithmetic difference (*a* minus *b*).
    """
    return _compute_difference(a, b)


@_make_tool
def format_as_currency(value: float) -> str:  # noqa: D401
    """Format **value** as a currency string (e.g. "$ 0.82").

    Args:
        value: Numeric amount to be presented.

    Returns:
        The value formatted with a leading dollar sign and two decimals.
    """
    return _format_as_currency(value)


# ---------------------------------------------------------------------------
# Helper – build ToolCallingAgent wired to our toolset.
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Instantiate and configure the *smolagents* ToolCallingAgent.

    Args:
        model_name: Identifier of the chat model (e.g. ``gpt-3.5-turbo-0613``).
        api_key:    API key for the provider (if required).
        api_base:   Alternative API base URL (optional).

    Returns:
        A configured ``ToolCallingAgent`` ready for execution.
    """
    all_tools: List[Tool] = [
        find_region_id_by_keyword,
        get_region_name,
        get_audited_annual_spread,
        get_estimated_annual_spread,
        get_quarterly_spreads,
        compute_average,
        compute_difference,
        format_as_currency,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,          # generous upper bound 
        verbosity_level=10,     # capture reasoning chain
        return_full_result=True,
    )
    return agent


# ---------------------------------------------------------------------------
# Command-line entry point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the LLM agent given a system prompt and persist outputs."""

    parser = argparse.ArgumentParser(description="Execute the crack-spread QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to system-prompt text file.")
    parser.add_argument("--output", required=True, help="File where the agent’s FINAL answer is written.")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the agent’s reasoning & tool-call trail.",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name.")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed).")
    parser.add_argument("--api_base", default=None, help="OpenAI base URL (optional).")

    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & invoke it
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result: Any = agent.run(system_prompt)

    # 3️⃣  Extract plain answer and serialise messages
    if isinstance(result, str):
        answer_str: str = result.strip()
        messages_dump: List[Any] = []
    else:  # ToolCallingAgentResult
        answer_str = str(getattr(result, "output", "")).strip()
        try:
            messages_dump = [m.to_dict() for m in result.messages]  # type: ignore[attr-defined]
        except Exception:  # pragma: no cover – fallback if to_dict unavailable
            messages_dump = [str(m) for m in getattr(result, "messages", [])]

    # 4️⃣  Persist outputs
    Path(args.output).write_text(answer_str, encoding="utf-8")
    Path(args.output_verbose).write_text(
        json.dumps({"output": answer_str, "messages": messages_dump}, indent=2),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
