import argparse

from tools import get_square_footage


def compute_ratio(as_of_date: str = "2015-12-31") -> float:
    """Return the rounded (2-decimal) ratio of Alpharetta GA to Jersey City NJ
    square footage for the given date.
    """
    sqft_alpha = get_square_footage("alpharetta georgia", as_of_date)
    sqft_jersey = get_square_footage("jersey city new jersey", as_of_date)
    # Keep two-decimal precision as required by the expected answer
    return round(sqft_alpha / sqft_jersey, 2)


def main(output_path: str):
    ratio = compute_ratio()
    with open(output_path, "w", encoding="utf-8") as f:
        # Ensure exactly two decimals        
        f.write(f"{ratio:.2f}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the answer to")
    args = parser.parse_args()
    main(args.output)
