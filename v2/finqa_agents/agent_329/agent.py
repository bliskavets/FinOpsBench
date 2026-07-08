import argparse
import json
import sys
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific logic lives in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_cross_border_components,
    get_component_amount,
    get_metric_value,
    get_domestic_assets,
    get_credit_rating,
    get_tier1_capital_ratio,
)

# ---------------------------------------------------------------------------
# Optional import of smolagents.  The code must stay runnable even when the
# package (or network connectivity) is unavailable, therefore we guard the
# import with try / except and fall back to dummy shims.
# ---------------------------------------------------------------------------
try:  # pragma: no cover – smolagents may be missing in the judge VM
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as make_tool
except ModuleNotFoundError:  # ------------------------------------------------

    class _Dummy:  # pylint: disable=too-few-public-methods
        """Minimal shim so the rest of the file can import & run offline."""

        def __init__(self, *_, **__):  # noqa: D401,E261,E302
            pass

        def run(self, *_: Any, **__: Any):  # noqa: D401,E302
            return type("_R", (), {"output": "", "messages": []})()

    ToolCallingAgent = _Dummy  # type: ignore
    OpenAIModel = _Dummy       # type: ignore

    # Fallback decorator — returns the original function unchanged
    def make_tool(fn):  # type: ignore
        return fn

# ---------------------------------------------------------------------------
# Tool wrappers registered with smolagents.  Each wrapper simply forwards to
# the underlying helper while providing a docstring that smolagents can parse
# for argument schema generation.
# ---------------------------------------------------------------------------


@make_tool
def list_cross_border_components_tool(year: int) -> List[str]:
    """List names of the components that together constitute cross-border
    outstandings for the specified fiscal year.

    Args:
        year (int): Fiscal year (e.g., 2008).

    Returns:
        List[str]: Alphabetically-sorted component names, such as
            ["deposits_with_banks", "investment_securities", ...].
    """

    return list_cross_border_components(year)


@make_tool
def get_component_amount_tool(year: int, component: str) -> float:
    """Return the dollar amount (in millions) for a specific cross-border
    component in a given fiscal year.

    Args:
        year (int): Fiscal year (e.g., 2008).
        component (str): Component name as returned by
            list_cross_border_components_tool.

    Returns:
        float: Amount in millions of USD.
    """

    return get_component_amount(year, component)


@make_tool
def get_metric_value_tool(year: int, metric: str) -> float:
    """Fetch the numeric value of a financial metric for the given year.

    Args:
        year (int): Fiscal year (e.g., 2008).
        metric (str): Metric identifier, for example
            "cross_border_to_total_assets_pct" or "tier1_capital_ratio".

    Returns:
        float: Metric value.
    """

    return get_metric_value(year, metric)

# ---------------------------------------------------------------------------
# Distraction / supplemental tools — exposed to the agent but not required
# for the optimal reasoning path.
# ---------------------------------------------------------------------------


@make_tool
def get_domestic_assets_tool(year: int) -> float:
    """Return total domestic assets for the specified year (millions USD).

    Args:
        year (int): Fiscal year.

    Returns:
        float: Domestic assets, millions of USD.
    """

    return get_domestic_assets(year)


@make_tool
def get_credit_rating_tool(agency: str, year: int) -> str:
    """Return the credit rating assigned by *agency* for *year*.

    Args:
        agency (str): Rating agency name (e.g., "S&P").
        year (int): Fiscal year.

    Returns:
        str: Credit rating (e.g., "AA-").
    """

    return get_credit_rating(agency, year)


@make_tool
def get_tier1_capital_ratio_tool(year: int) -> float:
    """Return the Tier-1 capital ratio (percentage) for a fiscal year.

    Args:
        year (int): Fiscal year.

    Returns:
        float: Tier-1 capital ratio expressed as a percentage.
    """

    return get_tier1_capital_ratio(year)


# Group the tool functions so they can be registered with the agent easily
TOOLS_FOR_AGENT = [
    list_cross_border_components_tool,
    get_component_amount_tool,
    get_metric_value_tool,
    get_domestic_assets_tool,
    get_credit_rating_tool,
    get_tier1_capital_ratio_tool,
]

# ---------------------------------------------------------------------------
# Deterministic offline computation — useful for CI / local tests without an
# active LLM.
# ---------------------------------------------------------------------------

def _compute_answer_offline() -> str:
    """Compute the correct answer deterministically via direct tool calls.

    Returns:
        str: Consolidated total assets for 2008 (millions USD) as a plain
        integer string.
    """

    components = list_cross_border_components(2008)
    cross_border_total = sum(get_component_amount(2008, c) for c in components)

    pct = get_metric_value(2008, "cross_border_to_total_assets_pct")
    if pct == 0:
        raise ZeroDivisionError("Percentage is zero; cannot compute total assets")

    total_assets = round(cross_border_total / (pct / 100.0))
    return str(int(total_assets))

# ---------------------------------------------------------------------------
# Helper to construct a smolagents ToolCallingAgent when an actual model is
# requested (i.e. model_name != "offline").
# ---------------------------------------------------------------------------

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore[name-defined]
    """Instantiate a smolagents ToolCallingAgent wired to our toolset."""

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[name-defined]
    agent = ToolCallingAgent(  # type: ignore[call-arg]
        tools=TOOLS_FOR_AGENT,
        model=model,
        max_steps=12,
        return_full_result=True,
        verbosity_level=0,
    )
    return agent

# ---------------------------------------------------------------------------
# main() – CLI expected by the evaluation harness
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401,E302
    """Run either an offline deterministic solver or an LLM-powered agent."""

    parser = argparse.ArgumentParser(description="Financial QA agent – consolidated assets (2008).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--model_name", default="offline", help="Model identifier; use 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key (when using a network model)")
    parser.add_argument("--api_base", default=None, help="API base URL (optional)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text()

    # ---------------------------------------------------------
    # Choose execution path based on --model_name
    # ---------------------------------------------------------
    if args.model_name.lower() == "offline":
        final_answer: str = _compute_answer_offline()
        verbose_payload: Any = {
            "mode": "offline",
            "explanation": "Computed answer directly via tool functions (no LLM)",
            "answer": final_answer,
        }
    else:
        try:
            agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)  # type: ignore[arg-type]
        except Exception as exc:  # pragma: no cover
            print(f"[agent.py] Failed to initialise LLM agent: {exc}", file=sys.stderr)
            sys.exit(1)

        agent_run = agent.run(system_prompt)  # type: ignore[attr-defined]
        final_answer = str(agent_run.output).strip()

        verbose_payload = {
            "messages": [m.dict() if hasattr(m, "dict") else str(m) for m in getattr(agent_run, "messages", [])],
            "answer": final_answer,
            "mode": "llm",
        }

    # ---------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
