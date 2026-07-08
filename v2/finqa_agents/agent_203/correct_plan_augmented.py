import argparse

from tools_augmented import (
    get_period_id,
    get_lease_commitment,
)


def compute_percentage_for_2021() -> str:
    """Return the desired percentage as a formatted string (e.g. "21.1%")."""
    # ------------------------------------------------------------------
    # 1) Locate the internal IDs for the required fiscal periods.
    # ------------------------------------------------------------------
    period_2021_id = get_period_id("fiscal 2021")
    total_future_id = get_period_id("total noncancelable future lease commitments")

    # ------------------------------------------------------------------
    # 2) Retrieve the relevant operating *and* capital lease figures.
    #    Two tool calls per period → forces the agent (or here: this script)
    #    to perform multiple hops.
    # ------------------------------------------------------------------
    oper_2021 = get_lease_commitment(period_2021_id, "operating")
    cap_2021 = get_lease_commitment(period_2021_id, "capital")
    amount_2021 = oper_2021 + cap_2021

    total_oper = get_lease_commitment(total_future_id, "operating")
    total_cap = get_lease_commitment(total_future_id, "capital")
    total_amount = total_oper + total_cap

    # ------------------------------------------------------------------
    # 3) Calculate percentage and format.
    # ------------------------------------------------------------------
    percent = 0.0 if total_amount == 0 else (amount_2021 / total_amount) * 100.0
    return f"{percent:.1f}%"


def main():
    parser = argparse.ArgumentParser(
        description="Compute the target percentage using the augmented tool set."
    )
    parser.add_argument("--output", required=True, help="File where the answer will be written")
    args = parser.parse_args()

    answer = compute_percentage_for_2021()

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
