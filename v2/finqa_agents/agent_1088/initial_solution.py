import argparse

TABLE = [
    {"company": "entergy arkansas", "total": 4999},
    {"company": "entergy gulf states louisiana", "total": 3574},
    {"company": "entergy louisiana", "total": 5854},
    {"company": "entergy mississippi", "total": 3224},
    {"company": "entergy new orleans", "total": 745},
    {"company": "entergy texas", "total": 2543},
    {"company": "system energy", "total": 1139},
]

def calculate_portion():
    total_capacity = sum(row["total"] for row in TABLE)
    arkansas_capacity = next(row["total"] for row in TABLE if row["company"] == "entergy arkansas")
    portion = arkansas_capacity / total_capacity * 100
    # round to one decimal place as in the expected answer (22.6%)
    return f"{portion:.1f}%"

def main(output_path: str):
    answer = calculate_portion()
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be written")
    args = parser.parse_args()
    main(args.output)
