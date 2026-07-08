import argparse
from pathlib import Path

# Import the abstractions (tools) that sit on top of the SQLite DB
from tools import (
    get_impairment_charge,
    get_remaining_goodwill,
    compute_pre_impairment_goodwill,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: Gather the atomic facts needed to solve the task via tools
    # ------------------------------------------------------------------
    reporting_unit = "Surface Mining & Technology"
    impairment_date = "2016-10-01"  # ISO-8601 (October 1, 2016)

    impairment_charge = get_impairment_charge(reporting_unit, impairment_date)
    remaining_goodwill = get_remaining_goodwill(reporting_unit, impairment_date)

    # ------------------------------------------------------------------
    # Step-2: Derive the requested figure using business logic
    # ------------------------------------------------------------------
    pre_impairment_goodwill = compute_pre_impairment_goodwill(
        impairment_charge, remaining_goodwill
    )

    # ------------------------------------------------------------------
    # Step-3: Persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    output_path = Path(args.output)
    output_path.write_text(str(pre_impairment_goodwill))


if __name__ == "__main__":
    main()
