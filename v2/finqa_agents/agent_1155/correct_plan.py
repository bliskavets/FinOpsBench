import argparse
from tools import (
    get_asset_retirement_obligation_as_of_jan1,
    calculate_average_two_values,
)


def _format_answer(value: float) -> str:
    """Return a minimal string representation of *value*.
    If the number is an integer it is rendered without a decimal part,
    otherwise default float-to-str conversion is used (which is fine for
    our single-precision needs).
    """
    # Keep at most one trailing .0 if necessary; strip when not needed.
    if value == int(value):
        return str(int(value))
    return str(value)


def main():
    parser = argparse.ArgumentParser(
        description="Compute average asset retirement obligations as of Jan 1 2002 & 2003 using pre-defined tools."
    )
    parser.add_argument("--output", required=True, help="Path where the final answer will be written.")
    args = parser.parse_args()

    # 1. Fetch the January-1 obligations for 2003 and 2002 via the tool API.
    obligation_2003 = get_asset_retirement_obligation_as_of_jan1(2003)
    obligation_2002 = get_asset_retirement_obligation_as_of_jan1(2002)

    # 2. Calculate their arithmetic mean.
    average_obligation = calculate_average_two_values(obligation_2003, obligation_2002)

    # 3. Persist the answer in the requested output file.
    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(_format_answer(average_obligation))


if __name__ == "__main__":
    main()
