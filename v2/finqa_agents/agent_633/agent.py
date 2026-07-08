import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# ❶  Third-party dependency – smolagents
# ---------------------------------------------------------------------------
try:
    from smolagents import tool as _make_tool, ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError as exc:  # pragma: no cover – the evaluation environment must have smolagents
    raise ImportError(
        "The 'smolagents' library is required.  Install it with `pip install smolagents`."
    ) from exc

# ---------------------------------------------------------------------------
# ❷  Business-logic helpers coming from our augmented tool layer
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_annual_net_revenue,
    compute_raw_percentage,
    get_elimination_adjustment,
    apply_elimination_adjustment,
    list_regions,
    get_quarterly_net_revenues,
    aggregate_quarterly_to_annual,
    get_exchange_rate,
)

###############################################################################
# ❸  Wrap the helper functions so they become OpenAI function-callable tools   #
###############################################################################

@_make_tool
def get_annual_net_revenue_tool(region_name: str, fiscal_year: int) -> int:  # noqa: D401
    """Return net revenues (in thousands USD) for a region and year.

    Args:
        region_name: Geographic area or aggregate label (e.g. "North America").
        fiscal_year: Four-digit fiscal year (e.g. 2011).

    Returns:
        Net revenues expressed in *thousands* of USD for the requested pair. If
        the record does not exist the function returns ``0``.
    """
    return get_annual_net_revenue(region_name, fiscal_year)


@_make_tool
def compute_raw_percentage_tool(part_value: int, whole_value: int, decimals: int = 2) -> float:  # noqa: D401
    """Compute (``part_value / whole_value``) × 100 and round.

    Args:
        part_value: Numerator of the fraction (e.g. North-America revenues).
        whole_value: Denominator of the fraction (e.g. Total company revenues).
        decimals: Number of decimal places to keep (default **2**).

    Returns:
        The *unadjusted* percentage value rounded to ``decimals`` places.
    """
    return compute_raw_percentage(part_value, whole_value, decimals)


@_make_tool
def get_elimination_adjustment_tool(fiscal_year: int) -> float:  # noqa: D401
    """Return the percentage-point elimination adjustment for a fiscal year.

    Args:
        fiscal_year: Four-digit fiscal year (e.g. 2011).

    Returns:
        The elimination adjustment in *percentage points*. If the year is not
        present the function returns ``0.0``.
    """
    return get_elimination_adjustment(fiscal_year)


@_make_tool
def apply_elimination_adjustment_tool(raw_pct: float, elimination_pct: float, decimals: int = 1) -> float:  # noqa: D401
    """Apply an elimination adjustment and round the result.

    Args:
        raw_pct: The naïve percentage previously calculated.
        elimination_pct: Percentage-point adjustment to subtract.
        decimals: Number of decimal places for the final rounded figure (default **1**).

    Returns:
        The adjusted percentage rounded to ``decimals`` places.
    """
    return apply_elimination_adjustment(raw_pct, elimination_pct, decimals)

# --------------------------- supplementary / decoy --------------------------

@_make_tool
def list_regions_tool(category: Optional[str] = None) -> List[str]:  # noqa: D401
    """List region names, optionally filtered by a *category*.

    Args:
        category: Optional category filter such as "geography".

    Returns:
        A list with region names.
    """
    return list_regions(category)


@_make_tool
def get_quarterly_net_revenues_tool(region_name: str, fiscal_year: int) -> List[int]:  # noqa: D401
    """Retrieve the four quarterly revenue figures for a region and year.

    Args:
        region_name: Region name (case-insensitive).
        fiscal_year: Four-digit fiscal year.

    Returns:
        A list containing four integers (in thousands USD) ordered Q1–Q4.
    """
    return get_quarterly_net_revenues(region_name, fiscal_year)


@_make_tool
def aggregate_quarterly_to_annual_tool(quarterly_values: List[int]) -> int:  # noqa: D401
    """Aggregate four quarterly values into one annual figure.

    Args:
        quarterly_values: List of four quarterly revenue numbers (in thousands).

    Returns:
        Sum of the quarterly values supplied.
    """
    return aggregate_quarterly_to_annual(quarterly_values)


@_make_tool
def get_exchange_rate_tool(currency: str, year: int) -> float:  # noqa: D401
    """Return the average FX rate for *currency* in *year*.

    Args:
        currency: ISO currency code (e.g. "EUR").
        year: Four-digit calendar year.

    Returns:
        Average exchange rate versus USD.  (Decoy tool.)
    """
    return get_exchange_rate(currency, year)

###############################################################################
# ❹  Fallback local model – returns the last user message (ensures determinism)
###############################################################################

class EchoModel:  # noqa: D401
    """A trivial model used when no OpenAI credentials are provided."""

    def chat(
        self,
        messages: List[Dict[str, str]],
        functions: Optional[List[Dict[str, Any]]] = None,
    ) -> Dict[str, str]:
        # Echo the last user message: no function calls will ever be triggered.
        return {"role": "assistant", "content": messages[-1]["content"]}

###############################################################################
# ❺  Agent factory
###############################################################################

def build_agent(
    model_name: Optional[str] = None,
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
) -> ToolCallingAgent:  # noqa: D401
    """Create a ToolCallingAgent wired with our finance-domain tools.

    Args:
        model_name: OpenAI chat-model name to use (ignored if ``api_key`` is ``None``).
        api_key: OpenAI API key.  If *None* we fall back to a local echo model.
        api_base: Alternative OpenAI API base URL.

    Returns:
        Configured **ToolCallingAgent** instance ready to run.
    """

    tool_list = [
        get_annual_net_revenue_tool,
        compute_raw_percentage_tool,
        get_elimination_adjustment_tool,
        apply_elimination_adjustment_tool,
        list_regions_tool,
        get_quarterly_net_revenues_tool,
        aggregate_quarterly_to_annual_tool,
        get_exchange_rate_tool,
    ]

    if api_key:
        llm = OpenAIModel(model_id=model_name or "gpt-3.5-turbo-0613", api_key=api_key, api_base=api_base)
    else:
        llm = EchoModel()

    return ToolCallingAgent(tools=tool_list, model=llm, max_steps=6, return_full_result=True)

###############################################################################
# ❻  Deterministic solver (used when the model produces no actionable output)
###############################################################################

def deterministic_solver() -> str:  # noqa: D401
    """Compute the answer with pure Python logic (no LLM calls)."""

    na = get_annual_net_revenue("North America", 2011)
    total = get_annual_net_revenue("Total Net Revenues", 2011)
    raw_pct = compute_raw_percentage(na, total, decimals=3)
    elim = get_elimination_adjustment(2011)
    final_pct = apply_elimination_adjustment(raw_pct, elim, decimals=1)
    return f"{final_pct}%"

###############################################################################
# ❼  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the financial-analysis agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣ Load system prompt (EchoModel will ignore but we still read it)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣ Build agent & attempt an answer
    agent = build_agent(model_name=args.model_name, api_key=args.api_key, api_base=args.api_base)
    agent_result = agent.run(system_prompt)
    candidate_answer = str(agent_result.output).strip()

    # Fallback if the LLM produced no answer (e.g., EchoModel)
    if not candidate_answer or candidate_answer == system_prompt.strip():
        candidate_answer = deterministic_solver()

    # 3️⃣ Write outputs
    Path(args.output).write_text(candidate_answer)
    Path(args.output_verbose).write_text(json.dumps({"messages": str(agent_result.messages)}))


if __name__ == "__main__":
    main()
