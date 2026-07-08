import argparse
from typing import List

# Import the high-level helper tools built in the previous step
from tools import get_years_with_data, get_cumulative_return


def latest_common_year(entity_a: str, entity_b: str) -> int:
    """Return the most recent calendar year for which *both* entities have data."""
    years_a: List[int] = set(get_years_with_data(entity_a))  # type: ignore[arg-type]
    years_b: List[int] = set(get_years_with_data(entity_b))  # type: ignore[arg-type]

    common_years = sorted(years_a & years_b)
    if not common_years:
        raise RuntimeError(
            f"No overlapping years between '{entity_a}' and '{entity_b}'."  # pragma: no cover
        )
    return common_years[-1]  # latest year


def did_outperform(entity_a: str, entity_b: str) -> str:
    """Return "yes" if *entity_a* outperformed *entity_b* in the latest common year."""
    year = latest_common_year(entity_a, entity_b)
    perf_a = get_cumulative_return(entity_a, year)
    perf_b = get_cumulative_return(entity_b, year)

    return "yes" if perf_a > perf_b else "no"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Where to write the final answer")
    args = parser.parse_args()

    answer = did_outperform("jpmorgan chase", "kbw bank index")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()