import argparse
import json

SCENARIO_TEXT = """
the hartford financial services group , inc .
notes to consolidated financial statements ( continued ) 10 .
sales inducements accounting policy the company currently offers enhanced crediting rates or bonus payments to contract holders on certain of its individual and group annuity products .
... (truncated – full scenario text is not needed by the calculation in this script) ...
"""

# We reproduce the numeric portion of the disclosed table so the script can reason over it programmatically.
# The structure is: { row_label : { year : value } }
TABLE_DATA = {
    "balance beginning of year": {2011: 459, 2010: 438, 2009: 553},
    "sales inducements deferred": {2011: 20, 2010: 31, 2009: 59},
    "amortization charged to income": {2011: -17, 2010: -8, 2009: -105},
    "amortization 2014 unlock": {2011: -28, 2010: -2, 2009: -69},
    "balance end of year": {2011: 434, 2010: 459, 2009: 438}
}


def compute_net_change(year: int) -> int:
    """Compute the net change in the balance of deferred sales inducements for the specified year.

    The net change is defined as: balance_end_of_year - balance_beginning_of_year.
    """
    try:
        begin = TABLE_DATA["balance beginning of year"][year]
        end = TABLE_DATA["balance end of year"][year]
    except KeyError:
        raise ValueError(f"Data for year {year} is missing in the table.")
    return end - begin


def main():
    parser = argparse.ArgumentParser(description="Initial solution to compute the answer.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # The question specifically asks: "what is the net change in the balance of deferred sales in 2010?"
    answer_value = compute_net_change(2010)

    # We write the answer as a plain string so that evaluation scripts can easily read it.
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_value))


if __name__ == "__main__":
    main()