import argparse
import json

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data extracted from the provided table in the scenario description
    data = {
        "discb": {
            "2013-12-31": 100.00,
            "2014-12-31": 80.56,
            "2015-12-31": 58.82,
            "2016-12-31": 63.44,
            "2017-12-31": 53.97,
            "2018-12-31": 72.90,
        },
        "s&p 500": {
            "2013-12-31": 100.00,
            "2014-12-31": 111.39,
            "2015-12-31": 110.58,
            "2016-12-31": 121.13,
            "2017-12-31": 144.65,
            "2018-12-31": 135.63,
        },
    }

    # The question is whether the cumulative total return on the B series
    # (Discovery Communications Series B, ticker symbol in the table: "discb")
    # beat (i.e., was greater than) the S&P 500 over the 5-year horizon that
    # starts on 2013-12-31 and ends on 2018-12-31.
    last_date = "2018-12-31"
    discb_final = data["discb"][last_date]
    sp500_final = data["s&p 500"][last_date]

    beat = discb_final > sp500_final
    answer = "yes" if beat else "no"

    # write the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
