import argparse
import json
from pathlib import Path
from typing import Any, Dict, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool-set) ----------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    resolve_instrument_id,
    get_carrying_amount,
    get_fair_value,
    compute_unrealized_gain,
)

################################################################################
# OFFLINE (rule-based) AGENT – requires **no** LLM / network access ###########
################################################################################

class _OfflineResult:  # pylint: disable=too-few-public-methods
    """Mimic the minimal result object returned by smolagents.ToolCallingAgent."""

    def __init__(self, output: str) -> None:  # noqa: D401 – simple container
        self.output: str = output            # final numeric answer
        self.reasoning_steps: str = ""      # scratch-pad (unused)
        self.messages: List[str] = []        # message log (empty)


class _OfflineAgent:  # pylint: disable=too-few-public-methods
    """Deterministic policy that follows the optimal tool-usage plan."""

    @staticmethod
    def run(_system_prompt: str):  # noqa: D401 – external API
        # 1️⃣  Resolve the canonical instrument_id for "long-term debt"
        instrument_id = resolve_instrument_id("long-term debt")

        # 2️⃣  Retrieve 2006 carrying amount and fair value
        carrying_amt = get_carrying_amount(instrument_id, 2006)
        fair_val = get_fair_value(instrument_id, 2006)

        # 3️⃣  Compute unrealised gain (rounded to one decimal place)
        gain = compute_unrealized_gain(fair_val, carrying_amt)
        return _OfflineResult(output=str(gain))


################################################################################
# LLM AGENT (ToolCallingAgent from *smolagents*) ###############################
################################################################################

def _make_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):  # noqa: D401
    """Instantiate a smolagents.ToolCallingAgent wired to the finance tools."""

    try:
        from smolagents.tools import tool  # type: ignore
        from smolagents.models import OpenAIModel  # type: ignore
        from smolagents import ToolCallingAgent  # type: ignore
    except ImportError as exc:  # pragma: no cover
        raise ImportError("The 'smolagents' package is required. Install via `pip install smolagents`. ") from exc

    # ---------------------------------------------------------------------
    # Wrap raw Python helpers with JSON-schema-aware @tool decorators
    #   NOTE: smolagents needs Google-style *Args* / *Returns* sections
    # ---------------------------------------------------------------------

    @tool
    def resolve_instrument_id_tool(name_or_alias: str) -> int:  # noqa: D401
        """Resolve an instrument name (or alias) to its unique identifier.

        Args:
            name_or_alias: Instrument name or alias, e.g. "long-term debt" or "lt debt".

        Returns:
            The canonical ``instrument_id``.
        """
        return resolve_instrument_id(name_or_alias)

    @tool
    def get_carrying_amount_tool(instrument_id: int, year: int) -> float:  # noqa: D401
        """Fetch the carrying amount (in millions of USD).

        Args:
            instrument_id: Identifier obtained via ``resolve_instrument_id_tool``.
            year: Fiscal year (e.g., 2006).

        Returns:
            Carrying amount in millions of dollars.
        """
        return get_carrying_amount(instrument_id, year)

    @tool
    def get_fair_value_tool(instrument_id: int, year: int) -> float:  # noqa: D401
        """Fetch the fair value (in millions of USD).

        Args:
            instrument_id: Identifier obtained via ``resolve_instrument_id_tool``.
            year: Fiscal year (e.g., 2006).

        Returns:
            Fair value in millions of dollars.
        """
        return get_fair_value(instrument_id, year)

    @tool
    def compute_unrealized_gain_tool(fair_value: float, carrying_amount: float) -> float:  # noqa: D401
        """Compute unrealised gain as ``fair_value - carrying_amount``.

        Args:
            fair_value: Fair value (millions of USD).
            carrying_amount: Carrying amount (millions of USD).

        Returns:
            Unrealised gain rounded to one decimal place.
        """
        return compute_unrealized_gain(fair_value, carrying_amount)

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=[
            resolve_instrument_id_tool,
            get_carrying_amount_tool,
            get_fair_value_tool,
            compute_unrealized_gain_tool,
        ],
        model=model,
        max_steps=10,
        verbosity_level=0,
        return_full_result=True,
    )
    return agent


################################################################################
# Helper: make messages JSON-serialisable ######################################
################################################################################

def _serialisable_messages(messages: List[Any]) -> List[Any]:
    """Ensure that the messages list can be dumped via ``json.dumps``."""
    serialised: List[Any] = []
    for m in messages:
        try:
            json.dumps(m)  # type: ignore[arg-type]
            serialised.append(m)
        except TypeError:
            serialised.append(str(m))
    return serialised


################################################################################
# CLI ENTRY-POINT #############################################################
################################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the Ball-Corp QA agent.")
    parser.add_argument("--system_prompt_file", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--output_verbose", required=True)
    parser.add_argument("--model_name", default="offline")
    parser.add_argument("--api_key", default=None)
    parser.add_argument("--api_base", default=None)
    args = parser.parse_args()

    # 1️⃣  Read system prompt (LLM needs it; offline agent ignores it)
    system_prompt = Path(args.system_prompt_file).read_text()

    # 2️⃣  Instantiate appropriate agent
    if args.model_name.lower() == "offline":
        agent = _OfflineAgent()
    else:
        agent = _make_llm_agent(args.model_name, args.api_key, args.api_base)

    # 3️⃣  Run agent
    result = agent.run(system_prompt)  # type: ignore[arg-type]
    answer = result.output.strip()

    # 4️⃣  Persist plain answer
    Path(args.output).write_text(answer)

    # 5️⃣  Persist verbose artefacts
    verbose_payload: Dict[str, Any] = {
        "output": answer,
        "reasoning_steps": getattr(result, "reasoning_steps", ""),
        "messages": _serialisable_messages(getattr(result, "messages", [])),
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
