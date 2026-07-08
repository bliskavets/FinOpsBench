import argparse

from tools_augmented import get_metric_value


def decide_answer(year: int = 2006) -> str:
    """Determine whether more shares have already been issued/allocated than
    remain to be issued under the company’s equity compensation plans for the
    given fiscal year.

    Logic:
      • Pull the *aggregate* ("total") row for the year.
      • Compare column-(c) "remaining_available" with column-(a) "to_be_issued".
      • If remaining_available > to_be_issued → answer "yes" else "no".
    """
    to_be_issued = get_metric_value(year, "total", "to_be_issued")
    remaining_available = get_metric_value(year, "total", "remaining_available")

    if to_be_issued is None or remaining_available is None:
        raise ValueError(
            "Required metrics were not found for year {year}.".format(year=year)
        )

    return "yes" if remaining_available > to_be_issued else "no"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the final answer")
    args = parser.parse_args()

    answer = decide_answer(2006)

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
