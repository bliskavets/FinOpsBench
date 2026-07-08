import argparse

from tools import get_ae_discount_for_year, compute_percent_change


def main():
    """Derive the percentage increase in statutory capital & surplus due to A&E discounting (2008 ➜ 2009)."""
    parser = argparse.ArgumentParser(description="Correct plan to compute requested percentage change.")
    parser.add_argument("--output", required=True, help="Path to write the computed answer")
    args = parser.parse_args()

    # ---- Step-1: Gather needed base figures via dedicated tools ----------------
    discount_2008 = get_ae_discount_for_year(2008)
    discount_2009 = get_ae_discount_for_year(2009)

    # ---- Step-2: Compute the percentage change between the two years ----------
    answer = compute_percent_change(discount_2008, discount_2009, precision=1)

    # ---- Persist answer -------------------------------------------------------
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
