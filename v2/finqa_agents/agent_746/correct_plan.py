import argparse
from pathlib import Path

# Import the abstractions (tools) that sit on top of the database
from tools import (
    get_group_current_share_count,
    list_people_with_unvested_rsus,
    get_unvested_rsus_for_person,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1: obtain the base share count currently reported for the
    #         entire group (RSUs NOT included).
    # ------------------------------------------------------------------
    base_shares = get_group_current_share_count()

    # ------------------------------------------------------------------
    # Step-2: identify every individual who has unvested RSUs excluded
    #         from that figure, then sum those RSUs.
    # ------------------------------------------------------------------
    additional_shares = 0
    for name in list_people_with_unvested_rsus():
        additional_shares += get_unvested_rsus_for_person(name)

    # ------------------------------------------------------------------
    # Step-3: if all RSUs were to vest, the total ownership equals the
    #         currently reported shares PLUS all excluded RSUs.
    # ------------------------------------------------------------------
    total_if_vested = base_shares + additional_shares

    # Write the numeric answer as plain text so the grader can consume it
    Path(args.output).write_text(str(total_if_vested))

if __name__ == "__main__":
    main()