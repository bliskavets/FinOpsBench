import argparse

# Import the abstractions (tools) that sit on top of the synthetic DB
from tools import (
    get_operating_lease_commitment,
    get_total_operating_lease_commitments,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer.")
    args = parser.parse_args()

    # ---------------------------------------------------------------------
    # Step-1: Obtain the specific amount due in 2017 using the appropriate
    #         tool abstraction.
    # ---------------------------------------------------------------------
    amount_2017 = get_operating_lease_commitment("2017")  # returns 42.0

    # ---------------------------------------------------------------------
    # Step-2: Obtain the total of all future minimum lease commitments using
    #         a dedicated aggregation tool.
    # ---------------------------------------------------------------------
    total_commitments = get_total_operating_lease_commitments()  # returns 163.0

    # ---------------------------------------------------------------------
    # Step-3: Compute the requested percentage and format per disclosure
    #         conventions (one-decimal precision followed by the % symbol).
    # ---------------------------------------------------------------------
    percent_2017 = amount_2017 / total_commitments * 100.0
    answer_str = f"{percent_2017:.1f}%"  # "25.8%"

    # ---------------------------------------------------------------------
    # Step-4: Persist the answer so the evaluation harness can read it.
    # ---------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
