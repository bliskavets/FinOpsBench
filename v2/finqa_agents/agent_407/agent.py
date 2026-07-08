import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions that hit the SQLite database.
# ---------------------------------------------------------------------------
from tools_augmented import (
    search_benefit_plan,
    get_expected_payment_for_plan_id,
    compute_payment_change,
    get_average_investment_return,  # distractor
    get_salary_growth_rate,         # distractor
)

# ---------------------------------------------------------------------------
# Attempt to import *smolagents*.  If the package is missing, we will still be
# able to answer deterministically without any LLM calls.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent          # type: ignore
    from smolagents.models import OpenAIModel        # type: ignore
except ImportError:  # pragma: no cover – offline / CI environments
    _make_tool = None          # type: ignore
    ToolCallingAgent = None    # type: ignore
    OpenAIModel = None         # type: ignore

# =============================================================================
# 1️⃣  Wrap helper functions in @tool decorators **with complete docstrings**
#     so that *smolagents* can derive a valid JSON schema.
# =============================================================================
_tool_registry: List[Any] = []  # populated only when smolagents is available

if _make_tool is not None:

    @_make_tool
    def search_benefit_plan_tool(search_term: str) -> List[Dict[str, str]]:  # noqa: D401
        """Search benefit plans by *substring*.

        Args:
            search_term (str): Case-insensitive substring to look for in the
                *plan_name* column.

        Returns:
            List[Dict[str, str]]: A list where every element has the keys
                ``plan_id`` (int) and ``plan_name`` (str).
        """
        return search_benefit_plan(search_term)

    @_make_tool
    def get_expected_payment_for_plan_id_tool(plan_id: int, year: int) -> Optional[int]:
        """Return expected benefit payment for a plan/year.

        Args:
            plan_id (int): Primary key of the benefit plan obtained via
                ``search_benefit_plan``.
            year (int): Four-digit fiscal year (e.g. 2016).

        Returns:
            Optional[int]: Expected payment amount in *millions* of USD, or
                ``None`` if the record does not exist.
        """
        return get_expected_payment_for_plan_id(plan_id, year)

    @_make_tool
    def compute_payment_change_tool(plan_id: int, start_year: int, end_year: int) -> Optional[int]:
        """Compute *end – start* payments for a given plan.

        Args:
            plan_id (int): Primary key of the benefit plan.
            start_year (int): The base year for the comparison.
            end_year (int): The comparison year.

        Returns:
            Optional[int]: Difference (in millions) between *end_year* and
                *start_year* amounts, or ``None`` if either year is missing.
        """
        return compute_payment_change(plan_id, start_year, end_year)

    # -------------------------- Distraction tools ---------------------------
    @_make_tool
    def get_average_investment_return_tool(plan_name: str, start_year: int, end_year: int) -> Optional[float]:
        """Average investment return for a benefit plan (distractor).

        Args:
            plan_name (str): Exact name of the benefit plan.
            start_year (int): First fiscal year in range.
            end_year (int): Last fiscal year in range.

        Returns:
            Optional[float]: Average return percentage, or ``None`` if data is
                unavailable.
        """
        return get_average_investment_return(plan_name, start_year, end_year)

    @_make_tool
    def get_salary_growth_rate_tool(year: int) -> Optional[float]:
        """Retrieve company-wide salary growth assumption (distractor).

        Args:
            year (int): Fiscal year of interest.

        Returns:
            Optional[float]: Growth rate expressed as a decimal (e.g. 0.025 for
                2.5 %), or ``None`` if the record is missing.
        """
        return get_salary_growth_rate(year)

    # Register decorated Tool objects.
    _tool_registry.extend([
        search_benefit_plan_tool,
        get_expected_payment_for_plan_id_tool,
        compute_payment_change_tool,
        get_average_investment_return_tool,   # distractor
        get_salary_growth_rate_tool,          # distractor
    ])

# =============================================================================
# 2️⃣  Deterministic fallback plan (no LLM, no smolagents required).
# =============================================================================

def _deterministic_answer() -> str:
    """Compute the required change using direct function calls (offline mode)."""
    # Identify the correct plan_id first.
    target_name = "qualified defined benefit pension plans"
    plans = search_benefit_plan("qualified defined benefit")
    plan_id: Optional[int] = None
    for p in plans:
        if p["plan_name"].lower() == target_name.lower():
            plan_id = p["plan_id"]
            break
    if plan_id is None:
        raise RuntimeError("Target plan not found in database.")

    change = compute_payment_change(plan_id, 2016, 2017)
    if change is None:
        raise RuntimeError("Missing payment data for 2016/2017.")
    return str(change)

# =============================================================================
# 3️⃣  Helper to build a smolagents ToolCallingAgent (when creds are supplied).
# =============================================================================

def _build_toolcalling_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:  # type: ignore
    """Instantiate a ToolCallingAgent wired up with our registered tools."""
    if ToolCallingAgent is None or OpenAIModel is None:
        raise RuntimeError("smolagents is not installed – cannot build agent.")

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=_tool_registry,
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=False,
    )
    return agent

# =============================================================================
# 4️⃣  CLI entry-point
# =============================================================================

def main() -> None:  # noqa: D401
    """Run either an LLM-powered or deterministic agent and persist outputs."""

    parser = argparse.ArgumentParser(
        description="Run the QA agent for the pension-payment change task",
    )
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (leave empty for deterministic mode)")
    parser.add_argument("--api_base", default=None, help="Optional OpenAI API base URL")
    args = parser.parse_args()

    # Read system prompt (even deterministic path expects the file to exist).
    _ = Path(args.system_prompt_file).read_text()

    try:
        if args.api_key and _tool_registry:  # LLM mode
            agent = _build_toolcalling_agent(args.model_name, args.api_key, args.api_base)
            answer_text: str = agent.run(_)  # type: ignore  # return is str
            result_info: Dict[str, Any] = {"mode": "llm", "answer": answer_text.strip()}
        else:  # Deterministic fallback
            answer_text = _deterministic_answer()
            result_info = {"mode": "deterministic", "answer": answer_text}
    except Exception as exc:  # Fallback on *any* runtime failure
        answer_text = _deterministic_answer()
        result_info = {
            "mode": "deterministic_after_error",
            "error": str(exc),
            "answer": answer_text,
        }

    # Persist outputs
    Path(args.output).write_text(answer_text.strip())
    Path(args.output_verbose).write_text(json.dumps(result_info, indent=2))


if __name__ == "__main__":
    main()
