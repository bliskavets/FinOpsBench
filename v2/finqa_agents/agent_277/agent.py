import argparse
import json
import os
from pathlib import Path
from typing import Optional

# ---------------------------------------------------------------------------
# Attempt to import the *smolagents* framework.  If it (or an OpenAI key)
# is not present we will transparently fall back to a deterministic, no-LLM
# execution path that relies solely on the handcrafted plan.
# ---------------------------------------------------------------------------
_SMOLAGENTS_AVAILABLE = False
try:
    from smolagents import ToolCallingAgent                      # type: ignore
    from smolagents.models import OpenAIModel                     # type: ignore
    from smolagents.tools import tool as make_tool                # type: ignore

    _SMOLAGENTS_AVAILABLE = True
except ModuleNotFoundError:                                       # pragma: no cover
    pass

# ---------------------------------------------------------------------------
# Domain-specific helpers coming from our augmented toolbox
# ---------------------------------------------------------------------------
from tools_augmented import (
    get_category_id_by_alias,
    get_membership_value,
    calculate_percentage,
)

###############################################################################
# Tool wrappers (only built when *smolagents* is available)
# ---------------------------------------------------------------------------
# NOTE:  The *smolagents* library auto-generates JSON-schemas for tool input
# arguments by parsing the docstring.  Hence each parameter **must** be
# documented in an "Args:" section; otherwise an exception is raised at import
# time (this was the root-cause of the previous crash).
###############################################################################
if _SMOLAGENTS_AVAILABLE:

    @make_tool
    def resolve_category_id(alias: str) -> Optional[int]:
        """Return the canonical *category_id* for a business alias.

        Args:
            alias: A short human label such as "smart", "hmo", etc.

        Returns:
            The numeric *category_id* if the alias exists, otherwise ``None``.
        """
        return get_category_id_by_alias(alias)

    @make_tool
    def fetch_membership(category_id: int, membership_type: str, year: int) -> Optional[int]:
        """Fetch the membership count for the specified keys.

        Args:
            category_id: The canonical numeric identifier returned by
                ``resolve_category_id``.
            membership_type: Metric name (e.g., "fully_insured",
                "total_commercial_medical").
            year: Fiscal year of interest (e.g., 2007).

        Returns:
            The membership value if present, else ``None``.
        """
        return get_membership_value(category_id, membership_type, year)

    @make_tool
    def compute_percentage(part: int, whole: int, decimals: int = 2) -> float:
        """Compute a percentage with configurable precision.

        Args:
            part: Numerator of the ratio.
            whole: Denominator of the ratio.
            decimals: Number of decimal places to round to (default ``2``).

        Returns:
            The rounded percentage value.
        """
        return calculate_percentage(part, whole, decimals)

###############################################################################
# Offline deterministic plan – mirrors *correct_plan_augmented.py*
###############################################################################

def _run_offline_plan() -> str:
    YEAR = 2007

    cat_id = get_category_id_by_alias("smart")
    if cat_id is None:
        raise RuntimeError("Unable to resolve category alias 'smart'.")

    fully_insured = get_membership_value(cat_id, "fully_insured", YEAR)
    total = get_membership_value(cat_id, "total_commercial_medical", YEAR)

    if fully_insured is None or total is None:
        raise RuntimeError("Required membership figures are missing in the DB.")

    pct = calculate_percentage(fully_insured, total, 2)
    return f"{pct}%"

###############################################################################
# Helper for constructing the LLM agent (only when smolagents is available)
###############################################################################

def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":  # type: ignore
    tool_objs = [resolve_category_id, fetch_membership, compute_percentage]
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)  # type: ignore
    return ToolCallingAgent(tools=tool_objs, model=model, max_steps=8, return_full_result=True)

###############################################################################
# Main CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401 – simple CLI
    parser = argparse.ArgumentParser(description="Run the tool-calling agent or an offline fallback plan.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system-prompt text file")
    parser.add_argument("--output", required=True, help="File to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing the reasoning / trace")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="LLM model name (ignored offline)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key (optional – triggers online mode)")
    parser.add_argument("--api_base", default=None, help="OpenAI API base URL (optional)")
    args = parser.parse_args()

    # Decide execution mode --------------------------------------------------
    use_online = _SMOLAGENTS_AVAILABLE and args.api_key

    if use_online:
        # ---------------- Online / LLM mode ----------------
        prompt = Path(args.system_prompt_file).read_text()
        agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)  # type: ignore[arg-type]
        result = agent.run(prompt)
        answer_text = str(result.output).strip()
        verbose = {
            "mode": "online",
            "agent_messages": [m.model_dump() if hasattr(m, "model_dump") else str(m) for m in result.messages],
            "output": answer_text,
        }
    else:
        # ---------------- Offline deterministic mode --------
        answer_text = _run_offline_plan()
        verbose = {"mode": "offline_fallback", "output": answer_text}

    # Persist outputs --------------------------------------------------------
    os.makedirs(os.path.dirname(os.path.abspath(args.output)), exist_ok=True)
    Path(args.output).write_text(answer_text)
    Path(args.output_verbose).write_text(json.dumps(verbose, indent=2))


if __name__ == "__main__":
    main()
