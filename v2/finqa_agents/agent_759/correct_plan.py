import argparse
from tools import (
    get_swap_ids_by_interest_rate,
    get_notional_by_swap_id,
    get_total_notional,
)

def compute_percentage(target_interest_rate: str = "3.95%") -> str:
    """Compute what percentage of total notional the swaps with the given
    interest rate represent.  The answer is returned as a percentage string
    without decimals if it is an integer value, otherwise with two decimals.
    """
    # Step 1: locate swap ids that match the required rate
    swap_ids = get_swap_ids_by_interest_rate(target_interest_rate)

    if not swap_ids:
        raise ValueError(f"No swaps found with interest rate {target_interest_rate}")

    # Step 2: sum their notional amounts
    target_notional = 0
    for sid in swap_ids:
        n = get_notional_by_swap_id(sid)
        if n is None:
            raise ValueError(f"Swap id {sid} disappeared while retrieving notional")
        target_notional += n

    # Step 3: fetch total notional of all swaps
    total_notional = get_total_notional()
    if total_notional == 0:
        raise ValueError("Total notional in database is zero – cannot compute percentage")

    # Step 4: compute percentage
    percentage = (target_notional / total_notional) * 100

    # Step 5: format answer – omit decimals if .0
    if percentage.is_integer():
        return f"{int(percentage)}%"
    else:
        return f"{percentage:.2f}%"


def main():
    parser = argparse.ArgumentParser(description="Compute answer for swap percentage question using provided tools")
    parser.add_argument("--output", required=True, help="File path where the answer string will be written")
    args = parser.parse_args()

    answer = compute_percentage("3.95%")

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
