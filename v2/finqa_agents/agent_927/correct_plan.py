import argparse
from typing import Optional

# Import the high-level abstractions exposed to an agent
from tools import (
    find_facility_id_by_description,
    get_facility_commitment_amount_millions,
    get_loc_outstanding_millions,
)


def _compute_utilisation_percentage(company: str, facility_keyword: str, utilisation_date: str) -> Optional[str]:
    """Return the utilisation percentage (formatted like "3.1%") for *company*’s
    credit facility whose *description* contains *facility_keyword* on
    *utilisation_date* (ISO YYYY-MM-DD). If any piece of information is missing
    in the synthetic DB, return None.
    """

    facility_id = find_facility_id_by_description(company, facility_keyword)
    if facility_id is None:
        return None

    commitment = get_facility_commitment_amount_millions(facility_id)
    utilised = get_loc_outstanding_millions(facility_id, utilisation_date)

    if commitment is None or utilised is None:
        return None

    pct = round((utilised / commitment) * 100, 1)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute utilisation percentage for Entergy Texas credit facility.")
    parser.add_argument("--output", required=True, help="Path where the answer should be written")
    args = parser.parse_args()

    answer = _compute_utilisation_percentage(
        company="Entergy Texas",
        facility_keyword="august 2021",  # key phrase uniquely identifying the facility
        utilisation_date="2016-12-31",
    )

    if answer is None:
        raise RuntimeError("Required data not found in synthetic_finance.db – cannot compute the answer.")

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
