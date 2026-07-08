import argparse

from tools import get_average_total_advances, compute_percentage_change


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to store the final answer")
    args = parser.parse_args()

    # --- Step 1: retrieve the numeric inputs through the dedicated DB-access tool ---
    avg_2014 = get_average_total_advances(2014)
    avg_2013 = get_average_total_advances(2013)

    # --- Step 2: use the arithmetic helper tool to obtain the required metric ---
    answer = compute_percentage_change(avg_2014, avg_2013)

    # --- Step 3: persist the result so the grader can read it ---
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()