import argparse
from tools_augmented import (
    search_entities,
    get_metrics_for_entity,
    get_years_available,
    get_value,
    subtract_values,
)


def main():
    parser = argparse.ArgumentParser(
        description="Compute change in risk-weighted assets (2012 – 2011) using augmented tools"
    )
    parser.add_argument("--output", required=True, help="File to write the final answer")
    args = parser.parse_args()

    # ------------------------------------------------------------------
    # 1. Locate the relevant entity.
    # ------------------------------------------------------------------
    # We know from the scenario description that the numbers refer to Group Inc.
    # We deliberately discover it through the helper instead of hard-coding.
    matching_entities = search_entities("group")  # case-insensitive substring search
    if not matching_entities:
        raise RuntimeError("No entities containing the word 'group' found in DB.")

    # There could be several matches like "Group Inc." or others containing the word.
    # We pick the one that exactly matches (ignoring case) if present; otherwise the first.
    entity_name = None
    for ent in matching_entities:
        if ent.lower() == "group inc.":
            entity_name = ent
            break
    if entity_name is None:
        entity_name = matching_entities[0]

    # ------------------------------------------------------------------
    # 2. Among this entity’s metrics, find the one for risk-weighted assets.
    # ------------------------------------------------------------------
    metrics = get_metrics_for_entity(entity_name)
    # Choose metric containing both keywords "risk" and "weighted"
    metric_name = None
    for m in metrics:
        if "risk" in m and "weighted" in m:
            metric_name = m
            break
    if metric_name is None:
        raise RuntimeError(f"No risk-weighted asset metric found for entity {entity_name}.")

    # ------------------------------------------------------------------
    # 3. Ensure the required years are present and retrieve values.
    # ------------------------------------------------------------------
    years_available = get_years_available(entity_name, metric_name)
    if 2012 not in years_available or 2011 not in years_available:
        raise RuntimeError("Required years 2011 and 2012 are not both available for computation.")

    value_2012 = get_value(entity_name, metric_name, 2012)
    value_2011 = get_value(entity_name, metric_name, 2011)

    # ------------------------------------------------------------------
    # 4. Compute the difference (2012 – 2011).
    # ------------------------------------------------------------------
    change = subtract_values(value_2012, value_2011)

    # ------------------------------------------------------------------
    # 5. Output result.
    # ------------------------------------------------------------------
    with open(args.output, "w") as f:
        f.write(str(change))


if __name__ == "__main__":
    main()
