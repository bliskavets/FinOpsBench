import argparse
from tools_augmented import (
    list_component_codes,
    get_component_name,
    get_component_balance_billion,
    get_component_share_percent,
    compute_total_portfolio,
)

TARGET_DATE = "2014-12-31"


def pick_heloc_component_code() -> str:
    """Return the component_code that corresponds to Home-Equity Lines of Credit.

    The augmented DB stores a list of generic component codes.  To remain
    agnostic about the exact code, we look it up dynamically by searching for
    the component whose *name* contains the substring "home-equity" (case
    insensitive).  This adds one extra reasoning hop for the agent (and for
    this scripted solution) compared with the minimal environment, because we
    must first translate the high-level concept into the concrete code.
    """
    for code in list_component_codes():
        name = get_component_name(code).lower()
        if "home-equity" in name:
            return code
    raise RuntimeError("Could not find the HELOC component code in the database.")


def derive_total_portfolio() -> str:
    """Compute the total loan portfolio size (in billions) for TARGET_DATE.

    Steps:
    1. Identify the component code that corresponds to home-equity lines of
       credit (HELOC).  We do this via the helper above which scans the meta
       table.
    2. Fetch the balance and share-percentage for that component on the target
       snapshot date using dedicated tools.
    3. Compute the total portfolio size using the proportion relationship.
    4. Round to the nearest full billion and return the result as a *string*
       because the evaluation harness expects textual output.
    """
    heloc_code = pick_heloc_component_code()

    balance = get_component_balance_billion(TARGET_DATE, heloc_code)
    share_pct = get_component_share_percent(TARGET_DATE, heloc_code)

    total_billion = compute_total_portfolio(balance, share_pct)

    return str(int(round(total_billion)))


def main():
    parser = argparse.ArgumentParser(description="Compute the correct answer using augmented tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    answer = derive_total_portfolio()

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
