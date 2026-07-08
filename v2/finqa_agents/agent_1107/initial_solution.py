import argparse


def main():
    parser = argparse.ArgumentParser(description="Compute difference between Cadence Design Systems and S&P 500 cumulative 5-year TSR for 12/29/07.")
    parser.add_argument("--output", required=True, help="Output file path to write the answer")
    args = parser.parse_args()

    # Hard-coded table from the scenario (values already given as cumulative return indexes)
    # Structure: {entity: {date: value}}
    table = {
        "cadence design systems inc.": {
            "12/28/02": 100.00,
            "1/3/04": 149.92,
            "1/1/05": 113.38,
            "12/31/05": 138.92,
            "12/30/06": 147.04,
            "12/29/07": 139.82,
        },
        "s & p 500": {
            "12/28/02": 100.00,
            "1/3/04": 128.68,
            "1/1/05": 142.69,
            "12/31/05": 149.70,
            "12/30/06": 173.34,
            "12/29/07": 182.87,
        },
        "nasdaq composite": {
            "12/28/02": 100.00,
            "1/3/04": 149.75,
            "1/1/05": 164.64,
            "12/31/05": 168.60,
            "12/30/06": 187.83,
            "12/29/07": 205.22,
        },
        "s & p information technology": {
            "12/28/02": 100.00,
            "1/3/04": 147.23,
            "1/1/05": 150.99,
            "12/31/05": 152.49,
            "12/30/06": 165.32,
            "12/29/07": 192.28,
        },
    }

    # Extract the 12/29/07 values for Cadence and S&P 500
    cadence_value = table["cadence design systems inc."]["12/29/07"]
    sp500_value = table["s & p 500"]["12/29/07"]

    # The task: difference in percentage Cadence TSR versus S&P 500
    # According to wording, "difference" = Cadence - S&P 500, then expressed with percentage sign.
    difference = cadence_value - sp500_value  # already in percentage index points

    # Format to two decimal places followed by % sign
    answer = f"{difference:.2f}%"

    with open(args.output, "w", encoding="utf-8") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
