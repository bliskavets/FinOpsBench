import argparse

from tools_augmented import (
    list_obligation_groups,
    get_obligation_types_for_group,
    get_obligation_amount_millions,
    get_total_commitments_for_year,
)


def compute_answer() -> str:
    """Return the requested 2015 percentage as a string like '4%'."""
    target_group = "operating"

    # 1) Sanity-check that the operating group exists and contains the
    #    obligation type we care about (multi-hop reasoning step).
    groups = list_obligation_groups()
    if target_group not in groups:
        raise RuntimeError("Expected 'operating' group to be present in DB.")

    operating_types = get_obligation_types_for_group(target_group)
    if "lease obligations" not in operating_types:
        raise RuntimeError("'lease obligations' not found inside 'operating' group.")

    # 2) Pull the 2015 numbers for the numerator and denominator.
    lease_2015 = get_obligation_amount_millions("lease obligations", 2015)
    total_2015 = get_total_commitments_for_year(2015)

    # 3) Compute whole-number percentage, matching the disclosure's rounding.
    pct = round((lease_2015 / total_2015) * 100)
    return f"{pct}%"


def main():
    parser = argparse.ArgumentParser(description="Compute correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    answer = compute_answer()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
