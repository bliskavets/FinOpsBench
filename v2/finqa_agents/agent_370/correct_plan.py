import argparse
from tools import get_business_segment_earnings, add_numbers


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path where the answer will be written")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step-1  ░▒▓  Fetch the two primitive facts we need from the toolbox
    # ------------------------------------------------------------------
    earnings_2011 = get_business_segment_earnings("blackrock", 2011)
    earnings_2010 = get_business_segment_earnings("blackrock", 2010)

    # ------------------------------------------------------------------
    # Step-2  ░▒▓  Combine the figures through an explicit composition hop
    # ------------------------------------------------------------------
    total = add_numbers([earnings_2011, earnings_2010])

    # ------------------------------------------------------------------
    # Step-3  ░▒▓  Persist the final answer so the harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as fh:
        fh.write(str(total))


if __name__ == "__main__":
    main()