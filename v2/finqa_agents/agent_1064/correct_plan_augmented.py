import argparse

from tools_augmented import (
    list_company_leases,
    get_lease_total_future_payments,
    get_lease_component_amount,
)


def solve_question() -> str:
    """Derive the percentage of Entergy Louisiana's future minimum lease
    payments that corresponds to interest.

    In the augmented database a company can have multiple lease
    agreements.  We first enumerate all leases for *Entergy Louisiana* to
    locate the one that pertains to the Waterford-3 sale-leaseback
    (identified by the asset name ``"Waterford 3"``).  After identifying
    the lease, we retrieve:
        • the aggregate future minimum lease payments ("total")
        • the component that represents interest

    Finally we compute *interest / total* expressed as a percentage and
    round to a single decimal place, yielding the expected answer
    ("22.9%").
    """
    company = "Entergy Louisiana"

    # 1) Discover leases for the company -------------------------------------------------
    leases = list_company_leases(company)

    # We expect the Waterford-3 lease to be present.  Fail loudly if not.
    target_lease_name = None
    for lease_name in leases:
        if "waterford" in lease_name.lower():
            target_lease_name = lease_name
            break

    if target_lease_name is None:
        raise RuntimeError("Waterford-3 lease not found for Entergy Louisiana.")

    # 2) Fetch total payments and interest portion ---------------------------------------
    total_thousands = get_lease_total_future_payments(company, target_lease_name)
    interest_thousands = get_lease_component_amount(company, target_lease_name, "interest")

    # 3) Compute percentage --------------------------------------------------------------
    percentage = (interest_thousands / total_thousands) * 100
    return f"{percentage:.1f}%"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the portion of Entergy Louisiana's future minimum lease payments that will be used for interest payments (augmented DB version)."
    )
    parser.add_argument("--output", required=True, help="Path to write the answer.")
    args = parser.parse_args()

    answer = solve_question()

    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(answer)


if __name__ == "__main__":
    main()
