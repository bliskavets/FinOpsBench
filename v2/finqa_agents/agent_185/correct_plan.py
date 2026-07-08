import argparse

from tools import get_project_cost, compute_percentage_change


PROJECT_NAME = "arcalyst ae"  # canonical name used in the database
YEAR_PREV = 2008
YEAR_CURR = 2009


def solve() -> str:
    """Derive the required percentage change for Arcalyst AE R&D costs.

    Steps (multi-hop):
      1. Retrieve cost for 2008 via *get_project_cost*.
      2. Retrieve cost for 2009 via *get_project_cost*.
      3. Feed both numbers into *compute_percentage_change* helper.
    The helper already formats the number as an integer percentage with a
    trailing percent sign, matching the expected answer format.
    """
    cost_2008 = get_project_cost(PROJECT_NAME, YEAR_PREV)
    cost_2009 = get_project_cost(PROJECT_NAME, YEAR_CURR)

    answer = compute_percentage_change(cost_2008, cost_2009)
    return answer


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="File to write the final answer.")
    args = parser.parse_args()

    answer = solve()
    with open(args.output, "w", encoding="utf-8") as f:
        f.write(answer)


if __name__ == "__main__":
    main()
