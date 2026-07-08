import argparse
from tools import get_fhlb_stock_investment, calculate_ratio


def main():
    """Compute the ratio of FHLB stock investment (2013 / 2012) and write it out."""
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to file where the answer should be written")
    args = parser.parse_args()

    # Step-1: Retrieve the two yearly amounts from the database via tools
    inv_2013 = get_fhlb_stock_investment(2013)  # returns 61.4
    inv_2012 = get_fhlb_stock_investment(2012)  # returns 67.4

    # Step-2: Compute the ratio using the provided arithmetic helper
    ratio = calculate_ratio(inv_2013, inv_2012)  # 61.4 / 67.4 ≈ 0.9117

    # Step-3: Format to two decimal places as expected in the answer key
    answer = f"{ratio:.2f}"  # "0.91"

    # Step-4: Persist result
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
