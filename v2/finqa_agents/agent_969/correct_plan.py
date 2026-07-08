import argparse

from tools import (
    get_proved_undeveloped_reserves,
    calculate_percentage,
)


def main():
    """Compute the requested percentage using the public tools and write it.

    Steps (mirrors the reasoning an agent should follow):
        1. Retrieve U.S. Onshore proved-undeveloped reserves for 2010.
        2. Retrieve North America proved-undeveloped reserves for 2010.
        3. Calculate the share of the former in the latter as a percentage.
        4. Persist the formatted result to the path given via --output.
    """
    parser = argparse.ArgumentParser(
        description="Correct plan: percentage of PUD reserves (US Onshore vs North America, 2010)"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # 1 & 2. Data retrieval via tools (abstract away the DB).
    us_onshore_2010 = get_proved_undeveloped_reserves("US Onshore", 2010)
    north_america_2010 = get_proved_undeveloped_reserves("North America", 2010)

    # 3. Compute percentage (kept at one-decimal precision to match expected answer).
    answer = calculate_percentage(us_onshore_2010, north_america_2010, decimals=1)

    # 4. Persist.
    with open(args.output, "w") as f_out:
        f_out.write(answer)


if __name__ == "__main__":
    main()
