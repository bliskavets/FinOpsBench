import argparse
from tools import (
    list_available_segments,
    get_segment_net_sales,
    get_sales_share_top_customers,
)


def compute_sales_to_top_customers(segment_id: str, year: int, top_n: int = 5) -> int:
    """Helper that fetches net sales and the share attributable to the
    top-N customers, then returns the dollar amount (rounded to the nearest
    million)."""
    net_sales = get_segment_net_sales(segment_id, year)  # in millions
    share_pct = get_sales_share_top_customers(segment_id, year, top_n)  # 0-100
    return round(net_sales * share_pct / 100.0)


def main(output_path: str):
    # Determine which segment to use.  If the canonical
    # "home_and_networks_mobility" segment exists we pick it, otherwise fall back
    # to the first available segment (keeps code robust if DB changed).
    segments = list_available_segments()
    if not segments:
        raise RuntimeError("No segments found in the database.")

    segment_id = (
        "home_and_networks_mobility" if "home_and_networks_mobility" in segments else segments[0]
    )

    amount_millions = compute_sales_to_top_customers(segment_id, year=2008, top_n=5)

    answer = f"$ {amount_millions} million"

    # Write the answer to the requested output file
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute the required financial figure using high-level tools.")
    parser.add_argument("--output", required=True, help="Path to the output file.")
    args = parser.parse_args()
    main(args.output)
