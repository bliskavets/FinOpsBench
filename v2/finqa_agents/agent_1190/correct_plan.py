import argparse
from pathlib import Path

# Import the high-level tools exposed to the agent
from tools import (
    list_available_years,
    fetch_net_revenue_for_year,
    calculate_growth_rate,
)


def derive_growth_rate_2008() -> str:
    """Compute Entergy Mississippi Inc.'s 2008 net-revenue growth rate vs. 2007.

    The calculation is performed exclusively through the public tool layer so
    that it mirrors how an external agent would need to interact with the
    environment (multi-hop: discover the years ➜ retrieve the figures ➜ compute
    the growth).
    """
    # --- Hop 1: discover what fiscal years exist --------------------------------
    years_available = list_available_years()
    if 2007 not in years_available or 2008 not in years_available:
        raise RuntimeError(
            "Required years (2007 & 2008) are missing from the synthetic DB."
        )

    # --- Hop 2: fetch the two data points --------------------------------------
    rev_2007 = fetch_net_revenue_for_year(2007)
    rev_2008 = fetch_net_revenue_for_year(2008)

    # --- Hop 3: compute the growth rate ----------------------------------------
    growth_rate = calculate_growth_rate(rev_2007, rev_2008, rounding=1)
    return growth_rate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output",
        required=True,
        help="Path where the computed answer (string) will be written.",
    )
    args = parser.parse_args()

    answer = derive_growth_rate_2008()

    # Persist the answer so the evaluation harness can verify it
    output_path = Path(args.output)
    output_path.write_text(answer)


if __name__ == "__main__":
    main()
