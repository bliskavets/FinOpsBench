import argparse

# Import the high-level tools that the agent will later rely on
from tools import (
    list_available_fiscal_years,
    get_unrecognized_tax_benefit,
    calculate_difference,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute the net change in Skyworks' gross unrecognised tax benefits from 2011 to 2012 (in millions)."
    )
    parser.add_argument("--output", required=True, help="File where the answer should be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1️⃣  Determine which fiscal years are available in the dataset.
    #     We expect the list to contain 2011 and 2012 amongst possibly
    #     other years.  Extract the two years we care about explicitly so
    #     the logic remains robust if more data is added later.
    # ------------------------------------------------------------------
    years = list_available_fiscal_years()
    if 2012 not in years or 2011 not in years:
        raise RuntimeError("Required fiscal years 2011 and 2012 are missing from the database.")

    # ------------------------------------------------------------------
    # 2️⃣  Fetch the gross unrecognized tax-benefit amounts (in millions).
    # ------------------------------------------------------------------
    value_2012 = get_unrecognized_tax_benefit(2012)
    value_2011 = get_unrecognized_tax_benefit(2011)

    # ------------------------------------------------------------------
    # 3️⃣  Calculate the net change (increase or decrease).
    # ------------------------------------------------------------------
    net_change = calculate_difference(value_2012, value_2011)

    # ------------------------------------------------------------------
    # 4️⃣  Persist the answer for the evaluation harness.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(net_change))


if __name__ == "__main__":
    main()
