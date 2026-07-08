import argparse

from tools_augmented import (
    get_trust_fund_fair_value,
    get_trust_fund_deposits,
    calculate_trust_fund_difference,
    compute_percent_change,
    format_as_percent,
)


def derive_trust_difference(company: str, year: int) -> float:
    """Helper that wraps the two-step retrieval → single subtraction so the
    main() logic stays readable."""
    fair_val = get_trust_fund_fair_value(company, year)
    deposits = get_trust_fund_deposits(company, year)
    return calculate_trust_fund_difference(fair_val, deposits)


def main(output_path: str):
    company = "entergy gulf states"

    # 1. Derive the unrealised gain / (loss) for both years
    diff_2001 = derive_trust_difference(company, 2001)
    diff_2002 = derive_trust_difference(company, 2002)

    # 2. Compute the percent change: 2001 → 2002
    pct_change = compute_percent_change(diff_2001, diff_2002)

    # 3. Present as an integer percentage (to match expected answer format)
    answer = format_as_percent(pct_change, rounding=0)

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the answer using the augmented tool set.")
    parser.add_argument("--output", required=True, help="Path where the answer string should be written.")
    args = parser.parse_args()

    main(args.output)
