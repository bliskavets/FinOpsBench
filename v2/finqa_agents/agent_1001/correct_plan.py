import argparse

from tools import get_outstanding_options, percentage_change


def main():
    parser = argparse.ArgumentParser(
        description="Derive the percentage change in outstanding stock options between 2005 and 2008 using the available tools."  # noqa: E501
    )
    parser.add_argument("--output", required=True, help="File where the computed answer should be stored.")
    args = parser.parse_args()

    # Step 1 – retrieve outstanding balances for the two relevant fiscal year-ends
    options_2005 = get_outstanding_options(2005)
    options_2008 = get_outstanding_options(2008)

    # Step 2 – compute the percentage change using the helper provided in the toolset
    answer = percentage_change(options_2005, options_2008, precision=1)

    # Step 3 – persist the answer
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()