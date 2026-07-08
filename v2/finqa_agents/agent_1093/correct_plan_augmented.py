import argparse
from tools_augmented import (
    list_long_term_periods,
    map_period_label_to_code,
    get_long_term_commitment_amount,
    get_commitments_total,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute percentage of total purchase commitments due after 2020 using *augmented* tools."
    )
    parser.add_argument("--output", required=True, help="Path to output answer file")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Discover which human-readable period labels exist for long-term
    #    commitments.  We expect to find the label "thereafter" among
    #    them, but we make no hard assumption other than searching for
    #    the word itself.
    # ------------------------------------------------------------------
    period_labels = list_long_term_periods()
    if "thereafter" not in period_labels:
        raise RuntimeError("Required period label 'thereafter' not found in database; cannot proceed.")

    # ------------------------------------------------------------------
    # 2) Translate that human label into the internal period_code used in
    #    the long_term_commitments table (e.g. "LT1").  This indirection
    #    exists only in the augmented DB version.
    # ------------------------------------------------------------------
    code_for_thereafter = map_period_label_to_code("thereafter")

    # ------------------------------------------------------------------
    # 3) Retrieve the dollar amount (in millions) associated with that
    #    long-term bucket.
    # ------------------------------------------------------------------
    commitments_after_2020 = get_long_term_commitment_amount(code_for_thereafter)

    # ------------------------------------------------------------------
    # 4) Obtain the company-wide total of enforceable purchase
    #    commitments.  The default category "enforceable_total" ties back
    #    to the SEC footnote table.
    # ------------------------------------------------------------------
    total_commitments = get_commitments_total()

    # ------------------------------------------------------------------
    # 5) Compute percentage share and format to one decimal place plus
    #    percent sign, matching the disclosure precision (24.7%).
    # ------------------------------------------------------------------
    percentage = (commitments_after_2020 / total_commitments) * 100.0
    answer = f"{percentage:.1f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
