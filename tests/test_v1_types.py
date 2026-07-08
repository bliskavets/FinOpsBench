from finopsbench_v1.types import DatasetItem, Judgement, majority_passes


def make_judgement(score: int, **overrides) -> Judgement:
    fields = dict(
        data_is_natural=score,
        trace_is_reasonable=score,
        trace_is_sound=score,
        reasoning_is_grounded=score,
        answer_is_sound=score,
    )
    fields.update(overrides)
    return Judgement(**fields)


def test_unanimous_approval_passes():
    assert majority_passes([make_judgement(1)] * 3)


def test_two_of_three_passes():
    assert majority_passes([make_judgement(1), make_judgement(1), make_judgement(0)])


def test_one_of_three_fails():
    assert not majority_passes([make_judgement(1), make_judgement(0), make_judgement(0)])


def test_single_failing_criterion_rejects_example():
    # 2/3 judges reject one criterion -> the whole example is rejected,
    # even though every other criterion is unanimously approved.
    good = make_judgement(1)
    bad = make_judgement(1, reasoning_is_grounded=0)
    assert not majority_passes([good, bad, bad])


def test_no_judgements_fails():
    assert not majority_passes([])


def test_dataset_item_roundtrip():
    item = DatasetItem(
        user_role="CFO",
        query="What is the total outstanding balance?",
        schema_sql="CREATE TABLE t (x INTEGER);",
        data_sql="INSERT INTO t VALUES (1);",
        expected_output="1",
    )
    restored = DatasetItem.model_validate_json(item.model_dump_json())
    assert restored == item
    assert restored.passed_judgement is None
