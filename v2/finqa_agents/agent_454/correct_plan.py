import argparse
from tools import (
    get_weighted_average_global_berths,
    get_royal_caribbean_total_berths,
    compute_percentage,
)

def main(output_path: str, target_year: int = 2013):
    """Derive Royal Caribbean's share of global berths for *target_year*.

    Steps of the deterministic plan:
    1. Query the database – obtain the global weighted-average berths for the
       given year.
    2. Query the database – obtain Royal Caribbean Cruises Ltd.’s total berths
       for the same year.
    3. Compute the percentage share using the arithmetic tool.
    4. Format to two-decimal places followed by the percent sign and persist
       to *output_path* so the evaluation harness can read it.
    """

    global_berths = get_weighted_average_global_berths(target_year)
    rccl_berths = get_royal_caribbean_total_berths(target_year)

    percentage = compute_percentage(rccl_berths, global_berths)
    answer = f"{percentage:.2f}%"  # e.g. 22.86%

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute RCCL berth share for a specific year")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    main(args.output)
