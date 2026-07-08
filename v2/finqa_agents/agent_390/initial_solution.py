import argparse

def compute_cancelled_percentage(balance_begin: int, cancelled: int) -> str:
    """Compute percentage of cancelled restricted stock given beginning balance.
    Returns percentage formatted with two decimal places followed by '%'.
    """
    percentage = (cancelled / balance_begin) * 100
    return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored")
    args = parser.parse_args()

    # Values for year 2013 extracted from the provided table in the scenario description
    balance_begin_2013 = 2_804_901  # balance at beginning of year 2013
    cancelled_2013 = 3_267          # number of restricted stock units cancelled in 2013

    answer = compute_cancelled_percentage(balance_begin_2013, cancelled_2013)

    # write the answer to the specified output file
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
