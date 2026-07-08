import argparse
from tools import get_amount_for_commitment_and_year, get_total_commitment_amount


def compute_percentage(part: float, whole: float) -> str:
    """Return percentage string rounded to nearest whole number with % sign."""
    if whole == 0 or whole is None or part is None:
        raise ValueError("Invalid inputs for percentage computation.")
    pct = round((part / whole) * 100)  # nearest integer
    return f"{pct}%"


def main():
    # 1. Retrieve the amount of capital-lease commitments scheduled for fiscal 2016.
    amount_2016 = get_amount_for_commitment_and_year("capital leases", 2016)

    # 2. Retrieve the total amount of capital-lease commitments across all years.
    total_capital_leases = get_total_commitment_amount("capital leases")

    # 3. Compute what percentage 2016 represents of the total.
    answer = compute_percentage(amount_2016, total_capital_leases)
    return answer


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute answer for: What percentage of capital leases are due in 2016?")
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    result = main()
    with open(args.output, "w") as f:
        f.write(result)
