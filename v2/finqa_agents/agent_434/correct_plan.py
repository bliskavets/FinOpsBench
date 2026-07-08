import argparse

from tools import get_tangible_asset_value, get_total_assets_value


ACQUISITION_NAME = "GPAP Philippines"  # The acquisition referenced in the scenario


def compute_tangible_percentage(acquisition_name: str) -> str:
    """Return the tangible-asset percentage as a string with a trailing % sign."""
    tangible_value = get_tangible_asset_value(acquisition_name)
    total_assets = get_total_assets_value(acquisition_name)

    if total_assets == 0:
        raise ZeroDivisionError("Total assets value is zero – cannot compute percentage.")

    percent = round((tangible_value / total_assets) * 100, 1)
    return f"{percent}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the percentage of tangible assets purchased in an acquisition."
    )
    parser.add_argument("--output", required=True, help="File path to write the answer")
    args = parser.parse_args()

    answer = compute_tangible_percentage(ACQUISITION_NAME)

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
