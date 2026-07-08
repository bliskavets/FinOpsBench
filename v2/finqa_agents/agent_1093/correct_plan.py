import argparse
from tools import get_commitment_amount, get_total_purchase_commitments


def main():
    parser = argparse.ArgumentParser(description="Compute percentage of total purchase commitments due after 2020 using provided tools.")
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: Retrieve the amount of commitments that are scheduled
    #         to be paid after 2020. In the disclosure table this bucket
    #         is labeled "thereafter". We treat it as the value for all
    #         years beyond 2020.
    # ------------------------------------------------------------------
    commitments_after_2020 = get_commitment_amount("thereafter")  # returns value in millions

    # ------------------------------------------------------------------
    # Step 2: Retrieve the grand total of enforceable and legally binding
    #         purchase commitments from the company-wide summary table.
    # ------------------------------------------------------------------
    total_commitments = get_total_purchase_commitments()  # also in millions

    # ------------------------------------------------------------------
    # Step 3: Compute the percentage share of commitments that are due
    #         after 2020 relative to the total.
    # ------------------------------------------------------------------
    percentage = (commitments_after_2020 / total_commitments) * 100.0

    # Round to one decimal place because the narrative answer is expected
    # in that precision (as seen in the source disclosure: 24.7%).
    answer = f"{percentage:.1f}%"

    # ------------------------------------------------------------------
    # Step 4: Write the answer to the requested output destination.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()