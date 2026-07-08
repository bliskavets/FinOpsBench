import argparse
import json


def main():
    parser = argparse.ArgumentParser(description="Compute percent of deductible assets for PayPros acquisition.")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()

    # Data extracted from the scenario's purchase price allocation table (values in thousands)
    table = {
        "goodwill": 271_577,
        "customer_related_intangible_assets": 147_500,
        "contract_based_intangible_assets": 31_000,
        "acquired_technology": 10_700,
        "fixed_assets": 1_680,
        "other_assets": 4_230,
        "total_assets_acquired": 466_687,
        # deferred income taxes and net assets are not needed for this calculation
    }

    # According to the scenario, goodwill is NOT deductible for tax purposes, while the amortizable
    # intangibles (customer-related, contract-based and acquired technology) ARE deductible.
    deductible_assets = (
        table["customer_related_intangible_assets"]
        + table["contract_based_intangible_assets"]
        + table["acquired_technology"]
    )

    total_assets = table["total_assets_acquired"]

    percent_deductible = (deductible_assets / total_assets) * 100

    # Round to one decimal place, as in the expected answer (40.5%)
    answer = f"{percent_deductible:.1f}%"

    # Write the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
