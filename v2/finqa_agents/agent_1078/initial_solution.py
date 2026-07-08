import argparse
import re

def parse_amount(value_str):
    """Convert string like '$ 15.0' to float 15.0"""
    # Remove dollar sign, commas, parentheses, whitespace
    cleaned = re.sub(r'[^0-9.\-]', '', value_str)
    return float(cleaned) if cleaned else 0.0

SCENARIO_TABLE = {
    "non-bank": "$ 9.7",
    "bank": "$ 15.0",
    "total": "$ 24.7",
}

def compute_percentage_bank_cp(table_dict):
    bank_val = parse_amount(table_dict["bank"])
    total_val = parse_amount(table_dict["total"])
    if total_val == 0:
        raise ValueError("Total commercial paper value cannot be zero.")
    percentage = (bank_val / total_val) * 100
    # Round to nearest whole percentage as in the disclosed answer (61%)
    return f"{round(percentage)}%"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    answer = compute_percentage_bank_cp(SCENARIO_TABLE)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
