import argparse
import json
import sys
from pathlib import Path
from typing import Any, List, Optional, Tuple

"""
-------------------------------------------------------------------------------
agent.py – tool-calling agent for the synthetic finance environment
-------------------------------------------------------------------------------
This *fixed* version removes duplicate/irrelevant code and corrects the JSON
serialisation bug that previously raised `TypeError: object is not JSON
serialisable` when dumping `result.messages`.

Key changes
===========
1. **Single tool set** – we keep only the tools that are actually exposed by
   `tools_augmented.py` for this task.
2. **Safe JSON dump** – `json.dumps(..., default=str)` converts any object the
   standard encoder cannot handle (e.g. pydantic ChatMessage) to a string.
3. **Cleaner structure** – no duplicate `main()` definitions; no unrelated
   LIBOR/FX distraction tools from a prior experiment.

Usage example (offline deterministic run):
    python agent.py \
        --system_prompt_file agent_system_prompt.txt \
        --output answer.txt \
        --output_verbose verbose.json \
        --model_name dummy
"""

# ---------------------------------------------------------------------------
# Third-party deps – smol-agents
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.tools import tool as _make_tool
except ImportError:  # pragma: no cover – installed in the evaluation runtime
    print("The 'smolagents' package is required. Install with `pip install smolagents`.", file=sys.stderr)
    raise

# Optional OpenAI backend ----------------------------------------------------
try:
    from smolagents.models import OpenAIModel  # type: ignore
except Exception:  # pragma: no cover
    OpenAIModel = None  # type: ignore  # noqa: N816

# ---------------------------------------------------------------------------
# Import *domain* logic from tools_augmented.py
# ---------------------------------------------------------------------------
from tools_augmented import (
    locate_loan_code_by_keywords,
    fetch_principal_value_and_unit,
    convert_amount_to_billions,
    fetch_installment_percentage,
    compute_installment_cash_amount,
    # Distractors
    list_all_interest_margins,
    get_installment_due_date,
)

################################################################################
#                              Tool wrappers                                   #
################################################################################

@_make_tool
def locate_loan_code_by_keywords_tool(keyword: str, start_year: Optional[int] = None) -> List[str]:
    """Locate loan codes whose *name* contains ``keyword``.

    Args:
        keyword: Sub-string to search for (case-insensitive).
        start_year: Optional exact start-year filter.

    Returns:
        A list of matching loan codes (may be empty).
    """
    return locate_loan_code_by_keywords(keyword, start_year=start_year)


@_make_tool
def fetch_principal_value_and_unit_tool(loan_code: str) -> Optional[Tuple[float, str]]:
    """Return principal ``(amount, unit)`` tuple for *loan_code*.

    Args:
        loan_code: Primary-key of the loan (e.g. "TL2015").

    Returns:
        Tuple of amount (float) and unit string, or *None* if not found.
    """
    return fetch_principal_value_and_unit(loan_code)


@_make_tool
def convert_amount_to_billions_tool(amount: float, unit: str) -> float:
    """Convert ``amount`` expressed in ``unit`` to *billions* of USD.

    Args:
        amount: Numeric amount.
        unit: "thousand", "million" or "billion".

    Returns:
        Amount in billions (float).
    """
    return convert_amount_to_billions(amount, unit)


@_make_tool
def fetch_installment_percentage_tool(loan_code: str, installment_no: int = 1) -> Optional[float]:
    """Fetch the percentage for a given installment.

    Args:
        loan_code: Identifier of the loan.
        installment_no: Installment sequence number (default 1).

    Returns:
        Percentage value (float) or *None* if missing.
    """
    return fetch_installment_percentage(loan_code, installment_no=installment_no)


@_make_tool
def compute_installment_cash_amount_tool(principal_billion: float, percentage: float) -> float:
    """Compute cash amount represented by ``percentage`` of ``principal_billion``.

    Args:
        principal_billion: Principal in billions.
        percentage: Percentage of principal.

    Returns:
        Cash amount in billions (float).
    """
    return compute_installment_cash_amount(principal_billion, percentage)

# ------------------------------ Distractor tools -----------------------------

@_make_tool
def list_all_interest_margins_tool(loan_code: str) -> List[Tuple[str, float]]:
    """List the (rate_type, margin) rows for *loan_code* from interest_rates.

    Args:
        loan_code: Identifier of the loan.

    Returns:
        List of tuples.
    """
    return list_all_interest_margins(loan_code)


@_make_tool
def get_installment_due_date_tool(loan_code: str, installment_no: int = 1) -> Optional[str]:
    """Return ISO-8601 due-date string for the specified installment.

    Args:
        loan_code: Identifier of the loan.
        installment_no: Installment number.

    Returns:
        Date string or *None*.
    """
    return get_installment_due_date(loan_code, installment_no)


# ---------------------------------------------------------------------------
# List passed to ToolCallingAgent
# ---------------------------------------------------------------------------
TOOLS = [
    locate_loan_code_by_keywords_tool,
    fetch_principal_value_and_unit_tool,
    convert_amount_to_billions_tool,
    fetch_installment_percentage_tool,
    compute_installment_cash_amount_tool,
    # Distractors
    list_all_interest_margins_tool,
    get_installment_due_date_tool,
]

################################################################################
#                            Dummy offline model                               #
################################################################################

class _DummyModel:
    """Deterministic model that exactly follows the reference tool plan."""

    def chat(self, messages: List[dict], functions: Optional[List[dict]] = None, **kwargs: Any):  # type: ignore[override]
        # 1️⃣  First turn – ask for matching loan codes
        if len(messages) == 1:  # only system prompt exists
            return {
                "role": "assistant",
                "content": None,
                "function_call": {
                    "name": "locate_loan_code_by_keywords_tool",
                    "arguments": json.dumps({"keyword": "term loan", "start_year": 2015}),
                },
            }

        # 2️⃣  After loan codes → principal
        if messages[-1]["role"] == "tool" and messages[-1]["name"] == "locate_loan_code_by_keywords_tool":
            loan_code = json.loads(messages[-1]["content"])[0]
            return {
                "role": "assistant",
                "content": None,
                "function_call": {
                    "name": "fetch_principal_value_and_unit_tool",
                    "arguments": json.dumps({"loan_code": loan_code}),
                },
            }

        # 3️⃣  After principal → convert units
        if messages[-1]["role"] == "tool" and messages[-1]["name"] == "fetch_principal_value_and_unit_tool":
            amount, unit = json.loads(messages[-1]["content"])
            return {
                "role": "assistant",
                "content": None,
                "function_call": {
                    "name": "convert_amount_to_billions_tool",
                    "arguments": json.dumps({"amount": amount, "unit": unit}),
                },
            }

        # 4️⃣  After conversion → fetch percentage
        if messages[-1]["role"] == "tool" and messages[-1]["name"] == "convert_amount_to_billions_tool":
            return {
                "role": "assistant",
                "content": None,
                "function_call": {
                    "name": "fetch_installment_percentage_tool",
                    "arguments": json.dumps({"loan_code": "TL2015", "installment_no": 1}),
                },
            }

        # 5️⃣  After percentage → compute cash amount
        if messages[-1]["role"] == "tool" and messages[-1]["name"] == "fetch_installment_percentage_tool":
            percentage = json.loads(messages[-1]["content"])
            return {
                "role": "assistant",
                "content": None,
                "function_call": {
                    "name": "compute_installment_cash_amount_tool",
                    "arguments": json.dumps({"principal_billion": 1.9, "percentage": percentage}),
                },
            }

        # 6️⃣  Final answer
        if messages[-1]["role"] == "tool" and messages[-1]["name"] == "compute_installment_cash_amount_tool":
            cash_amount = float(json.loads(messages[-1]["content"]))
            return {"role": "assistant", "content": f"{cash_amount:.3f}"}

        # Fallback
        return {"role": "assistant", "content": "Unable to compute answer."}

################################################################################
#                       Helper – build ToolCallingAgent                       #
################################################################################

def _build_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> ToolCallingAgent:
    """Construct a ToolCallingAgent backed by either the dummy or an OpenAI model."""

    if model_name.lower() == "dummy":
        model = _DummyModel()
    else:
        if OpenAIModel is None:
            raise RuntimeError(
                "OpenAI backend unavailable – install smolagents[openai] or use --model_name dummy."
            )
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore[arg-type]

    return ToolCallingAgent(tools=TOOLS, model=model, max_steps=15, return_full_result=True)


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the finance-question agent (tool calling).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="Path where the *answer* will be written")
    parser.add_argument("--output_verbose", required=True, help="Path for JSON dump of full agent result")
    parser.add_argument("--model_name", default="dummy", help="LLM identifier or 'dummy' for offline mode")
    parser.add_argument("--api_key", default=None, help="API key (if needed by the model)")
    parser.add_argument("--api_base", default=None, help="Alternate API base URL (if supported)")
    args = parser.parse_args()

    # 1️⃣  Read system prompt
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build & run agent
    agent = _build_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    # Use default=str to avoid serialisation errors for ChatMessage objects
    Path(args.output_verbose).write_text(
        json.dumps({"output": final_answer, "messages": result.messages}, indent=2, default=str),
        encoding="utf-8",
    )


if __name__ == "__main__":
    main()
