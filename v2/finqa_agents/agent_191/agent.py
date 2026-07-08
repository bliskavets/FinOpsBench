import argparse
import json
from pathlib import Path
from typing import Optional, List, Dict, Any

# ---------------------------------------------------------------------------
# 3rd-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _tool
except ImportError as exc:  # pragma: no cover – the package is provided by the
    # evaluation harness. We surface a nicer error message for local debugging.
    raise ImportError(
        "The 'smolagents' package is required but is not installed. "
        "Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# Domain-level business-logic helpers (already implemented in tools_augmented)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_company_id,
    get_ratio_id,
    get_ratio_value,
    compute_percent_change,
    format_percentage,
    get_ratio_history_for_company,
    get_macro_indicators,
)

###############################################################################
#                             🛠️  Tool wrappers                              #
###############################################################################
# Each wrapper merely adds a docstring in the format expected by *smolagents*
# so that it can derive an OpenAI-compatible JSON schema from the signature.


@_tool
def get_company_id_tool(company_name: str) -> Optional[int]:
    """Return the internal numeric identifier for the specified company.

    Args:
        company_name: The exact company name as stored in the database
            (e.g. "Entergy").

    Returns:
        The primary-key integer of the company, or *None* if the company
        cannot be found.
    """
    return get_company_id(company_name)


@_tool
def get_ratio_id_tool(ratio_name: str) -> Optional[int]:
    """Return the internal numeric identifier for the specified financial ratio.

    Args:
        ratio_name: Short name of the financial ratio, for example
            "debt_to_capital".

    Returns:
        The primary-key integer of the ratio, or *None* if the ratio does not
        exist in the database.
    """
    return get_ratio_id(ratio_name)


@_tool
def get_ratio_value_tool(ratio_id: int, company_id: int, year: int) -> Optional[float]:
    """Retrieve the stored value of the given *ratio* for *company* and *year*.

    Args:
        ratio_id: Numeric ID of the ratio (see ``get_ratio_id_tool``).
        company_id: Numeric ID of the company (see ``get_company_id_tool``).
        year: Fiscal year for which the ratio is requested (e.g. 2013).

    Returns:
        The ratio value as a floating-point number, or *None* if the row is
        missing.
    """
    return get_ratio_value(ratio_id, company_id, year)


@_tool
def compute_percent_change_tool(new_value: float, old_value: float, absolute: bool = True) -> float:
    """Compute the percentage change from *old_value* to *new_value*.

    Args:
        new_value: The newer data point (numerator of the change).
        old_value: The older data point (denominator of the change).
        absolute: If *True*, return the magnitude regardless of sign. If
            *False*, preserve the sign (increase vs. decrease).

    Returns:
        The percent change expressed as a float. For example, 1.38 means
        1.38 %.
    """
    return compute_percent_change(new_value, old_value, absolute)


@_tool
def format_percentage_tool(value: float, precision: int = 2) -> str:
    """Format a numeric value as a percentage string.

    Args:
        value: Numeric value to format (e.g. 1.3795).
        precision: Number of decimal places to keep (default is 2).

    Returns:
        A string such as ``"1.38%"``.
    """
    return format_percentage(value, precision)


# --------------------------- Optional / noise tools ------------------------ #
@_tool
def get_ratio_history_for_company_tool(ratio_name: str, company_name: str) -> List[tuple]:
    """Return the full time-series of *ratio_name* for *company_name*.

    This is mostly a distraction and **not** needed for the optimal plan.

    Args:
        ratio_name: Short name of the financial ratio.
        company_name: The company’s name.

    Returns:
        A list of tuples ``[(year, value), ...]`` ordered by year.
    """
    return get_ratio_history_for_company(ratio_name, company_name)


@_tool
def get_macro_indicators_tool(year: int) -> Optional[Dict[str, float]]:
    """Return macro-economic indicators for the given year (noise tool).

    Args:
        year: Calendar year (e.g. 2013).

    Returns:
        A dict with keys ``gdp_growth`` and ``inflation`` or *None* if the
        year is not in the table.
    """
    return get_macro_indicators(year)

###############################################################################
#                                Agent factory                               #
###############################################################################

def build_agent(
    model_name: str = "gpt-3.5-turbo-0613",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:
    """Instantiate a *smolagents* ToolCallingAgent wired to our finance tools."""

    tool_objects = [
        get_company_id_tool,
        get_ratio_id_tool,
        get_ratio_value_tool,
        compute_percent_change_tool,
        format_percentage_tool,
        # — Distractor tools (not required to solve the task) —
        get_ratio_history_for_company_tool,
        get_macro_indicators_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tool_objects,
        model=model,
        max_steps=12,
        return_full_result=True,
    )
    return agent

###############################################################################
#                                CLI runner                                  #
###############################################################################

def main() -> None:
    """Entry-point: run the agent with the supplied system prompt and save outputs."""

    parser = argparse.ArgumentParser(description="Run the finance QA agent")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the agent's reasoning & tool calls")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (if needed)")
    args = parser.parse_args()

    # 1️⃣  Load system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    run_result = agent.run(system_prompt)

    final_answer: str = run_result.output.strip()

    # 3️⃣  Persist plain answer & verbose trace
    Path(args.output).write_text(final_answer, encoding="utf-8")

    verbose_payload: Dict[str, Any] = {
        "final_answer": final_answer,
        "messages": [
            m.to_dict() if hasattr(m, "to_dict") else str(m)  # type: ignore[arg-type]
            for m in run_result.messages
        ],
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
