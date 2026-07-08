import argparse

# Import augmented tool layer
from tools_augmented import (
    list_lease_categories,
    get_commitment_amount,
    get_total_commitments_for_category,
)


def _find_operating_category() -> str:
    """Return the exact lease-category label that corresponds to *operating* leases.

    We perform a case-insensitive search through all categories in case the
    underlying DB decides to use an unexpected capitalisation (e.g.
    "Operating" vs "operating").  If multiple candidates exist that match the
    word "operating" we pick the first; if none are found we raise.
    """
    for name in list_lease_categories():
        if name.lower() == "operating":
            return name
    raise RuntimeError("No operating lease category found in the database.")


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percent of operating-lease commitments due in 2017.")
    parser.add_argument("--output", required=True, help="File to write the answer string.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Identify the correct category label for operating leases.
    # ------------------------------------------------------------------
    operating_category = _find_operating_category()  # e.g. "operating"

    # ------------------------------------------------------------------
    # 2. Retrieve the amount due in 2017 for that category via tool call.
    # ------------------------------------------------------------------
    amount_2017 = get_commitment_amount(operating_category, "2017")  # 42.0

    # ------------------------------------------------------------------
    # 3. Retrieve the total commitment across *all* periods for the same
    #    category via a different aggregation tool.
    # ------------------------------------------------------------------
    total_commitments = get_total_commitments_for_category(operating_category)  # 163.0

    # ------------------------------------------------------------------
    # 4. Compute percentage and format with one-decimal precision followed
    #    by the percent sign.
    # ------------------------------------------------------------------
    percent = amount_2017 / total_commitments * 100.0
    answer = f"{percent:.1f}%"  # "25.8%"

    # ------------------------------------------------------------------
    # 5. Persist answer for evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
