import argparse
from pathlib import Path
from tools import (
    get_financing_obligation_components,
    calculate_total_from_components,
)


def infer_correct_year() -> int:
    """The question cites **2107** which is clearly a typographical error.
    In the provided scenario text and table every disclosure is for the
    calendar year 2017.  The database also contains data for 2017 but not
    for 2107.  Therefore we transparently map the asked-about year to 2017.
    """
    return 2017


def main():
    parser = argparse.ArgumentParser(
        description="Derive total financing obligation as of Dec 31, 2017 using the predefined tools.")
    parser.add_argument("--output", required=True, help="File path where the answer will be written.")
    args = parser.parse_args()

    # 1. Determine the year we actually need to query in the DB.
    year = infer_correct_year()

    # 2. Retrieve the short-term and long-term obligation components.
    components = get_financing_obligation_components(year)
    short_term = components["short_term_million"]
    long_term = components["long_term_million"]

    # 3. Calculate the total obligation (in millions of USD).
    total_obligation = calculate_total_from_components(short_term, long_term)

    # 4. Persist the answer exactly as a string (e.g., "39.6").
    with Path(args.output).open("w") as f_out:
        f_out.write(str(total_obligation))


if __name__ == "__main__":
    main()
