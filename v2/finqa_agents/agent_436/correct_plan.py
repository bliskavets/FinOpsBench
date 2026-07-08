import argparse
from tools import (
    fetch_shares_outstanding,
    fetch_weighted_avg_exercise_price,
    compute_plan_dollar_value,
    convert_to_millions,
)


PLAN_CATEGORY = "equity compensation plans approved by security holders"


def main(output_path: str):
    """Derive the required answer using the public tools interface and save it."""

    # 1. Pull the raw disclosures we need ---------------------------------
    shares = fetch_shares_outstanding(PLAN_CATEGORY)
    if shares is None:
        raise RuntimeError(f"Could not locate shares information for '{PLAN_CATEGORY}'.")

    exercise_price = fetch_weighted_avg_exercise_price(PLAN_CATEGORY)
    if exercise_price is None:
        raise RuntimeError(f"Could not locate exercise price for '{PLAN_CATEGORY}'.")

    # 2. Perform the intermediate computation -----------------------------
    dollar_value = compute_plan_dollar_value(shares, exercise_price)

    # 3. Translate to millions and round appropriately ---------------------
    value_in_millions = convert_to_millions(dollar_value, round_to=1)

    # 4. Persist the final answer -----------------------------------------
    with open(output_path, "w") as f:
        f.write(f"{value_in_millions}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to store the computed answer")
    args = parser.parse_args()
    main(args.output)
