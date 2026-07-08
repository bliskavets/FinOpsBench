import argparse

from tools import get_metric_value, compute_percentage_change


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage change in segment income between fiscal 2018 and 2019 using the provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # Step 1: obtain the raw values (in millions) for each fiscal year
    # ------------------------------------------------------------------
    seg_2019 = get_metric_value("segment income", 2019)
    seg_2018 = get_metric_value("segment income", 2018)

    # ------------------------------------------------------------------
    # Step 2: compute the formatted percentage change string
    # ------------------------------------------------------------------
    answer = compute_percentage_change(seg_2019, seg_2018, precision=2)

    # ------------------------------------------------------------------
    # Step 3: persist the answer so the evaluation harness can read it
    # ------------------------------------------------------------------
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()