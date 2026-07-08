import argparse
from typing import Optional

# Import the high-level abstractions created for the synthetic DB
from tools import (
    get_facility_id_by_keyword,
    get_facility_commitment_musd,
    get_letters_of_credit_musd,
    get_loans_outstanding_musd,
)


AS_OF_DATE = "2017-12-31"  # ISO-formatted reporting date from the question
FACILITY_KEYWORD = "nuclear fuel company vie"  # robust keyword to locate the facility


def compute_utilisation_pct() -> str:
    """Return the utilisation percentage for the facility on 31-Dec-2017.

    The logic purposefully uses several distinct tool calls so that an agent
    must chain them together when attempting to replicate the calculation.
    """
    # 1. Identify the facility that matches the keyword appearing in the narrative.
    facility_id: Optional[int] = get_facility_id_by_keyword(FACILITY_KEYWORD)
    if facility_id is None:
        raise RuntimeError("Target credit facility not found in the database")

    # 2. Retrieve the commitment (i.e., total size) of the credit facility.
    commitment_musd: float = get_facility_commitment_musd(facility_id)

    # 3. Obtain the two utilisation components separately.
    loc_musd: float = get_letters_of_credit_musd(facility_id, AS_OF_DATE)
    loans_musd: float = get_loans_outstanding_musd(facility_id, AS_OF_DATE)

    # 4. Combine the components and compute the utilisation percentage.
    total_drawn_musd: float = loc_musd + loans_musd
    utilisation_pct: float = round((total_drawn_musd / commitment_musd) * 100, 1)

    # 5. Present in conventional percentage string format (e.g., "56.7%").
    return f"{utilisation_pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer for the task.")
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = compute_utilisation_pct()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
