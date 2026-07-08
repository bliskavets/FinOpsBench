import argparse

def compute_amortization_rate(useful_life_years: float) -> float:
    """Given useful life in years return yearly amortization rate as percentage."""
    return (1.0 / useful_life_years) * 100


def get_trademark_useful_life() -> float:
    """Return the weighted average useful life in years for trademarks by parsing the embedded table."""
    # Embedded representation of the markdown table contained in the scenario description.
    # Column 0: intangible asset category, Column 1: weighted average useful life (years)
    raw_table = [
        ("purchased technology", 6),
        ("customer contracts and relationships", 10),
        ("trademarks", 7),
        ("acquired rights to use technology", 9),
        ("localization", 1),
        ("other intangibles", 3),
    ]
    # Search for trademarks
    for name, life in raw_table:
        if name.lower() == "trademarks":
            return life
    raise ValueError("Trademarks useful life not found in table")


def main(output_path: str):
    useful_life = get_trademark_useful_life()
    rate = compute_amortization_rate(useful_life)
    # Round to one decimal place as in provided answer (14.3%)
    rounded_rate = round(rate, 1)
    answer_str = f"{rounded_rate}%"

    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer_str)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Compute average yearly amortization rate for trademarks.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()

    main(args.output)
