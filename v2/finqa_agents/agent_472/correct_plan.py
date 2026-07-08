import argparse

from tools import (
    get_total_owned_facilities_count,
    get_total_facilities_count,
)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File where the answer should be stored")
    args = parser.parse_args()

    # Step 1: Retrieve aggregated figures using the provided tools
    owned_count = get_total_owned_facilities_count()
    total_count = get_total_facilities_count()

    # Basic safety-check
    if total_count == 0:
        raise ValueError("Total facilities count returned 0 – cannot compute percentage.")

    # Step 2: Compute the percentage of facilities that are owned
    percent_owned = owned_count / total_count * 100

    # Step 3: Format the final answer
    answer = f"{percent_owned:.2f}%"

    # Step 4: Persist the answer
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
