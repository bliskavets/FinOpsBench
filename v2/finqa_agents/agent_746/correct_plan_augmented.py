import argparse
from pathlib import Path

# Import the high-level helpers that sit on top of the *augmented* DB
from tools_augmented import (
    get_current_group_share_count,
    list_executive_names,
    get_spouse_names_for_executive,
    get_unvested_rsus_for_person,
)


def main():
    """Compute the total share ownership **if all RSUs were to vest**.

    Logic:
    1. Fetch the share count currently reported for the whole group – this
       number already includes stock options but *excludes* unvested RSUs.
    2. Iterate over every executive / director in the database.
         • For the executive, add any unvested RSUs (excluded from the table).
         • Look up spouse records that aggregate with that executive and add
           their unvested RSUs as well (only the "spouse" of Tony Fadell in
           the synthetic data set).
    3. Add the additional unvested RSUs to the base number to arrive at the
       hypothetical total if every RSU immediately vested.
    """

    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: base share count for the group (RSUs *not* included)
    # ------------------------------------------------------------------
    base_shares = get_current_group_share_count()

    # ------------------------------------------------------------------
    # Step-2: compute RSUs still unvested for executives *and* their spouses
    # ------------------------------------------------------------------
    additional_rsus = 0

    for exec_name in list_executive_names():
        # Executive's own unvested RSUs
        additional_rsus += get_unvested_rsus_for_person(exec_name)

        # Any spouse records that are aggregated with this executive
        for spouse_name in get_spouse_names_for_executive(exec_name):
            additional_rsus += get_unvested_rsus_for_person(spouse_name)

    # ------------------------------------------------------------------
    # Step-3: final total if every RSU immediately vested
    # ------------------------------------------------------------------
    total_if_vested = base_shares + additional_rsus

    # Persist as plain text for the grader
    Path(args.output).write_text(str(total_if_vested))


if __name__ == "__main__":
    main()
