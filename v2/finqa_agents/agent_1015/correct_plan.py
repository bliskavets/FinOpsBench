import argparse
from tools import (
    get_fin48_release_for_audit,
    get_accrued_interest_for_audit,
    get_net_interest_penalty_for_year,
)


def compute_total_gross_amount(audit_id: int, fiscal_year: int) -> int:
    """Compute total gross amount of money received from a favourable audit.

    Components contributing to the gross amount:
    1. FIN 48 reserve released (benefit) for that specific audit.
    2. Accrued interest tied to the same audit.
    3. Company-wide net interest & penalty benefit for the fiscal year in which
       the audit was settled (absolute value is taken, since benefit is stored
       as a negative number).
    """
    fin48_release = get_fin48_release_for_audit(audit_id)
    if fin48_release is None:
        raise ValueError(f"No FIN 48 release found for audit_id={audit_id}")

    accrued_interest = get_accrued_interest_for_audit(audit_id)
    if accrued_interest is None:
        raise ValueError(f"No accrued interest found for audit_id={audit_id}")

    net_interest_penalty = get_net_interest_penalty_for_year(fiscal_year)
    if net_interest_penalty is None:
        raise ValueError(f"No interest/penalty data for fiscal year {fiscal_year}")

    # Convert the company-wide figure to its absolute benefit magnitude.
    net_interest_benefit = abs(net_interest_penalty)

    total = fin48_release + accrued_interest + net_interest_benefit
    return total


def main():
    parser = argparse.ArgumentParser(description="Calculate total gross amount from favourable audit and write it to a file.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # For this scenario the favourable settlement is audit_id=1 and occurred in fiscal year 2010.
    total_thousands = compute_total_gross_amount(audit_id=1, fiscal_year=2010)

    # Present the answer following the required formatting, e.g., "$ 32885"
    answer = f"$ {total_thousands}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
