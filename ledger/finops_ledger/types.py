from pydantic import BaseModel
from typing import List, Optional, Literal

class Message(BaseModel):
    role: Literal["system", "user", "assistant", "tool"]
    content: Optional[str] = None
    tool_calls: Optional[List[dict]] = None
    tool_call_id: Optional[str] = None


class Judgement(BaseModel):
    data_is_natural: int
    trace_is_reasonable: int
    trace_is_sound: int
    reasoning_is_grounded: int
    answer_is_sound: int
    feedback: Optional[str] = None
    model: Optional[str] = None


JUDGEMENT_CRITERIA = (
    "data_is_natural",
    "trace_is_reasonable",
    "trace_is_sound",
    "reasoning_is_grounded",
    "answer_is_sound",
)


def majority_passes(judgements: List["Judgement"]) -> bool:
    """An example passes only if at least half of the judges approve *every* criterion."""
    if not judgements:
        return False
    return all(
        sum(getattr(j, criterion) for j in judgements) * 2 >= len(judgements)
        for criterion in JUDGEMENT_CRITERIA
    )


class Verdict(BaseModel):
    reasoning: str
    is_correct: bool


class DatasetItem(BaseModel):
    user_role: str
    query: str
    schema_reasoning: Optional[str] = None
    schema_sql: Optional[str] = None
    data_reasoning: Optional[str] = None
    data_sql: Optional[str] = None
    expected_output: Optional[str] = None
    agent_dialog: Optional[List[Message]] = None
    data_error: Optional[str] = None
    judgements: Optional[List[Judgement]] = None
    passed_judgement: Optional[bool] = None
    reconciled_feedback: Optional[str] = None
    output_matches_expected: Optional[Verdict] = None
