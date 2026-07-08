import argparse

from tools_augmented import (
    get_company_id_by_name,
    get_component_amount,
    calculate_difference,
)

def main():
    parser = argparse.ArgumentParser(
        description="Compute the net change in Skyworks' gross unrecognised tax benefits from 2011 to 2012 (in millions) using the augmented tool-set."
    )
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # 1️⃣  Resolve the internal identifier for the target company.
    company_name = "Skyworks Solutions, Inc."
    company_id = get_company_id_by_name(company_name)

    # 2️⃣  Fetch the year-end balances (component type 'balance_end') for FY2011 and FY2012.
    balance_2011 = get_component_amount(company_id, 2011, "balance_end")
    balance_2012 = get_component_amount(company_id, 2012, "balance_end")

    # 3️⃣  Compute the net change (rounded to one decimal place as per helper).
    net_change = calculate_difference(balance_2012, balance_2011)

    # 4️⃣  Persist the answer so that the evaluation harness can read it.
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
