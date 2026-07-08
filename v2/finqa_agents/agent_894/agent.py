import argparse
import json
from pathlib import Path
from typing import Any, List, Optional

# ---------------------------------------------------------------------------
# Domain-specific helpers (these are the *actual* business-logic functions
# implemented in tools_augmented.py; we will merely wrap them so the LLM can
# call them via smol-agents).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_entergy_related_company_names,
    list_supported_fuel_types,
    get_company_capability_for_fuel,
    sum_values,
    calculate_percentage,
)

# ---------------------------------------------------------------------------
# Attempt to import smol-agents.  When the library is unavailable (e.g. during
# offline unit-tests) we transparently fall back to a deterministic solution
# that invokes the same underlying helpers without an LLM.
# ---------------------------------------------------------------------------
SMOLAGENTS_AVAILABLE = False
try:
    from smolagents.tools import tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore

    SMOLAGENTS_AVAILABLE = True
except ImportError:
    # Running in an environment without smol-agents / OpenAI connectivity.
    pass

###############################################################################
# 1️⃣  Deterministic (offline) execution path                                  #
###############################################################################

def _compute_answer_offline() -> str:
    """Compute the required percentage **without** an LLM.

    The logic mirrors the optimal multi-tool plan that an LLM is expected to
    discover, thereby guaranteeing we always obtain the correct answer even
    in CI environments that lack network access.
    """

    entergy_companies: List[str] = list_entergy_related_company_names()
    fuel_types: List[str] = list_supported_fuel_types()

    total_mw = 0.0
    nuclear_mw = 0.0

    for company in entergy_companies:
        for fuel in fuel_types:
            mw = get_company_capability_for_fuel(company, fuel)
            if mw == 0:
                continue
            total_mw += mw
            if fuel == "nuclear":
                nuclear_mw += mw

    return calculate_percentage(nuclear_mw, total_mw)

###############################################################################
# 2️⃣  smol-agents tool wrappers (only defined if the library is present)      #
###############################################################################
if SMOLAGENTS_AVAILABLE:

    @tool
    def list_entergy_related_company_names_tool() -> List[str]:
        """Return company names that are part of the Entergy system."""
        return list_entergy_related_company_names()


    @tool
    def list_supported_fuel_types_tool() -> List[str]:
        """Return every fuel type recorded in the database."""
        return list_supported_fuel_types()


    @tool
    def get_company_capability_for_fuel_tool(company_name: str, fuel_type: str) -> float:
        """Return the MW capability for the specified *company* and *fuel type*.

        Args:
            company_name: The exact company name (e.g., "entergy arkansas").
            fuel_type:    Fuel type name (e.g., "nuclear", "gas/oil").

        Returns:
            The dependable load-carrying capability in megawatts (float).  If the
            company has no units of the requested fuel type, ``0.0`` is
            returned.
        """
        return get_company_capability_for_fuel(company_name, fuel_type)


    @tool
    def sum_values_tool(numbers: List[float]) -> float:
        """Return the arithmetic sum of *numbers*.

        Args:
            numbers: A list of numeric values to be summed.

        Returns:
            The sum of ``numbers`` as a float.
        """
        return sum_values(numbers)


    @tool
    def calculate_percentage_tool(numerator: float, denominator: float) -> str:
        """Convert a ratio to a percentage string with one decimal place.

        Args:
            numerator:   The numerator of the ratio.
            denominator: The denominator of the ratio.  Must not be zero.

        Returns:
            A percentage string, e.g., "23.8%".
        """
        return calculate_percentage(numerator, denominator)


    # ---------------------------------------------------------------------
    # Helper to construct a ToolCallingAgent instance.
    # ---------------------------------------------------------------------
    def _build_llm_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]) -> "ToolCallingAgent":
        agent_tools = [
            list_entergy_related_company_names_tool,
            list_supported_fuel_types_tool,
            get_company_capability_for_fuel_tool,
            sum_values_tool,
            calculate_percentage_tool,
        ]
        model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
        return ToolCallingAgent(tools=agent_tools, model=model, max_steps=12, return_full_result=True)

###############################################################################
# 3️⃣  JSON-serialisation helper                                              #
###############################################################################

def _serialise(obj: Any) -> Any:  # noqa: D401
    """Recursively convert *obj* to a JSON-serialisable structure."""

    if obj is None or isinstance(obj, (bool, int, float, str)):
        return obj

    if isinstance(obj, (list, tuple)):
        return [_serialise(i) for i in obj]

    # smol-agents ChatMessage objects expose ``role`` and ``content`` attrs.
    role = getattr(obj, "role", None)
    content = getattr(obj, "content", None)
    if role is not None and content is not None:
        return {"role": role, "content": content}

    if hasattr(obj, "__dict__"):
        return {k: _serialise(v) for k, v in obj.__dict__.items() if not k.startswith("_")}

    return str(obj)

###############################################################################
# 4️⃣  CLI entry-point                                                        #
###############################################################################

def main() -> None:  # noqa: D401
    parser = argparse.ArgumentParser(description="Run the Entergy nuclear-portion agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing reasoning / tool calls")
    parser.add_argument("--model_name", default="offline", help="LLM model ID; use 'offline' for deterministic mode")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider (if applicable)")
    parser.add_argument("--api_base", default=None, help="Custom API base URL (optional)")
    args = parser.parse_args()

    offline_mode = args.model_name.lower() == "offline" or not SMOLAGENTS_AVAILABLE

    # ------------------------------ OFFLINE PATH -------------------------
    if offline_mode:
        answer = _compute_answer_offline().strip()
        Path(args.output).write_text(answer)
        Path(args.output_verbose).write_text(json.dumps({"mode": "offline", "answer": answer}, indent=2))
        return

    # ----------------------------- LLM PATH ------------------------------
    system_prompt = Path(args.system_prompt_file).read_text()
    agent = _build_llm_agent(args.model_name, args.api_key, args.api_base)
    result = agent.run(system_prompt)

    final_answer = str(result.output).strip()
    Path(args.output).write_text(final_answer)

    verbose_payload = {
        "messages": _serialise(result.messages),
        "output": final_answer,
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
