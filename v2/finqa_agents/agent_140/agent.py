import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as err:  # pragma: no cover – the evaluation env will provide it
    raise ImportError(
        "The 'smolagents' package is required. Install it with\n"
        "    pip install smolagents\n"
        "before running this script."
    ) from err

# ---------------------------------------------------------------------------
# Domain-specific helpers that actually talk to the SQLite database
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_plans_included_in_total,
    get_expected_payment_for_plan,
    get_total_expected_benefit_payment,
    calculate_percent_change,
    get_stock_repurchase_cost,
    get_employee_match_contribution,
)

# ---------------------------------------------------------------------------
# Wrap each Python function with the @tool decorator so the LLM can call them.
# Note:  smolagents requires Google-style docstrings that *explicitly* document
# every argument.  Missing descriptions will raise a DocstringParsingException.
# ---------------------------------------------------------------------------

@_tool
def list_plans_included_in_total_tool() -> List[str]:
    """Return the names of benefit plans whose cash outflows are included in the headline total.

    Returns:
        A list of plan names (``str``) sorted alphabetically.
    """
    return list_plans_included_in_total()


@_tool
def get_expected_payment_for_plan_tool(year: int, plan_name: str) -> Optional[float]:
    """Retrieve the expected benefit payment for *plan_name* in *year*.

    Args:
        year: 4-digit calendar year (e.g. ``2017``).
        plan_name: Exact name of the plan as returned by
            ``list_plans_included_in_total_tool`` (e.g. ``"Retirement_Plan_A"``).

    Returns:
        The expected payment expressed in **millions** of USD, or ``None`` if
        the specified row does not exist.
    """
    return get_expected_payment_for_plan(year, plan_name)


@_tool
def get_total_expected_benefit_payment_tool(year: int) -> Optional[float]:
    """Return the total expected benefit payment for the specified *year*.

    Args:
        year: 4-digit calendar year (e.g. ``2018``).

    Returns:
        The company-wide total (in millions of USD) for the year, or ``None``
        if the information is missing.
    """
    return get_total_expected_benefit_payment(year)


@_tool
def calculate_percent_change_tool(start_value: float, end_value: float) -> float:
    """Compute the absolute percent change from *start_value* to *end_value*.

    Args:
        start_value: Baseline numeric value (must be non-zero).
        end_value: Comparison numeric value.

    Returns:
        The absolute percent change (e.g. ``11.11`` for an 11.11 % change).
    """
    return calculate_percent_change(start_value, end_value)


# -----------------------------  Distraction tools  -----------------------------

@_tool
def get_stock_repurchase_cost_tool(year: int) -> Optional[float]:
    """Return the cash amount spent on stock repurchases for *year*.

    Args:
        year: Fiscal year (e.g. ``2016``).

    Returns:
        Amount in millions of USD, or ``None`` when unavailable.
    """
    return get_stock_repurchase_cost(year)


@_tool
def get_employee_match_contribution_tool(year: int, country: str) -> Optional[float]:
    """Return how much the company contributed to its employee match programme.

    Args:
        year: Fiscal year (e.g. ``2016``).
        country: ISO country code such as ``"US"`` or ``"PR"``.

    Returns:
        Contribution amount in millions of USD, or ``None`` if not recorded.
    """
    return get_employee_match_contribution(year, country)


# List of all tool objects that will be passed to the ToolCallingAgent
TOOLS = [
    list_plans_included_in_total_tool,
    get_expected_payment_for_plan_tool,
    get_total_expected_benefit_payment_tool,
    calculate_percent_change_tool,
    # -- decoys --
    get_stock_repurchase_cost_tool,
    get_employee_match_contribution_tool,
]

# ---------------------------------------------------------------------------
# Offline deterministic fallback (used by unit tests with --model_name noop)
# ---------------------------------------------------------------------------

def _offline_deterministic_answer() -> str:
    """Return the correct answer without calling an LLM (used for testing)."""
    pay_2017 = get_total_expected_benefit_payment(2017)
    pay_2018 = get_total_expected_benefit_payment(2018)
    pct = calculate_percent_change(pay_2017, pay_2018)
    return f"{round(pct)}%"


# ---------------------------------------------------------------------------
# Helper for instantiating the agent
# ---------------------------------------------------------------------------

def build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a *smolagents* ToolCallingAgent instance.

    Args:
        model_name: Name of the chat model (e.g. ``"gpt-3.5-turbo-0613"``).
        api_key: OpenAI-compatible API key.
        api_base: Optional custom API base URL.

    Returns:
        A configured :class:`ToolCallingAgent` ready for execution.
    """
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(tools=TOOLS, model=model, max_steps=8, return_full_result=True)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Run the agent on the supplied system prompt and save the outputs."""
    parser = argparse.ArgumentParser(description="Run the QA agent for the synthetic environment.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name")
    parser.add_argument("--api_key", default=None, help="OpenAI-compatible API key")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    parser.add_argument("--output", required=True, help="File to write the agent's *final* answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning/tool-call history")
    args = parser.parse_args()

    # -------------------------------------------------------------
    # Offline deterministic shortcut – useful for the evaluation CI.
    # -------------------------------------------------------------
    if args.model_name.lower() == "noop":
        answer = _offline_deterministic_answer()
        payload = {
            "output": answer,
            "messages": [
                {
                    "role": "system",
                    "content": "Offline shortcut used – no LLM call performed."
                }
            ],
        }
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps(payload, indent=2))
        sys.exit(0)

    # 1️⃣  Read the system prompt
    system_prompt = Path(args.system_prompt_file).read_text().strip()

    # 2️⃣  Build & execute the agent
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    run_result = agent.run(system_prompt)

    final_answer = str(run_result.output).strip()
    verbose_payload = {
        "output": final_answer,
        "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_result.messages],
    }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer)
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
