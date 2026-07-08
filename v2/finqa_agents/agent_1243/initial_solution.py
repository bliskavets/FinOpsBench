import argparse


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    # Data derived from the provided scenario table
    # Columns: smart plans and other consumer membership | other commercial membership | commercial medical membership
    # Rows: fully-insured, aso, total commercial medical
    table = {
        "fully_insured": {
            "smart_plans_and_other_consumer": 392_500,
            "other_commercial": 1_586_300,
            "commercial_medical": 1_978_800,
        },
        "aso": {
            "smart_plans_and_other_consumer": 277_500,
            "other_commercial": 1_364_500,
            "commercial_medical": 1_642_000,
        },
        "total": {
            "smart_plans_and_other_consumer": 670_000,
            "other_commercial": 2_950_800,
            "commercial_medical": 3_620_800,
        },
    }

    fully_insured_commercial = table["fully_insured"]["commercial_medical"]
    total_commercial = table["total"]["commercial_medical"]

    percentage = fully_insured_commercial / total_commercial * 100

    # Format to two decimal places as shown in the sample answer
    answer = f"{percentage:.2f}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
