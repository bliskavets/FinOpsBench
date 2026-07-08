import argparse
import math
from tools import (
    get_free_cash_flow_millions,
    get_planned_capital_investment_billions,
    convert_millions_to_billions,
    calculate_percentage,
)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Step 1 – gather the raw numbers via tools.
    fcf_2012_mil = get_free_cash_flow_millions(2012)  # e.g. 1382.0 (USD millions)
    capex_2013_bil = get_planned_capital_investment_billions(2013)  # e.g. 3.6 (USD billions)

    # Defensive checks to ensure the tools returned data.
    if fcf_2012_mil is None:
        raise ValueError("Free cash flow for 2012 not found in DB")
    if capex_2013_bil is None:
        raise ValueError("Planned capital investment for 2013 not found in DB")

    # Step 2 – convert free-cash-flow figure to billions so that the units match.
    fcf_2012_bil = convert_millions_to_billions(fcf_2012_mil)

    # Step 3 – compute the percentage (CAPEX / FCF).
    percentage_float = calculate_percentage(capex_2013_bil, fcf_2012_bil)

    # Round to the nearest whole percent, as the expected answer is an integer percentage.
    percentage_int = int(round(percentage_float))

    answer = f"{percentage_int}%"  # e.g. "260%"

    # Persist the answer.
    with open(args.output, "w") as fout:
        fout.write(answer)


if __name__ == "__main__":
    main()