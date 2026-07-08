import argparse

from tools_augmented import compute_period_percentage


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    args = parser.parse_args()

    category = "long-term debt including interest"
    pct = compute_period_percentage(category, "2019", "total", round_to=2)
    answer = f"{pct}%"

    with open(args.output, "w") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
