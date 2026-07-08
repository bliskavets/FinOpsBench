import argparse
from tools import get_net_income_change, list_available_year_pairs


def identify_required_pairs():
    """Use discovery via `list_available_year_pairs` to locate the two specific
    year-pairs needed for the calculation. We purposefully do not hard-code the
    order of the returned list so that the logic demonstrates a multi-hop
    retrieval: first discover the available pairs, then retrieve individual
    numbers for the relevant pairs.
    """
    pairs = list_available_year_pairs()
    # We are interested in 2014→2015 and 2015→2016
    inc_2015_vs_2014 = None  # change from 2014 to 2015
    inc_2016_vs_2015 = None  # change from 2015 to 2016

    for y0, y1 in pairs:
        if y0 == 2014 and y1 == 2015:
            inc_2015_vs_2014 = get_net_income_change(y0, y1)
        elif y0 == 2015 and y1 == 2016:
            inc_2016_vs_2015 = get_net_income_change(y0, y1)

    if inc_2015_vs_2014 is None or inc_2016_vs_2015 is None:
        raise ValueError("Required year-over-year pairs not present in the database.")

    return inc_2015_vs_2014, inc_2016_vs_2015


def compute_percentage(change_14_15: float, change_15_16: float) -> str:
    """Return the percentage string rounded to the nearest integer with a % sign."""
    percent_value = round((change_14_15 / change_15_16) * 100)
    return f"{percent_value}%"


def main(output_path: str):
    inc_2015_vs_2014, inc_2016_vs_2015 = identify_required_pairs()
    answer = compute_percentage(inc_2015_vs_2014, inc_2016_vs_2015)

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file to write the answer.")
    args = parser.parse_args()
    main(args.output)
