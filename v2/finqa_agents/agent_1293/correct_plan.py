import argparse
from tools import fetch_weighted_average_useful_life, compute_average

def main():
    parser = argparse.ArgumentParser(description="Derive the average weighted-average useful life for specific intangible-asset categories using the provided tools.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()

    # Step 1: Collect the weighted-average useful life for each required category via the DB abstraction
    categories = [
        "trademarks",
        "acquired rights to use technology",
    ]
    lives = []
    for cat in categories:
        life_years = fetch_weighted_average_useful_life(cat)
        lives.append(life_years)

    # Step 2: Compute their arithmetic average using the helper tool
    avg_life = compute_average(lives)

    # Step 3: Format the answer – drop trailing .0 if the number is an integer
    answer = str(int(avg_life)) if avg_life.is_integer() else str(avg_life)

    # Step 4: Persist the result
    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()