import argparse
import json
from pathlib import Path
from typing import Optional, List

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
except ImportError as exc:  # pragma: no cover
    raise ImportError(
        "The 'smolagents' package is required. Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-specific logic – public functions defined in tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_years,
    list_obligation_categories,
    get_obligation_amount,
    is_category_included_in_total,
    get_reported_total_commitments,
    sum_included_obligations,
    calculate_percentage,
    get_random_misc_obligation,
)

###############################################################################
# smolagents tool wrappers – EVERY function carries an explicit return-type
# annotation because smolagents requires it when building the JSON schema.
###############################################################################


@_make_tool
def list_available_years_tool() -> List[str]:
    """Return a list of all calendar-year labels present in the obligations DB.

    Returns:
        list[str]: Year labels such as "2016", "2019", "thereafter", etc.
    """

    return list_available_years()


@_make_tool
def list_obligation_categories_tool(included_only: Optional[bool] = None) -> List[str]:
    """Return obligation-category names, optionally filtered by inclusion flag.

    Args:
        included_only (bool | None):
            • True  – return only categories that are *included* in the company-reported totals.
            • False – return only categories that are *excluded* from the totals.
            • None  – return **all** categories regardless of inclusion status.

    Returns:
        list[str]: The obligation-category names that satisfy the filter.
    """

    return list_obligation_categories(included_only)


@_make_tool
def get_obligation_amount_tool(year: str, category: str) -> float:
    """Return the amount (in millions) for the requested *category* in *year*.

    Args:
        year (str): Calendar-year label (e.g., "2016").
        category (str): Obligation category (e.g., "lease").

    Returns:
        float: Dollar amount in millions.
    """

    return get_obligation_amount(year, category)


@_make_tool
def is_category_included_in_total_tool(category: str) -> bool:
    """Check whether *category* is counted in the company-reported totals.

    Args:
        category (str): Obligation category to test (e.g., "lease").

    Returns:
        bool: True if included, False otherwise.
    """

    return is_category_included_in_total(category)


@_make_tool
def get_reported_total_commitments_tool(year: str) -> float:
    """Return the company-reported *total future minimum commitments* for *year*.

    Args:
        year (str): Calendar-year label (e.g., "2016").

    Returns:
        float: Total future commitments in millions.
    """

    return get_reported_total_commitments(year)


@_make_tool
def sum_included_obligations_tool(year: str) -> float:
    """Dynamically sum all obligation categories that feed into the published total.

    Args:
        year (str): Calendar-year label (e.g., "2016").

    Returns:
        float: Sum of included obligations (millions).
    """

    return sum_included_obligations(year)


@_make_tool
def calculate_percentage_tool(part: float, whole: float, precision: int = 0) -> str:
    """Return what percentage *part* represents of *whole*.

    Args:
        part (float): Numerator of the percentage calculation.
        whole (float): Denominator of the percentage calculation.
        precision (int, optional): Decimal-places to round to. Defaults to 0.

    Returns:
        str: Percentage value formatted with a trailing '%' sign (e.g., "12%" or "12.3%").
    """

    return calculate_percentage(part, whole, precision)


@_make_tool
def get_random_misc_obligation_tool(year: str) -> float:
    """Return the amount of the *irrelevant* 'misc' obligation category for *year*.

    Args:
        year (str): Calendar-year label.

    Returns:
        float: Miscellaneous obligation amount in millions.
    """

    return get_random_misc_obligation(year)


# ---------------------------------------------------------------------------
# Helper – construct the ToolCallingAgent
# ---------------------------------------------------------------------------

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Create and return a smolagents ToolCallingAgent wired to our tools."""

    tools = [
        list_available_years_tool,
        list_obligation_categories_tool,
        get_obligation_amount_tool,
        is_category_included_in_total_tool,
        get_reported_total_commitments_tool,
        sum_included_obligations_tool,
        calculate_percentage_tool,
        get_random_misc_obligation_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    return ToolCallingAgent(tools=tools, model=model, max_steps=12, return_full_result=True)


# ---------------------------------------------------------------------------
# Offline deterministic execution path (for CI or --model_name offline)
# ---------------------------------------------------------------------------

def _run_offline() -> str:
    """Compute the correct answer deterministically without an LLM."""

    lease = get_obligation_amount("2016", "lease")
    total = get_reported_total_commitments("2016")
    return calculate_percentage(lease, total, precision=0)


# ---------------------------------------------------------------------------
# CLI entry point
# ---------------------------------------------------------------------------

def main():  # noqa: D401
    """Run the agent on the supplied system prompt and persist the answer."""

    parser = argparse.ArgumentParser(description="Run the financial Q&A agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file where the agent's reasoning & tool-call history will be stored",
    )
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="OpenAI / Azure chat-model identifier")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (env override)")
    parser.add_argument("--api_base", default=None, help="Optional custom API base URL")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt: str = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Either run offline or via LLM
    if args.model_name.lower() in {"offline", "dummy", "stub"}:
        final_answer = _run_offline().strip()
        verbose_payload = {
            "mode": "offline",
            "output": final_answer,
            "messages": [],
        }
    else:
        agent = _build_agent(args.model_name, args.api_key, args.api_base)
        agent_result = agent.run(system_prompt)
        final_answer = agent_result.output.strip()
        verbose_payload = {
            "mode": "llm",
            "output": agent_result.output,
            "messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in agent_result.messages],
        }

    # 3️⃣  Persist results
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
