import argparse
import json


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write answer")
    args = parser.parse_args()

    # Hard–coded price series for Applied Materials taken from the scenario table
    # Keys are the report dates (year portion is enough for our calculation)
    price_series = {
        "2012-10-28": 100.00,
        "2013-10-27": 171.03,
        "2014-10-26": 207.01,
        "2015-10-25": 165.34,
        "2016-10-30": 293.64,
        "2017-10-29": 586.91,
    }

    # We need ROI when bought at 2012-10-28 and sold at 2015-10-25
    buy_date = "2012-10-28"
    sell_date = "2015-10-25"

    buy_price = price_series[buy_date]
    sell_price = price_series[sell_date]

    roi = (sell_price - buy_price) / buy_price * 100  # in percentage

    # Round to one decimal point as in the expected answer (65.3%)
    roi_rounded = round(roi, 1)
    answer = f"{roi_rounded}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()