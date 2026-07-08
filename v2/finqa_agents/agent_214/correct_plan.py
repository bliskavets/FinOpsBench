import argparse

from tools import fetch_variance_amount, round_to_nearest_five

"""correct_plan.py
---------------------------------
Derives the requested percentage using only the abstractions provided in
`tools.py`.

Computation steps
-----------------
1. Obtain the variance amounts recorded for the two retail-revenue line
   items (Base Revenue and Volume/Weather).
2. Compute the share of the overall retail-revenue change that is
   attributable to the Volume/Weather variance.
3. Round that raw percentage to the nearest multiple of 5 as is done in
   the analyst report.
4. Emit the result as a string with a trailing percent sign, e.g. "35%".
"""

def solve() -> str:
    # Step 1: pull the needed figures from the synthetic database via the tools
    base_revenue = fetch_variance_amount("Base Revenue")
    volume_weather = fetch_variance_amount("Volume/Weather")

    # Step 2: raw percentage (Volume/Weather ÷ total retail change)
    total_retail_change = base_revenue + volume_weather
    raw_pct = (volume_weather / total_retail_change) * 100

    # Step 3: round to nearest 5-percent increment
    pct_rounded = round_to_nearest_five(raw_pct)

    # Step 4: format as a percentage string
    return f"{pct_rounded}%"


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Compute the percentage of revenue change due to Volume/Weather."
    )
    parser.add_argument("--output", required=True, help="File to write the answer into")
    args = parser.parse_args()

    answer = solve()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
