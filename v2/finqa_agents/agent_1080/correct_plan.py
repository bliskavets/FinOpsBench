import argparse
from tools import list_individual_brands, get_impairment_charge_for_brand


def compute_total_impairment() -> float:
    """Aggregate impairment charges across all individual brands."""
    total = 0.0
    for brand in list_individual_brands():
        charge = get_impairment_charge_for_brand(brand)
        total += charge
    return total


def main(output_path: str):
    total_impairment = compute_total_impairment()
    # the question asks: "by how much is the net income reduced due to the impairment charges?"
    # This amount is exactly the sum of the individual impairment charges (in millions).
    answer = f"{total_impairment}"
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute net income reduction via impairment charges using provided tools.")
    parser.add_argument("--output", required=True, help="Path to file where the answer will be stored")
    args = parser.parse_args()
    main(args.output)
