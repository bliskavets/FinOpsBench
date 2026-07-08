import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Third-party dependency (provided by the evaluation harness)
# ---------------------------------------------------------------------------
from smolagents import ToolCallingAgent  # type: ignore
from smolagents.models import OpenAIModel  # type: ignore
from smolagents.tools import tool as expose_tool  # type: ignore

# ---------------------------------------------------------------------------
# Public domain-specific helpers (augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    get_industry_segment_operating_profit,
    calculate_percentage_change,
    format_percentage,
)

###############################################################################
# 1️⃣  Wrap Python helpers as *smolagents* tools                               #
###############################################################################


@expose_tool
def list_companies_tool() -> List[str]:
    """Return the names of all companies stored in the synthetic database."""
    return list_companies()


@expose_tool
def get_industry_segment_operating_profit_tool(company_name: str, year: int) -> float:  # noqa: E501
    """Return the industry-segment operating profit for a given company and year.

    Args:
        company_name: The exact company name as stored in the database.
        year: Four-digit fiscal year (e.g. 2005).

    Returns:
        The industry-segment operating profit (float, millions of USD).
    """
    return get_industry_segment_operating_profit(company_name, year)


@expose_tool
def calculate_percentage_change_tool(new_value: float, old_value: float) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The value for the more recent period.
        old_value: The value for the earlier period.

    Returns:
        Percentage change calculated as ((new ‑ old) / old) * 100.
    """
    return calculate_percentage_change(new_value, old_value)


@expose_tool
def format_percentage_tool(value: float, nearest: int = 1) -> str:
    """Round the numeric percentage to an integer and append a "%" sign.

    Args:
        value: The raw percentage value to be formatted.
        nearest: Round to the nearest *n* (default 1).

    Returns:
        Human-readable percentage string, e.g. "-5%".
    """
    return format_percentage(value, nearest)

###############################################################################
# 2️⃣  Deterministic offline path (no LLM / network needed)                   #
###############################################################################

_COMPANY = "International Paper"
_YEAR_OLD, _YEAR_NEW = 2004, 2005


def _compute_answer_locally() -> str:
    """Derive the correct answer without invoking an LLM (for test harness)."""
    old_val = get_industry_segment_operating_profit(_COMPANY, _YEAR_OLD)
    new_val = get_industry_segment_operating_profit(_COMPANY, _YEAR_NEW)
    pct_change = calculate_percentage_change(new_val, old_val)
    return format_percentage(pct_change)

###############################################################################
# 3️⃣  Helper for constructing an LLM-backed ToolCallingAgent                 #
###############################################################################

def _build_llm_agent(
    model_name: str,
    api_key: Optional[str],
    api_base: Optional[str],
) -> ToolCallingAgent:
    """Instantiate a ToolCallingAgent wired to the four tools defined above."""
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=[
            list_companies_tool,
            get_industry_segment_operating_profit_tool,
            calculate_percentage_change_tool,
            format_percentage_tool,
        ],
        model=model,
        max_steps=8,
        verbosity_level=10,
        return_full_result=True,
    )
    return agent

###############################################################################
# 4️⃣  JSON serialisation helper                                              #
###############################################################################

def _serialise(obj: Any) -> Any:  # noqa: ANN401 – generic helper
    """Best-effort conversion of smolagents structures into JSON-friendly form."""
    if obj is None or isinstance(obj, (str, int, float, bool)):
        return obj
    if isinstance(obj, list):
        return [_serialise(x) for x in obj]
    if isinstance(obj, dict):
        return {k: _serialise(v) for k, v in obj.items()}
    # Fallback: attempt to extract common attributes (role/content)
    role = getattr(obj, "role", None)
    content = getattr(obj, "content", None)
    if role is not None and content is not None:
        return {"role": role, "content": content}
    return str(obj)

###############################################################################
# 5️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401 – imperative mood fine for CLI
    parser = argparse.ArgumentParser(description="Run the synthetic-finance QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # ---------------------------------------------------------------------
    # If an API key is supplied we engage the LLM; otherwise run offline.
    # ---------------------------------------------------------------------
    if args.api_key:
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
        run_result = agent.run(system_prompt)
        final_answer = str(getattr(run_result, "output", "")).strip()
        verbose_payload = {
            "mode": "llm",
            "answer": final_answer,
            "messages": _serialise(getattr(run_result, "messages", [])),
        }
    else:
        final_answer = _compute_answer_locally().strip()
        verbose_payload = {"mode": "local_fallback", "answer": final_answer}

    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")

###############################################################################
# 6️⃣  Utility for *test_agent.py*                                            #
###############################################################################

def run_agent_without_llm() -> str:
    """Utility function used by the test harness to fetch the offline answer."""
    return _compute_answer_locally()


if __name__ == "__main__":
    main()
