import argparse

def main():
    parser = argparse.ArgumentParser(description="Compute percentage of future minimum rental payments due after 2022.")
    parser.add_argument("--output", required=True, help="Path to output file where the answer will be stored")
    args = parser.parse_args()

    # Data taken from the table in the scenario description (amounts in millions)
    payments_by_period = {
        2018: 299,
        2019: 282,
        2020: 262,
        2021: 205,
        2022: 145,
        "2023 - thereafter": 771,
        "total": 1964,
    }

    total_future_payments = payments_by_period["total"]
    payments_after_2022 = payments_by_period["2023 - thereafter"]

    percentage = round(payments_after_2022 / total_future_payments * 100)

    answer = f"{percentage}%"

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)

if __name__ == "__main__":
    main()
