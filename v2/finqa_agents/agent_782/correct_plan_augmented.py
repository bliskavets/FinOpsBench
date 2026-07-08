import argparse
from typing import List

from tools_augmented import (
    find_issuer_id_by_name,
    list_security_ids_for_issuer,
    get_security_issue_year,
    get_security_type,
    get_security_value_thousand,
)


def total_kilimanjaro_notes_2014() -> int:
    """Calculate total face value (in thousands) of Kilimanjaro *notes* issued in 2014.

    The function purposefully chains several small-scope tools so that an agent
    solving the same task needs to reason over multiple calls / hops:

    1. identify the issuer id by its name (find_issuer_id_by_name)
    2. obtain every security for that issuer (list_security_ids_for_issuer)
    3. for each security
       a. check the issue year (get_security_issue_year)
       b. verify it is a *note* (get_security_type)
       c. retrieve its value (get_security_value_thousand)
    4. aggregate only those matching year==2014 & type=="note".
    """

    # 1. Resolve issuer id (case-insensitive search)
    issuer_id = find_issuer_id_by_name("kilimanjaro")

    # 2. Fetch every security belonging to the issuer
    security_ids: List[int] = list_security_ids_for_issuer(issuer_id)

    # 3. Iterate and apply the filters
    total_value_thousand = 0
    for sid in security_ids:
        if get_security_issue_year(sid) != 2014:
            continue  # year mismatch
        if get_security_type(sid).lower() != "note":
            continue  # not a note (could be bond, swap, etc.)
        total_value_thousand += get_security_value_thousand(sid)

    return total_value_thousand


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True, help="Path to write the resulting answer")
    args = parser.parse_args()

    answer = total_kilimanjaro_notes_2014()

    with open(args.output, "w", encoding="utf-8") as f:
        f.write(str(answer))


if __name__ == "__main__":
    main()
