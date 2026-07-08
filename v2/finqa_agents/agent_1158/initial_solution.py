import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # The table embedded as a Python dictionary for further processing.
    # Keys reflect the description lines from the financial statement table.
    # Values are numeric – all dollar figures are given in millions in the
    # statement, so we keep the numbers in the same units.
    table = {
        "cash": 116,
        "accounts_receivable": 278,
        "inventory": 124,
        "other_current_assets": 41,
        "property_plant_and_equipment": 2549,
        "intangible_assets_subject_to_amortization": 166,
        "intangible_assets_indefinite_lived": 5,
        "regulatory_assets": 201,
        "other_noncurrent_assets": 58,
        "current_liabilities": -401,  # values in parentheses are negative
        "non_recourse_debt": -1255,
        "deferred_taxes": -558,
        "regulatory_liabilities": -117,
        "other_noncurrent_liabilities": -195,
        "redeemable_preferred_stock": -18,
        "net_identifiable_assets_acquired": 994,
        "goodwill": 2489,
        "net_assets_acquired": 3483,
    }

    goodwill = table["goodwill"]
    net_assets_acquired = table["net_assets_acquired"]

    # Calculate percentage of goodwill relative to net assets acquired.
    percentage_goodwill = (goodwill / net_assets_acquired) * 100

    # Round to nearest whole percentage as is common in financial reporting.
    percentage_goodwill_rounded = round(percentage_goodwill)

    answer = f"{percentage_goodwill_rounded}%"

    # Write answer to output file.
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
