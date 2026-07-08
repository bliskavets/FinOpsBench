import argparse

from tools import get_operating_revenue, calculate_percentage


def main(output_path: str):
    """Compute the percentage contribution of Treasury Services to total TSS revenue in 2003."""
    # Step 1: retrieve the 2003 operating revenue for Treasury Services
    treasury_services_2003 = get_operating_revenue("treasury services", 2003)

    # Step 2: retrieve the 2003 total operating revenue for Treasury & Securities Services
    total_tss_2003 = get_operating_revenue("total treasury & securities services", 2003)

    # Step 3: calculate what percentage the first value is of the second
    answer = calculate_percentage(treasury_services_2003, total_tss_2003, decimals=1)

    # Step 4: write the answer to the required output file
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer for JPMorgan Chase TSS percentage question.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be stored.")
    args = parser.parse_args()

    main(args.output)
