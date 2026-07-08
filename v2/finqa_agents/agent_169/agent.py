import argparse
import json
import subprocess
from pathlib import Path
from typing import Any, List, Optional, Tuple

# ---------------------------------------------------------------------------
# Third-party dependency (smolagents)
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the eval runner provides this
    raise ImportError(
        "The 'smolagents' package is required.  Install it with\n"
        "    pip install smolagents\n" + str(exc)
    )

# ---------------------------------------------------------------------------
# Domain-specific helpers (our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (  # noqa: F401 – re-exported through wrappers
    list_plans,
    get_plan_id_by_name,
    list_metric_types,
    get_metric_id_by_name,
    list_years_for_plan_metric,
    fetch_metric_amount,
    fetch_contribution_expense,
    compute_percentage_change,
)

###############################################################################
# 1️⃣  Wrap every helper function with a *smolagents* tool decorator          #
###############################################################################


@_tool
def list_plans_tool() -> List[str]:
    """Return the names of all benefit plans stored in the finance database.

    Returns:
        List[str]: A list with the plan names ordered by their internal ID.
    """

    return list_plans()


@_tool
def get_plan_id_by_name_tool(plan_name: str) -> int:
    """Translate a human-readable plan name to its internal numeric ID.

    Args:
        plan_name (str): Case-insensitive plan name, e.g. "401(k) Salary Deferral Program".

    Returns:
        int: The primary-key identifier of the plan inside the database.
    """

    return get_plan_id_by_name(plan_name)


@_tool
def list_metric_types_tool() -> List[Tuple[str, str]]:
    """Enumerate every metric type that exists.

    Returns:
        List[Tuple[str, str]]: Tuples of *(metric_name, unit)* such as
        ("contribution_expense", "million_usd").
    """

    return list_metric_types()


@_tool
def get_metric_id_by_name_tool(metric_name: str) -> int:
    """Resolve a metric name (e.g. "contribution_expense") to its numeric ID.

    Args:
        metric_name (str): Name of the metric as stored in the DB.

    Returns:
        int: Numeric metric ID.
    """

    return get_metric_id_by_name(metric_name)


@_tool
def list_years_for_plan_metric_tool(plan_id: int, metric_id: int) -> List[int]:
    """List fiscal years that have data for a specific (plan, metric) pair.

    Args:
        plan_id (int): Internal plan identifier.
        metric_id (int): Internal metric identifier.

    Returns:
        List[int]: Sorted list of fiscal years, e.g. [2004, 2005, 2006].
    """

    return list_years_for_plan_metric(plan_id, metric_id)


@_tool
def fetch_metric_amount_tool(plan_id: int, metric_id: int, year: int) -> float:
    """Fetch the stored amount for *plan_id*, *metric_id*, *year*.

    Args:
        plan_id (int): Internal plan identifier.
        metric_id (int): Internal metric identifier.
        year (int): Fiscal year.

    Returns:
        float: Numeric amount (unit depends on *metric_id*; for
        contribution_expense it is millions of USD).
    """

    return fetch_metric_amount(plan_id, metric_id, year)


@_tool
def fetch_contribution_expense_tool(plan_name: str, year: int) -> float:
    """Convenience wrapper to pull contribution expense (millions USD).

    Args:
        plan_name (str): Human-readable plan name.
        year (int): Fiscal year.

    Returns:
        float: Contribution expense in millions of USD for the given year.
    """

    return fetch_contribution_expense(plan_name, year)


@_tool
def compute_percentage_change_tool(new_value: float, old_value: float, precision: int = 0) -> str:
    """Compute the percentage change between two numeric values.

    Args:
        new_value (float): The later / comparison value.
        old_value (float): The baseline value.
        precision (int, optional): Number of decimal digits in the formatted
            output. Defaults to 0 (nearest integer).

    Returns:
        str: Formatted percentage string, e.g. "10%" or "9.3%".
    """

    return compute_percentage_change(new_value, old_value, precision=precision)


###############################################################################
# 2️⃣  Agent factory                                                          #
###############################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and wire up a ToolCallingAgent with the financial tools.

    Args:
        model_name (str): Chat-completion model identifier (e.g. "gpt-3.5-turbo-0613").
        api_key (Optional[str]): API key for the model backend.
        api_base (Optional[str]): Custom API base URL.

    Returns:
        ToolCallingAgent: Configured agent ready to run.
    """

    all_tools = [
        list_plans_tool,
        get_plan_id_by_name_tool,
        list_metric_types_tool,
        get_metric_id_by_name_tool,
        list_years_for_plan_metric_tool,
        fetch_metric_amount_tool,
        fetch_contribution_expense_tool,
        compute_percentage_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(
        tools=all_tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )

###############################################################################
# 3️⃣  Utility – JSON-serialise the agent trace                               #
###############################################################################

def _serialise(obj: Any) -> Any:
    """Recursively turn *obj* into something that can be JSON-encoded."""

    if isinstance(obj, (str, int, float, bool)) or obj is None:
        return obj
    if isinstance(obj, list):
        return [_serialise(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}

    # Try pydantic BaseModel (smolagents returns these under the hood)
    try:
        from pydantic import BaseModel  # type: ignore

        if isinstance(obj, BaseModel):
            return obj.dict()
    except Exception:  # pragma: no cover – pydantic optional
        pass

    if hasattr(obj, "__dict__"):
        return {k: _serialise(v) for k, v in vars(obj).items()}

    return str(obj)

###############################################################################
# 4️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Run the LLM-powered agent with the provided system prompt."""

    parser = argparse.ArgumentParser(description="Execute the finance QA agent with tool calling.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file with reasoning trace & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-completion model name")
    parser.add_argument("--api_key", default=None, help="API key for the model backend (if required)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Ensure the SQLite DB exists – create it via the *augmented* generator
    # ---------------------------------------------------------------------
    db_file = Path(__file__).parent / "synthetic_finance.db"
    if not db_file.exists():
        gen_script = Path(__file__).parent / "synthetic_db_generator_augmented.py"
        subprocess.run(["python", str(gen_script)], check=True)

    # ---------------------------------------------------------------------
    # Load system prompt
    # ---------------------------------------------------------------------
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # Build & run agent
    # ---------------------------------------------------------------------
    agent = _build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # ---------------------------------------------------------------------
    # Persist short answer
    # ---------------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")

    # ---------------------------------------------------------------------
    # Persist verbose trace
    # ---------------------------------------------------------------------
    verbose_payload = {
        "answer": final_answer,
        "messages": _serialise(result.messages),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
