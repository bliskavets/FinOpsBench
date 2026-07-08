import argparse

from tools import get_beginning_balance_2007, get_ending_balance_2007

def compute_actual_change() -> float:
    """Compute the actual net change in unrecognized tax benefits during 2007.

    According to the reconciliation schedule, the actual change is simply the
    ending balance minus the beginning balance for the year.
    """
    beginning = get_beginning_balance_2007()
    ending = get_ending_balance_2007()
    return ending - beginning


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    change = compute_actual_change()  # in millions

    # Output should be an integer if the value is whole, otherwise float
    answer_str = str(int(change)) if change.is_integer() else str(change)

    with open(args.output, "w") as f:
        f.write(answer_str)


if __name__ == "__main__":
    main()
