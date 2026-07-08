import argparse
from tools import (
    list_all_acquisitions,
    get_amount_for_category,
    calculate_percentage,
)


TARGET_NUMERATOR_CATEGORY = "goodwill"
TARGET_DENOMINATOR_CATEGORY = "total assets acquired"


def find_acquisition_with_required_data():
    """Return the name of the first acquisition that contains both the
    numerator and denominator categories we are interested in.  If none is
    found, raise an error.
    """
    for acquisition in list_all_acquisitions():
        try:
            # Will raise if the category is missing
            _ = get_amount_for_category(acquisition, TARGET_NUMERATOR_CATEGORY)
            _ = get_amount_for_category(acquisition, TARGET_DENOMINATOR_CATEGORY)
            return acquisition
        except ValueError:
            continue
    raise RuntimeError(
        "No acquisition found that contains both the required categories: "
        f"{TARGET_NUMERATOR_CATEGORY!r} and {TARGET_DENOMINATOR_CATEGORY!r}"
    )


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    acquisition_name = find_acquisition_with_required_data()

    goodwill_amount = get_amount_for_category(acquisition_name, TARGET_NUMERATOR_CATEGORY)
    total_assets_amount = get_amount_for_category(acquisition_name, TARGET_DENOMINATOR_CATEGORY)

    answer = calculate_percentage(goodwill_amount, total_assets_amount)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()