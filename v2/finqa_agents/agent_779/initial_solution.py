import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer will be written")
    args = parser.parse_args()

    # Data reproduced from the scenario's performance table
    # Format: {entity: [values for 3/31/2006, 2007, 2008, 2009, 2010, 2011]}
    performance_table = {
        "abiomed inc": [100, 105.89, 101.86, 37.98, 80.00, 112.64],
        "nasdaq composite index": [100, 103.50, 97.41, 65.33, 102.49, 118.86],
        "nasdaq medical equipment sic code 3840-3849": [100, 88.78, 84.26, 46.12, 83.47, 91.35],
    }

    # We interpret "outperform" as having a higher cumulative total return at the last reported date (3/31/2011).
    abiomed_last = performance_table["abiomed inc"][-1]
    nasdaq_last = performance_table["nasdaq composite index"][-1]

    answer = "yes" if abiomed_last > nasdaq_last else "no"

    # Write the result
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
