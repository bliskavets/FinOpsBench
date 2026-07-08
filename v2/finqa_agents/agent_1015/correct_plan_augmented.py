import argparse

# Import the higher-granularity tool set created for the augmented DB
from tools_augmented import (
    get_audit_metadata,
    calculate_total_fin48_release,
    total_accrued_interest_for_audit,
    get_net_interest_penalty_for_year,
)


def compute_total_gross_amount(audit_id: int) -> int:
    """Compute the total gross amount of money the company received from a
    favourable audit, using the *augmented* tool layer.

    Steps (all thousand-dollar units):
      1. Look-up meta-data for the audit to discover its settled fiscal year.
      2. Sum every FIN-48 *release* row tied to this audit.
      3. Sum every accrued-interest row tied to this audit.
      4. Pull the company-wide net interest & penalty figure for the year the
         audit was settled; convert it to its absolute benefit magnitude.
      5. Add the three components and return the result.
    """

    # 1. Audit meta-data (mainly to know which fiscal year it was settled)
    audit_meta = get_audit_metadata(audit_id)
    if audit_meta is None:
        raise ValueError(f"Audit id {audit_id} not found in the DB.")
    settled_fy = audit_meta["settled_fy"]
    if settled_fy is None:
        raise ValueError(
            f"Audit id {audit_id} has not been settled — cannot compute benefit."
        )

    # 2. FIN-48 reserve releases for that audit
    fin48_release = calculate_total_fin48_release(audit_id)
    if fin48_release is None:
        raise ValueError(
            f"No FIN-48 reserve *release* entries located for audit id {audit_id}."
        )

    # 3. Accrued interest related to the same audit
    accrued_interest = total_accrued_interest_for_audit(audit_id)
    if accrued_interest is None:
        raise ValueError(
            f"No accrued-interest rows located for audit id {audit_id}."
        )

    # 4. Company-wide interest & penalties figure for that fiscal year
    net_interest_penalty = get_net_interest_penalty_for_year(settled_fy)
    if net_interest_penalty is None:
        raise ValueError(
            f"No company-wide interest/penalty figure for fiscal year {settled_fy}."
        )

    # The DB stores benefits as negative values – take absolute magnitude
    net_interest_benefit = abs(net_interest_penalty)

    # 5. Combine to obtain the requested gross amount
    total_gross_thousand = fin48_release + accrued_interest + net_interest_benefit
    return total_gross_thousand


def main():
    parser = argparse.ArgumentParser(
        description="Derive the gross cash benefit of the favourable IRS audit (augmented path)."
    )
    parser.add_argument(
        "--output", required=True, help="File path where the answer string will be written."
    )
    args = parser.parse_args()

    # From scenario analysis: the favourable 2003-2004 IRS audit maps to audit_id=1.
    answer_value = compute_total_gross_amount(audit_id=1)

    # Format exactly as expected, e.g. "$ 32885"
    answer_str = f"$ {answer_value}"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
