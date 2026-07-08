import argparse

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    # The scenario table extracted from the disclosure (amounts in thousands)
    # For clarity we represent the numeric year buckets as integers and keep the catch-all bucket
    future_payments = {
        2017: 176_138,
        2018: 166_961,
        2019: 142_987,
        2020: 124_856,
        2021: 118_168,
        "2022 and thereafter": 626_495,
    }

    total_future_min_payments = 1_355_605  # (in thousands) – taken directly from the disclosure

    # “next three years” means the first three chronological years after the reporting date (2017-2019)
    next_three_years = [2017, 2018, 2019]
    amount_next_three_years = sum(future_payments[yr] for yr in next_three_years)

    portion = amount_next_three_years / total_future_min_payments  # proportion
    percentage = round(portion * 100, 1)  # one decimal place as shown in the filing (35.9%)

    answer = f"{percentage}%"

    with open(args.output, "w") as f:
        f.write(answer)

if __name__ == "__main__":
    main()