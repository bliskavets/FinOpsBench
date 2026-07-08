import argparse
from tools import get_cross_border_total, get_cross_border_percentage


def compute_total_assets_2008() -> int:
    """Compute consolidated total assets (in millions USD) for year 2008.

    Steps (multi-hop):
    1. Retrieve total cross-border outstandings for 2008 via the corresponding tool.
    2. Retrieve the percentage those outstandings represent of total assets for 2008 via the percentage tool.
    3. Convert the percentage to a fraction and divide the outstandings by that fraction to get total assets.
    4. Return the result as an integer.
    """
    cross_border_total = get_cross_border_total(2008)          # hop 1
    percentage_raw = get_cross_border_percentage(2008)         # hop 2

    if percentage_raw == 0:
        raise ZeroDivisionError("Percentage for 2008 cannot be zero when computing total assets")

    total_assets = cross_border_total / (percentage_raw / 100.0)  # hop 3 – combine information

    return int(round(total_assets))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer to")
    args = parser.parse_args()

    answer_int = compute_total_assets_2008()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer_int))


if __name__ == "__main__":
    main()