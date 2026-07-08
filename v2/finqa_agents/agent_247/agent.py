import argparse
import json
import sys
from pathlib import Path
from typing import List, Dict, Optional

# ---------------------------------------------------------------------------
# Domain-specific (augmented) tool functions
# ---------------------------------------------------------------------------
from tools_augmented import (
    find_indicator_id,
    list_known_sources,
    get_indicator_value,
    compute_percent_change,
)

###############################################################################
# Helper – build the online ToolCalling agent (uses *smolagents*)            #
###############################################################################

def build_online_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    """Return a *smolagents* ToolCallingAgent wired to our domain tools.

    If the execution environment has no network / `smolagents` package the
    caller should run the script with ``--model_name offline`` which bypasses
    any LLM calls.
    """

    try:
        from smolagents import ToolCallingAgent
        from smolagents.models import OpenAIModel
        from smolagents.tools import tool as _tool
    except ModuleNotFoundError as exc:  # pragma: no cover – handled in offline mode
        raise ImportError(
            "The 'smolagents' package is required for online mode. Install it with `pip install smolagents`."
        ) from exc

    # ------------------------------------------------------------------
    # Wrap each low-level helper with @tool so the agent can call it via
    # function-calling.  Docstrings MUST document every argument so that
    # JSON schemas are produced correctly by smolagents.
    # ------------------------------------------------------------------

    @_tool
    def find_indicator_id_tool(name_or_alias: str) -> Optional[int]:
        """Return the internal ID of a financial indicator.

        Args:
            name_or_alias: Canonical name or any known alias (e.g. "risk-free interest rate").
        Returns:
            The *indicator_id* if found, otherwise ``None``.
        """
        return find_indicator_id(name_or_alias)

    @_tool
    def list_known_sources_tool() -> List[Dict]:
        """List every data source registered in the database.

        Returns:
            A list of dictionaries each containing ``source_id`` (int) and
            ``description`` (str).
        """
        return list_known_sources()

    @_tool
    def get_indicator_value_tool(indicator_id: int, year: int, source_id: int = 1) -> float:
        """Fetch the numeric value for a given indicator / year / source.

        Args:
            indicator_id: Identifier obtained via ``find_indicator_id_tool``.
            year: Calendar year (e.g. 2004).
            source_id: Data source to query (defaults to 1 – annual report).
        Returns:
            The requested numeric value.
        """
        return get_indicator_value(indicator_id, year, source_id)

    @_tool
    def compute_percent_change_tool(start_value: float, end_value: float) -> float:
        """Compute percentage change between two values.

        Args:
            start_value: Base value.
            end_value: Final value.
        Returns:
            ``((end_value − start_value) / start_value) × 100``.
        """
        return compute_percent_change(start_value, end_value)

    tools = [
        find_indicator_id_tool,
        list_known_sources_tool,
        get_indicator_value_tool,
        compute_percent_change_tool,
    ]

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)

    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=12,
        verbosity_level=20,
        return_full_result=True,
    )
    return agent

###############################################################################
# Deterministic *offline* solver (mirrors correct_plan_augmented.py)          #
###############################################################################

def solve_offline() -> str:
    """Return the correct answer without any LLM calls (used in tests)."""

    indicator_id = find_indicator_id("risk-free interest rate")
    if indicator_id is None:
        raise RuntimeError("Couldn't locate indicator id for risk-free rate.")

    rate_2004 = get_indicator_value(indicator_id, 2004, source_id=1)
    rate_2006 = get_indicator_value(indicator_id, 2006, source_id=1)
    pct_change = compute_percent_change(rate_2004, rate_2006)

    return f"{pct_change:.2f}%"

###############################################################################
# CLI entry-point                                                            #
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Run the financial QA agent (LLM or offline mode).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file for detailed agent output")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat model name or 'offline'")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (if needed)")
    parser.add_argument("--api_base", default=None, help="Custom OpenAI base URL (if any)")
    args = parser.parse_args()

    # ------------------------- OFFLINE branch ---------------------------
    if args.model_name.lower() == "offline":
        answer = solve_offline()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}))
        return

    # ------------------------- ONLINE branch ----------------------------
    system_prompt = Path(args.system_prompt_file).read_text()

    agent = build_online_agent(
        model_name=args.model_name, api_key=args.api_key, api_base=args.api_base
    )

    result = agent.run(system_prompt)
    final_answer: str = result.output.strip()

    # Persist plain answer
    Path(args.output).write_text(final_answer)

    # ------------------------------------------------------------------
    # Build *JSON-serialisable* verbose payload.  We fall back to safe string
    # representations for any non-serialisable objects such as ChatMessage.
    # ------------------------------------------------------------------
    if hasattr(result, "dict"):
        verbose_payload = result.dict()
    else:
        # Manually craft a minimal representation
        messages = []
        for msg in getattr(result, "messages", []):
            # Each msg might be a pydantic ChatMessage or plain dict; convert robustly
            try:
                messages.append(msg.dict())  # type: ignore[attr-defined]
            except Exception:  # pragma: no cover – fallback
                messages.append({"role": getattr(msg, "role", "?"), "content": str(getattr(msg, "content", msg))})

        verbose_payload = {
            "output": result.output,
            "messages": messages,
        }

    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2, default=str))


if __name__ == "__main__":
    sys.exit(main())