import argparse
from tools_augmented import (
    get_company_id,
    get_company_berths,
    get_total_global_berths,
    compute_percentage,
)

def main(output_path: str, target_year: int = 2013):
    """Compute Royal Caribbean's share of the global berth capacity for *target_year*.

    The deterministic chain of thought is as follows:
    1. Resolve the internal company identifier for "Royal Caribbean Cruises Ltd.".
    2. Fetch that company’s berth capacity for the requested year.
    3. Obtain the global berth capacity for the same year (aggregated across regions).
    4. Use the arithmetic helper to convert the numbers into a percentage.
    5. Persist the formatted answer so the evaluation harness can verify it.
    """

    company_name = "Royal Caribbean Cruises Ltd."
    company_id = get_company_id(company_name)
    if company_id is None:
        raise ValueError(f"Company '{company_name}' not found in database")

    rccl_berths = get_company_berths(company_id, target_year)
    global_berths = get_total_global_berths(target_year)

    pct = compute_percentage(rccl_berths, global_berths)
    answer = f"{pct:.2f}%"  # e.g., 22.86%

    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute RCCL berth share using augmented tools")
    parser.add_argument("--output", required=True, help="Path to output file")
    args = parser.parse_args()
    main(args.output)
