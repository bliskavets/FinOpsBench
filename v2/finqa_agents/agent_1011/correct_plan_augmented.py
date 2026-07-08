import argparse

# Import augmented tools exposed to the agent.
from tools_augmented import (
    list_all_company_names,
    list_lease_names_for_company,
    get_total_future_minimum_lease_payments,
    get_interest_component_of_lease,
    compute_percentage,
)


TARGET_COMPANY_KEYWORD = "Entergy Louisiana"
TARGET_LEASE_KEYWORD = "Waterford 3"


def pick_company_name() -> str:
    """Return the exact company name that contains the keyword.

    This mimics an agent first *discovering* the correct company by calling
    `list_all_company_names()` and then selecting the one that matches the
    textual clue from the scenario description.
    """
    for name in list_all_company_names():
        if TARGET_COMPANY_KEYWORD.lower() in name.lower():
            return name
    raise RuntimeError("Target company not found in DB – database mismatch.")


def pick_lease_name(company: str) -> str:
    """Return the exact lease name that contains the keyword for the company."""
    for lease_name in list_lease_names_for_company(company):
        if TARGET_LEASE_KEYWORD.lower() in lease_name.lower():
            return lease_name
    raise RuntimeError(
        f"Target lease not found for company '{company}' – database mismatch."
    )


def main():
    parser = argparse.ArgumentParser(
        description="Compute portion of future minimum lease payments used for interest."
    )
    parser.add_argument("--output", required=True, help="Path to save the answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # STEP 1 – identify the correct (company, lease) pair via discovery.
    # ------------------------------------------------------------------
    company_name = pick_company_name()
    lease_name = pick_lease_name(company_name)

    # ------------------------------------------------------------------
    # STEP 2 – fetch the numeric primitives with dedicated tools.
    # ------------------------------------------------------------------
    total_payment_thousands = get_total_future_minimum_lease_payments(
        company_name, lease_name
    )
    interest_thousands = get_interest_component_of_lease(company_name, lease_name)

    # ------------------------------------------------------------------
    # STEP 3 – compute the percentage using a generic math helper.
    # ------------------------------------------------------------------
    answer_str = compute_percentage(interest_thousands, total_payment_thousands, precision=1)

    # ------------------------------------------------------------------
    # Output
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer_str)


if __name__ == "__main__":
    main()
