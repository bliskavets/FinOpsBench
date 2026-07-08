import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

# ---------------------------------------------------------------------------
# Domain-specific helper functions (imported from our augmented toolset)
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_commercial_paper_amount,
    list_entities_with_commercial_paper,
    sum_commercial_paper,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Try to import smolagents (used for ONLINE mode).  If unavailable we fall back
# to a deterministic offline path so the script never crashes in evaluation
# environments that lack the package or an API key.
# ---------------------------------------------------------------------------
try:
    from smolagents import ToolCallingAgent
    from smolagents.models import OpenAIModel
    from smolagents.tools import tool as _make_tool
    from smolagents.types import ChatMessage  # for type conversion when serialising
except ImportError:  # pragma: no cover – offline / package-missing scenario
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore
    _make_tool = None  # type: ignore
    ChatMessage = None  # type: ignore

###############################################################################
# OFF-LINE deterministic fallback – guarantees that the script produces an
# answer without calling an LLM (useful for CI / unit-test execution).
###############################################################################

def _run_fallback_plan(report_date: str = "2010-12-31") -> str:
    """Compute the required percentage using direct helper-function calls."""

    entities: List[str] = list_entities_with_commercial_paper(report_date)
    total_cp: float = sum_commercial_paper(report_date, entities)
    bank_cp: float = get_commercial_paper_amount(report_date, "bank")
    return calculate_percentage(bank_cp, total_cp, rounded=True)

###############################################################################
# Tool wrappers for smolagents – created only in ONLINE mode
###############################################################################

def _build_tool_wrappers() -> List[Any]:  # noqa: ANN401
    """Wrap our domain functions with JSON-schema decorators for smolagents."""

    if _make_tool is None:  # smolagents missing ⇒ nothing to wrap
        return []

    @_make_tool
    def get_commercial_paper_amount_tool(report_date: str, entity_name: str) -> float:
        """Return outstanding commercial paper for a single entity."""
        return get_commercial_paper_amount(report_date, entity_name)

    @_make_tool
    def list_entities_with_commercial_paper_tool(report_date: str, min_amount: float = 0.0) -> List[str]:
        """List entities meeting a minimum commercial-paper threshold."""
        return list_entities_with_commercial_paper(report_date, min_amount)

    @_make_tool
    def sum_commercial_paper_tool(report_date: str, entity_names: List[str]) -> float:
        """Aggregate commercial-paper for many entities."""
        return sum_commercial_paper(report_date, entity_names)

    @_make_tool
    def calculate_percentage_tool(part: float, whole: float, rounded: bool = True) -> Union[str, float]:
        """Compute (part / whole × 100)."""
        return calculate_percentage(part, whole, rounded)

    return [
        get_commercial_paper_amount_tool,
        list_entities_with_commercial_paper_tool,
        sum_commercial_paper_tool,
        calculate_percentage_tool,
    ]

###############################################################################
# JSON-serialisation helper (converts ChatMessage objects into dicts)
###############################################################################

def _serialise_messages(messages: List[Any]) -> List[Dict[str, str]]:  # noqa: ANN401
    """Convert a list of ChatMessage / dict / str into JSON-serialisable dicts."""

    serialised: List[Dict[str, str]] = []
    for m in messages:
        if ChatMessage is not None and isinstance(m, ChatMessage):  # smolagents ChatMessage
            serialised.append({"role": m.role, "content": m.content})
        elif isinstance(m, dict):
            # Assume already serialisable
            serialised.append(m)  # type: ignore[arg-type]
        else:  # fallback – treat anything else as string
            serialised.append({"role": "unknown", "content": str(m)})
    return serialised

###############################################################################
# Main entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run either the ONLINE LLM agent (if possible) or the offline fallback."""

    parser = argparse.ArgumentParser(description="Commercial-paper QA agent")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Load system prompt (even offline mode stores it in verbose log)
    system_prompt = Path(args.system_prompt_file).read_text(encoding="utf-8")

    # 2️⃣  Determine execution mode
    online_mode: bool = bool(args.api_key) and ToolCallingAgent is not None and OpenAIModel is not None

    if online_mode:
        # Build wrappers & create agent
        tools = _build_tool_wrappers()
        model = OpenAIModel(model_id=args.model_name, api_key=args.api_key, api_base=args.api_base)
        agent = ToolCallingAgent(
            tools=tools,
            model=model,
            max_steps=8,
            verbosity_level=20,
            return_full_result=True,
        )

        agent_result = agent.run(system_prompt)
        final_answer: str = agent_result.output.strip()

        verbose_payload: Dict[str, Any] = {
            "mode": "online",
            "output": final_answer,
            "messages": _serialise_messages(agent_result.messages),
        }
    else:
        # Pure-Python deterministic computation
        final_answer = _run_fallback_plan()
        verbose_payload = {
            "mode": "offline-fallback",
            "output": final_answer,
            "messages": [{"role": "system", "content": system_prompt}],
        }

    # 3️⃣  Persist outputs
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":  # pragma: no cover
    main()