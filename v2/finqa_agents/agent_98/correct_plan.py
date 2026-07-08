import argparse

# Import the abstractions (tools) that operate over the synthetic database
from tools import (
    get_obligation_amount,
    get_total_contractual_obligations,
)

def calculate_operating_leases_percentage() -> str:
    """Compute operating-lease obligations as a percentage of total contractual obligations.

    Returns
    -------
    str
        The percentage expressed with one decimal place followed by a percent sign,
        e.g. "3.3%".
    """

    # 1️⃣ Retrieve the operating-lease amount (in millions)
    operating_leases_amount = get_obligation_amount("operating leases")

    # 2️⃣ Retrieve the total contractual obligations (in millions)
    total_obligations_amount = get_total_contractual_obligations()

    # 3️⃣ Compute the percentage
    percent_value = (operating_leases_amount / total_obligations_amount) * 100

    # 4️⃣ Format to one decimal place as done in the disclosure
    return f"{percent_value:.1f}%"


def main():
    parser = argparse.ArgumentParser(description="Correct plan that derives the answer using the provided tools.")
    parser.add_argument("--output", required=True, help="Path to the file where the answer will be written.")
    args = parser.parse_args()

    answer = calculate_operating_leases_percentage()

    # Persist the answer so that the test harness can compare it with the agent output
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()