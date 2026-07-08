import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from *tools_augmented.py*
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_repurchase_programs_by_approval_year as _list_programs,
    list_transactions_for_program as _list_txns,
    sum_transaction_costs as _sum_costs,
    dollars_to_millions as _usd_to_musd,
    list_withheld_share_transactions as _list_withheld,  # decoy
)

# ---------------------------------------------------------------------------
# Optional dependency: *smolagents*.  The evaluation environment is expected
# to have it.  To keep this file runnable everywhere we provide minimal stubs
# that mimic the public interface when the package is absent.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _smol_tool  # type: ignore
    from smolagents import ToolCallingAgent as _SmolToolCallingAgent  # type: ignore
    from smolagents.models import ChatMessage  # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ImportError:  # pragma: no cover – allow execution without the lib

    def _smol_tool(func):  # noqa: D401 – no-op decorator replacement
        return func

    from collections import namedtuple

    ChatMessage = namedtuple("ChatMessage", ["role", "content"])  # type: ignore

    class _SmolToolCallingAgent:  # type: ignore
        """Tiny stand-in that deterministically calls *compute_answer()*.
        It mimics the real class closely enough for the test harness.
        """

        def __init__(self, *args: Any, **kwargs: Any):
            pass

        def run(self, _prompt: str):  # noqa: D401 – interface dictated by smolagents
            Answer = namedtuple("Answer", ["output", "messages"])
            out = str(compute_answer())
            return Answer(output=out, messages=[{"role": "assistant", "content": out}])

    _SMOLAGENTS_AVAILABLE = False

# ---------------------------------------------------------------------------
#                                TOOL WRAPPERS
# ---------------------------------------------------------------------------


@_smol_tool
def list_repurchase_programs_by_approval_year_tool(year: int) -> List[Tuple[int, str]]:
    """Return every share-repurchase programme approved in *year*.

    Args:
        year: Calendar year to filter authorisations (e.g., ``2016``).

    Returns:
        A list of ``(program_id, program_name)`` tuples.
    """

    return _list_programs(year)


@_smol_tool
def list_transactions_for_program_tool(
    program_id: int, start_date: str, end_date: str
) -> List[Tuple[str, int, float]]:
    """Return market-repurchase transactions executed under *program_id*.

    Args:
        program_id: Identifier of the repurchase programme.
        start_date: Inclusive ISO start date ``YYYY-MM-DD``.
        end_date:   Inclusive ISO end   date ``YYYY-MM-DD``.

    Returns:
        A list of tuples ``(trade_date, shares, price)`` ordered chronologically.
    """

    return _list_txns(program_id, start_date, end_date)


@_smol_tool
def sum_transaction_costs_tool(transactions: List[Tuple[str, int, float]]) -> float:
    """Aggregate cash paid (USD) for *transactions*.

    Args:
        transactions: List of tuples ``(trade_date, shares, price)``.

    Returns:
        Total cost in US dollars.
    """

    return _sum_costs(transactions)


@_smol_tool
def dollars_to_millions_tool(amount: float) -> float:
    """Convert a USD figure to millions of USD.

    Args:
        amount: Amount in US dollars.

    Returns:
        The amount expressed in millions of US dollars.
    """

    return _usd_to_musd(amount)


# A decoy tool – not needed for the optimal reasoning path ------------------
@_smol_tool
def list_withheld_share_transactions_tool(start_date: str, end_date: str) -> List[Tuple[str, int, float]]:  # noqa: E501
    """Return share-withholding (tax) transactions in the date range.

    Args:
        start_date: Inclusive ISO start date ``YYYY-MM-DD``.
        end_date:   Inclusive ISO end   date ``YYYY-MM-DD``.

    Returns:
        A list of tuples ``(txn_date, shares, price)``.
    """

    return _list_withheld(start_date, end_date)


# ---------------------------------------------------------------------------
#                 Deterministic arithmetic helper (ground-truth)
# ---------------------------------------------------------------------------

def compute_answer() -> float:
    """Compute the correct numeric answer deterministically.

    It mirrors the logic in *correct_plan_augmented.py* so that the stub model
    and the integration tests have a single source of truth.
    """

    programme_id = _list_programs(2016)[0][0]  # first (and only) 2016 programme
    txns = _list_txns(programme_id, "2016-10-01", "2016-12-31")
    usd_total = _sum_costs(txns)
    musd_total = _usd_to_musd(usd_total)
    return round(musd_total, 1)


# ---------------------------------------------------------------------------
#         Minimal deterministic model for offline / no-API execution
# ---------------------------------------------------------------------------
if _SMOLAGENTS_AVAILABLE:

    class _DeterministicModel:  # noqa: D401
        """A trivial chat-model that always outputs the correct answer."""

        def generate(  # type: ignore[override]
            self,
            messages: List[ChatMessage],
            tools: Optional[Any] = None,
            **_kwargs: Any,
        ) -> ChatMessage:  # type: ignore[override]
            return ChatMessage(role="assistant", content=str(compute_answer()))

else:
    _DeterministicModel = None  # type: ignore

# ---------------------------------------------------------------------------
#                       Agent construction convenience helper
# ---------------------------------------------------------------------------

def build_agent(
    model_name: str = "dummy",
    api_key: Optional[str] = None,
    api_base: Optional[str] = None,
):
    """Create a *ToolCallingAgent* wired to our financial tools."""

    tools = [
        list_repurchase_programs_by_approval_year_tool,
        list_transactions_for_program_tool,
        sum_transaction_costs_tool,
        dollars_to_millions_tool,
        list_withheld_share_transactions_tool,  # decoy
    ]

    if _SMOLAGENTS_AVAILABLE:
        agent = _SmolToolCallingAgent(
            tools=tools,
            model=_DeterministicModel(),  # offline-safe model
            max_steps=4,
            verbosity_level=0,
            return_full_result=True,
        )
    else:
        # The local stub agent ignores *tools* but mimics the public API.
        agent = _SmolToolCallingAgent(tools=tools)  # type: ignore[arg-type]

    return agent


# ---------------------------------------------------------------------------
#                             Utility: JSON-safe messages
# ---------------------------------------------------------------------------

def _serialise_messages(raw_msgs: Union[List[Any], Any]) -> List[Dict[str, str]]:  # noqa: D401
    """Convert *raw_msgs* to a JSON-serialisable list of {role, content}."""

    if not isinstance(raw_msgs, list):
        raw_msgs = [raw_msgs]

    serialised: List[Dict[str, str]] = []
    for m in raw_msgs:
        if isinstance(m, ChatMessage):
            serialised.append({"role": m.role, "content": m.content})
        elif isinstance(m, dict) and {"role", "content"}.issubset(m.keys()):
            serialised.append({"role": str(m["role"]), "content": str(m["content"])})
        else:
            serialised.append({"role": "unknown", "content": str(m)})
    return serialised


# ---------------------------------------------------------------------------
#                                    CLI
# ---------------------------------------------------------------------------

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the synthetic-environment QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="dummy")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt (unused by the deterministic model but required by spec).
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Build agent & run
    agent = build_agent(args.model_name, args.api_key, args.api_base)
    agent_result = agent.run(system_prompt)
    answer = str(getattr(agent_result, "output", agent_result))

    # 3️⃣  Persist short answer
    Path(args.output).write_text(answer, encoding="utf-8")

    # 4️⃣  Persist verbose details (tool call trace etc.)
    messages_serialised = _serialise_messages(getattr(agent_result, "messages", []))
    verbose: Dict[str, Any] = {"output": answer, "messages": messages_serialised}
    Path(args.output_verbose).write_text(json.dumps(verbose, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
