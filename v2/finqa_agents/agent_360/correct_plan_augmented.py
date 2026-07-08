import sys
from typing import List

# Import augmented tools
from tools_augmented import (
    resolve_index_alias,
    get_yearly_values_for_index,
    calculate_percentage_return,
)


def compute_six_year_return(alias: str, start_year: int, end_year: int) -> str:
    """Orchestrates the multi-hop retrieval over the augmented DB.

    Steps executed with dedicated tools:
        1. resolve_index_alias → internal index_id.
        2. get_yearly_values_for_index → ordered list of values.
        3. calculate_percentage_return → arithmetic on first & last values.
        4. Round and format as a percentage string.
    """
    # Hop 1 – alias → id
    index_id: int = resolve_index_alias(alias)

    # Hop 2 – id + years → list[values]
    yearly_values: List[float] = get_yearly_values_for_index(index_id, start_year, end_year)
    if len(yearly_values) < 2:
        raise ValueError("Not enough yearly data to compute return.")

    # Hop 3 – values → percentage
    pct = calculate_percentage_return(yearly_values[0], yearly_values[-1])

    # Final formatting (nearest whole percent with % sign)
    return f"{round(pct)}%"


def main():
    # Handle optional CLI argument for output path
    output_path = None
    if "--output" in sys.argv:
        idx = sys.argv.index("--output")
        if idx + 1 < len(sys.argv):
            output_path = sys.argv[idx + 1]

    # Parameters derived from the question
    index_alias = "dow jones u.s. technology supersector index"  # could be any alias/case
    start_year = 2011
    end_year = 2016

    answer = compute_six_year_return(index_alias, start_year, end_year)

    if output_path:
        with open(output_path, "w") as f:
            f.write(answer)
    else:
        print(answer)


if __name__ == "__main__":
    main()
