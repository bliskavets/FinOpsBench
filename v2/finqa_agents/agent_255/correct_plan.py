import argparse
from tools import get_segment_revenue, get_total_revenue


def compute_percentage(ep_rev: float, total_rev: float) -> str:
    """Return E&P revenue as a percentage of total, rounded to one decimal."""
    pct = round((ep_rev / total_rev) * 100, 1)
    # format exactly like the expected answer, e.g. "89.8%"
    return f"{pct}%"


def main(output_path: str):
    # Step-1: fetch the two numeric inputs through the provided tools
    ep_2012 = get_segment_revenue(2012, "e&p")
    total_2012 = get_total_revenue(2012)

    # Step-2: derive the percentage
    answer = compute_percentage(ep_2012, total_2012)

    # Step-3: persist the answer for the evaluation harness
    with open(output_path, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    main(args.output)
