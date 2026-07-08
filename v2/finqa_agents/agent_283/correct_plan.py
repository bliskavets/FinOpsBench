import argparse
from tools import (
    list_acquisitions_by_acquirer,
    get_acquisition_consideration,
    calculate_price_per_share,
)


ACQUIRER_NAME = "Hologic, Inc."
TARGET_NAME = "Biolucent, Inc."


def resolve_biolucent_acquisition_id():
    """Locate the acquisition id for the Biolucent deal."""
    deals = list_acquisitions_by_acquirer(ACQUIRER_NAME)
    for deal in deals:
        if deal["target"].lower() == TARGET_NAME.lower():
            return deal["id"]
    raise ValueError("Biolucent acquisition not found for given acquirer.")


def main(output_path: str):
    # 1. Identify the proper acquisition row
    acquisition_id = resolve_biolucent_acquisition_id()

    # 2. Retrieve the equity consideration details
    consideration = get_acquisition_consideration(acquisition_id)
    shares = consideration["shares_issued"]
    total_value = consideration["share_value_total"]

    # 3. Compute price per share (rounded to 1 decimal place)
    price_per_share = calculate_price_per_share(total_value, shares, precision=1)

    # 4. Persist the answer as a string
    with open(output_path, "w") as f:
        f.write(str(price_per_share))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="Compute the estimated price of Hologic common stock used in the Biolucent acquisition."
    )
    parser.add_argument("--output", required=True, help="File to write the answer to.")
    args = parser.parse_args()

    main(args.output)