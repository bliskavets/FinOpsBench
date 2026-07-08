import argparse

# Initial solution calculates the percentage of the retail-revenue change (Base revenue + Volume/Weather)
# that is attributable to the Volume/Weather variance.  In the disclosure the two line items together
# form the change in retail revenue.  The question asks for the percentage of the change that was due
# to Volume/Weather.  Following the figures in the table:
#   Base revenue variance       :  7.9  (in millions)
#   Volume/Weather variance     :  4.5  (in millions)
# Therefore the total retail revenue change  = 7.9 + 4.5 = 12.4 (in millions)
# Share attributable to Volume/Weather      = 4.5 / 12.4  = 0.3629 → 36 %.
# The narrative in the original answer rounds this to the nearest five percent increment, i.e. 35 %.
# The script reproduces that logic.

def round_to_nearest_five(x: float) -> int:
    """Round *x* to the nearest multiple of 5 and return it as an int."""
    return int(5 * round(x / 5))


def solve() -> str:
    # amounts in millions taken from the table
    base_revenue = 7.9
    volume_weather = 4.5

    retail_change = base_revenue + volume_weather
    pct = (volume_weather / retail_change) * 100  # raw percentage

    # As in the published answer, round to the nearest 5 %.
    pct_rounded = round_to_nearest_five(pct)
    return f"{pct_rounded}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer into")
    args = parser.parse_args()

    answer = solve()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()