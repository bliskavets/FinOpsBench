import argparse

TABLE_DATA = {
    "the americas": 6459,
    "europe": 4864,
    "asia": 130,
}

def calculate_percentage():
    americas_doors = TABLE_DATA["the americas"]
    total_doors = sum(TABLE_DATA.values())
    # A small safety-check that the total from the table is the one mentioned in the report (11,453)
    # If for any reason the summed value differs from the stated total, the stated total takes precedence.
    stated_total = 11453
    if abs(total_doors - stated_total) > 0:  # They should be identical, but be defensive.
        total_doors = stated_total

    percentage = americas_doors / total_doors * 100
    # The 10-K rounds percentages to the nearest whole number
    return f"{round(percentage)}%"

def main(output_path: str):
    answer = calculate_percentage()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Initial solution for percentage of doors in the Americas.")
    parser.add_argument("--output", required=True, help="Path to the output file where the answer will be written.")
    args = parser.parse_args()
    main(args.output)