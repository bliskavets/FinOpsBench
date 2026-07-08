import argparse
from tools import get_total_amortization, get_component_amortization


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step-1: fetch the figures we need via the public tools
    year = 2013
    total_amort = get_total_amortization(year)                 # e.g. 5.0 (millions)
    c2_amount = get_component_amortization(year, "term c-2")  # e.g. 1.0 (millions)

    # Step-2: compute the share attributable to the term c-2 conversion
    if total_amort == 0:
        raise ValueError("Total amortisation for the year is zero – cannot compute percentage.")

    pct = round((c2_amount / total_amort) * 100)  # yields 20
    answer = f"{pct}%"                             # "20%"

    # Step-3: persist the result so the evaluation harness can read it
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()