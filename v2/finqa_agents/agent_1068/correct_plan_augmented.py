import argparse
from typing import List

# Import augmented toolset
from tools_augmented import (
    find_metric_codes_by_keyword,
    latest_common_year,
    get_metric_value,
)


def pick_metric_code(keyword: str) -> str:
    """Return *one* metric code that matches the supplied keyword.
    Preference is given to the exact match; otherwise the first match in
    alphabetical order is returned.
    """
    codes: List[str] = find_metric_codes_by_keyword(keyword)
    if not codes:
        raise RuntimeError(f"No metric codes found containing '{keyword}'.")

    # If an exact code exists (case-insensitive) pick it; else fall back to
    # the first code when sorted.
    for code in codes:
        if code.lower() == keyword.replace(" ", "_").lower():
            return code
    return sorted(codes)[0]


def did_outperform(entity_a: str, entity_b: str) -> str:
    """Return "yes" if *entity_a* outperformed *entity_b* in the latest
    common year of *cumulative total return*, otherwise "no".
    """
    metric_code = pick_metric_code("cumulative total return")
    year = latest_common_year(entity_a, entity_b, metric_code)

    perf_a = get_metric_value(entity_a, metric_code, year)
    perf_b = get_metric_value(entity_b, metric_code, year)

    return "yes" if perf_a > perf_b else "no"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the answer")
    args = parser.parse_args()

    answer = did_outperform("jpmorgan chase", "kbw bank index")

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()