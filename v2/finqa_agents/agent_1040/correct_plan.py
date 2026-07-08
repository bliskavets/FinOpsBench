import argparse
from tools import get_fair_value_for_year, compute_absolute_difference


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to save the final answer")
    args = parser.parse_args()

    # Step-1: gather needed data through the designated tools -----------------
    fair_value_2012 = get_fair_value_for_year("private_equity", 2012)
    fair_value_2011 = get_fair_value_for_year("private_equity", 2011)

    # Step-2: derive the requested figure ------------------------------------
    change_mn = compute_absolute_difference(fair_value_2012, fair_value_2011)

    answer = str(int(change_mn))  # question expects an integer in millions

    # Step-3: persist the answer ---------------------------------------------
    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()