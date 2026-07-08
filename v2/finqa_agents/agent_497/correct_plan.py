import argparse
from typing import List, Tuple

# Import the tools that were exposed for agents / plans
from tools import (
    get_amortization_expense,
    search_credit_facilities,
    get_credit_facility_amount,
)


KEYWORDS = [
    "unsecured",
    "revolving",
    "credit",
]

def _pick_revolving_facility(candidates: List[Tuple[int, str]]) -> int:
    """Return the facility_id that best matches the unsecured revolving credit facility.

    The function looks for a description that contains all KEYWORDS (case-insensitive).
    If several satisfy the condition, the first one is chosen. If none satisfy all,
    the first candidate is returned as a fallback.
    """
    for facility_id, desc in candidates:
        lowered = desc.lower()
        if all(k in lowered for k in KEYWORDS):
            return facility_id

    # Fallback – purely defensive; under our synthetic DB we expect an exact match
    if not candidates:
        raise ValueError("No credit facilities found in the database.")
    return candidates[0][0]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Retrieve the 2010 amortization expense (in millions)
    # ------------------------------------------------------------------
    amort_2010 = get_amortization_expense(2010)

    # ------------------------------------------------------------------
    # 2. Identify the unsecured revolving credit facility
    #    We first search by a keyword and then pick the best matching row.
    # ------------------------------------------------------------------
    potential_facilities = search_credit_facilities("revolving")
    facility_id = _pick_revolving_facility(potential_facilities)

    # 3. Obtain its borrowing capacity (in millions)
    facility_amount_mn = get_credit_facility_amount(facility_id)

    # ------------------------------------------------------------------
    # 4. Compute the percentage (amortization / facility) × 100
    # ------------------------------------------------------------------
    percentage = (amort_2010 / facility_amount_mn) * 100.0

    # We match formatting of the expected answer (one decimal place + percent sign)
    answer = f"{percentage:.1f}%"

    # ------------------------------------------------------------------
    # 5. Persist the answer for the evaluation harness
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()