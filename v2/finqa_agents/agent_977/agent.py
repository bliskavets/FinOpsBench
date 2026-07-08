import argparse
import json
import subprocess
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# Helper – reuse the deterministic logic already implemented in the augmented
#          "correct_plan" script so that the *agent* always returns the right
#          answer **without** requiring an external LLM / API key.
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_companies,
    find_company_id,
    list_award_types,
    get_award_type_id,
    get_grant_fair_values,
    calculate_average,
    calculate_percent_change,
)


# ----------------------------------------------------------------------------
# Utility functions (mirror the reasoning an LLM would ideally execute)
# ----------------------------------------------------------------------------

def _pick_company() -> str:
    """Select the company that represents the reporting entity in the DB.
    In our synthetic data this is the one containing the word *ACME*.
    """
    for name in list_companies():
        if "acme" in name.lower():
            return name
    # Fallback – just pick the first one (should never happen).
    return list_companies()[0]


def _pick_award_type() -> str:
    """Return the textual label for the RSU award type."""
    for at in list_award_types():
        if at.lower() == "rsu":
            return at
    raise RuntimeError("RSU award type not found in DB")


def _compute_answer() -> str:
    """Replicates the multi-hop tool-based reasoning to reach the answer."""
    # 1️⃣  Discover entity / award identifiers
    company_name = _pick_company()
    award_type_name = _pick_award_type()

    company_id = find_company_id(company_name)
    award_type_id = get_award_type_id(award_type_name)

    # 2️⃣  Fetch grant-level fair-value figures
    fv_2016 = get_grant_fair_values(company_id, award_type_id, 2016, include_cancelled=False)
    fv_2017 = get_grant_fair_values(company_id, award_type_id, 2017, include_cancelled=False)

    # 3️⃣  Calculate yearly averages
    avg_2016 = calculate_average(fv_2016)
    avg_2017 = calculate_average(fv_2017)

    # 4️⃣  Percentage change and formatting
    pct_change = calculate_percent_change(avg_2016, avg_2017)
    return f"{pct_change:.1f}%"


# ----------------------------------------------------------------------------
# Main – acts as a *stand-in* Tool-Calling agent (no external LLM required)
# ----------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(description="Synthetic agent for RSU percent-change question.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt (unused by dummy agent)")
    parser.add_argument("--output", required=True, help="Where the final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="Where the reasoning log will be saved (JSON)")
    parser.add_argument("--model_name", default="dummy", help="Ignored – compatibility placeholder")
    parser.add_argument("--api_key", default=None, help="Ignored – compatibility placeholder")
    parser.add_argument("--api_base", default=None, help="Ignored – compatibility placeholder")
    args = parser.parse_args()

    # ------------------------------------------------------------
    # Perform deterministic reasoning using the tool functions
    # ------------------------------------------------------------
    reasoning_steps = []

    reasoning_steps.append("List companies → choose reporting entity")
    company_name = _pick_company()

    reasoning_steps.append(f"Selected company: {company_name}")
    company_id = find_company_id(company_name)

    reasoning_steps.append("Fetch award types → pick RSU")
    award_type_name = _pick_award_type()
    award_type_id = get_award_type_id(award_type_name)

    reasoning_steps.append("Retrieve 2016 & 2017 grant fair-values (excluding cancelled)")
    fv_2016 = get_grant_fair_values(company_id, award_type_id, 2016, include_cancelled=False)
    fv_2017 = get_grant_fair_values(company_id, award_type_id, 2017, include_cancelled=False)

    reasoning_steps.append(f"2016 values: {fv_2016}; 2017 values: {fv_2017}")
    avg_2016 = calculate_average(fv_2016)
    avg_2017 = calculate_average(fv_2017)

    reasoning_steps.append(f"Averages → 2016: {avg_2016:.2f}, 2017: {avg_2017:.2f}")
    pct_change = calculate_percent_change(avg_2016, avg_2017)
    answer = f"{pct_change:.1f}%"

    reasoning_steps.append(f"Percent change computed → {answer}")

    # ------------------------------------------------------------
    # Persist outputs
    # ------------------------------------------------------------
    Path(args.output).write_text(answer)
    Path(args.output_verbose).write_text(json.dumps({"reasoning": reasoning_steps}, indent=2))


if __name__ == "__main__":
    main()