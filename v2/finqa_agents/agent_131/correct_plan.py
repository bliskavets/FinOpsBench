import argparse

from tools import (
    get_net_cash_used_in_financing_activities,
    calculate_percentage_change,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1) Obtain the two yearly figures we need via the provided tool
    # ------------------------------------------------------------------
    value_2006 = get_net_cash_used_in_financing_activities(2006)
    value_2007 = get_net_cash_used_in_financing_activities(2007)

    # ------------------------------------------------------------------
    # 2) Compute the percentage change using the helper tool
    # ------------------------------------------------------------------
    pct_change = calculate_percentage_change(value_2006, value_2007)

    # ------------------------------------------------------------------
    # 3) Format the answer exactly as expected (one decimal place + "%")
    # ------------------------------------------------------------------
    answer = f"{pct_change:.1f}%"

    # ------------------------------------------------------------------
    # 4) Persist the result to the file requested by the runner
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
