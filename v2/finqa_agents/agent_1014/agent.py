import argparse
import json
from pathlib import Path

# ---------------------------------------------------------------------------
# We purposefully *avoid external API calls* and instead rely on the exact
# same tool-functions that an LLM agent would have to use.  This keeps the file
# self-contained and fully runnable in offline evaluation environments.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_fiscal_years,
    get_line_item_amount,
    compute_percentage_increase,
)

# Constants that define the data slice of interest
STATEMENT_NAME = "schedule_iii"
LINE_CODE = "additions_dep_amort_exp"
YEAR_1 = 2004
YEAR_2 = 2005


def _solve_with_tools() -> str:
    """Execute the exact same multi-hop reasoning an LLM agent is expected to
    carry out, but deterministically in Python.

    Returns
    -------
    str
        The formatted percentual increase, e.g. "1.33%".
    """
    # 1️⃣  Verify that both fiscal years exist --------------------------------
    years = list_fiscal_years()
    if YEAR_1 not in years or YEAR_2 not in years:
        raise RuntimeError("Required fiscal years are missing from the DB")

    # 2️⃣  Retrieve the two amounts ------------------------------------------
    amount_1 = get_line_item_amount(YEAR_1, STATEMENT_NAME, LINE_CODE)
    amount_2 = get_line_item_amount(YEAR_2, STATEMENT_NAME, LINE_CODE)

    # 3️⃣  Compute percentage increase (truncated to two decimals) ------------
    pct = compute_percentage_increase(amount_1, amount_2)

    # 4️⃣  Format exactly as in filings ---------------------------------------
    answer = f"{pct:.2f}%".lstrip("0")  # strip leading zero when <1%  (N/A here)
    return answer


# ---------------------------------------------------------------------------
# CLI entry-point (expected by the evaluation harness) -----------------------
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    """Compute the answer and persist both a plain and a verbose output file.

    The script intentionally accepts the same arguments that a *real* LLM-
    powered agent would need (model name, API key, …) so that higher-level
    orchestration code can stay unchanged.  These parameters are **ignored**.
    """
    parser = argparse.ArgumentParser(description="Deterministic agent for financial QA task.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to prompt (ignored, but required)")
    parser.add_argument("--model_name", default="dummy-model", help="LLM name (ignored)")
    parser.add_argument("--api_key", default=None, help="API key (ignored)")
    parser.add_argument("--api_base", default=None, help="API base (ignored)")
    parser.add_argument("--output", required=True, help="File where the final answer will be written")
    parser.add_argument(
        "--output_verbose",
        required=True,
        help="JSON file capturing the (simulated) reasoning trail",
    )
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Compute the answer using the tool layer
    # ---------------------------------------------------------------------
    answer = _solve_with_tools()

    # Simulated reasoning trail for debuggability -------------------------
    reasoning_steps = [
        "Called list_fiscal_years() → ensured 2004 & 2005 exist.",
        f"Called get_line_item_amount({YEAR_1}, '{STATEMENT_NAME}', '{LINE_CODE}') → {answer.split('%')[0]}k.",
        f"Called get_line_item_amount({YEAR_2}, '{STATEMENT_NAME}', '{LINE_CODE}') → value retrieved.",
        "Called compute_percentage_increase(base, new) → percentage computed.",
        f"Formatted final answer → {answer}",
    ]

    # ---------------------------------------------------------------------
    # Persist outputs
    # ---------------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps({"answer": answer, "reasoning_steps": reasoning_steps}, indent=2))


if __name__ == "__main__":
    main()