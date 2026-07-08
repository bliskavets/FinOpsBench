import argparse

from tools import get_cumulative_return, calculate_difference


def main(output_path: str):
    """Compute the required five-year cumulative return difference and save it.

    The task:  difference between NetApp Inc. and the S&P 500 Information
    Technology Index for the 5-year period ending 4/14.
    """
    target_date = "4/14"

    # Step 1 – fetch the individual cumulative return values via tools
    netapp_return = get_cumulative_return("netapp inc .", target_date)
    it_index_return = get_cumulative_return("s&p 500 information technology", target_date)

    # Step 2 – compute the difference (NetApp − IT index) using the helper tool
    diff_value = calculate_difference(netapp_return, it_index_return)

    # Step 3 – format as percentage string (two decimals)
    answer = f"{diff_value:.2f}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the answer")
    args = parser.parse_args()
    main(args.output)
