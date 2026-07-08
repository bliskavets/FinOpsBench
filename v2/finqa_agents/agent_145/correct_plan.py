import argparse

from tools import percentage_of_asset_in_long_term

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # According to the question we need the share of fixed income within total long-term AUS for 2016
    answer = percentage_of_asset_in_long_term("fixed income", 2016)

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
