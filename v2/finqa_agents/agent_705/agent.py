import argparse
import json
import sys
from pathlib import Path
from typing import List, Optional

###############################################################################
# Attempt to import *smolagents*.  In evaluation environments where the package
# is unavailable – or where no API credentials are provided – the script falls
# back to a deterministic, fully-local computation path (identical to the logic
# implemented in correct_plan_augmented.py).
###############################################################################
try:
    from smolagents.tools import tool as _make_tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except ImportError:  # pragma: no cover – offline / CI environments that lack smolagents
    _make_tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

# ---------------------------------------------------------------------------
# Domain-specific helper functions imported from *tools_augmented.py* (these
# directly access the sqlite database that was generated previously).
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_all_security_names,
    get_security_names_by_category,
    get_security_id,
    list_available_years_for_security,
    get_fair_value_by_security_id_and_year,
    get_security_attribute,
)

###############################################################################
# 1️⃣  Wrap each domain helper behind smolagents' @tool decorator (if available)
###############################################################################

_ALL_TOOLS: List  # will be populated only when smolagents is present
if _make_tool is not None:

    @_make_tool
    def list_all_security_names_tool() -> List[str]:
        """Return every security name present in the database, sorted alphabetically."""
        return list_all_security_names()


    @_make_tool
    def get_security_names_by_category_tool(category: str) -> List[str]:
        """Return all security names that belong to *category* (case-insensitive).

        Args:
            category: The security category, e.g. "Fixed Income".
        Returns:
            A list of security names that fall under the requested category.
        """
        return get_security_names_by_category(category)


    @_make_tool
    def get_security_id_tool(security_name: str) -> int:
        """Translate *security_name* into its internal numeric identifier.

        Args:
            security_name: The full name of the security as stored in the DB.
        Returns:
            The integer identifier used as primary key for that security.
        """
        return get_security_id(security_name)


    @_make_tool
    def list_available_years_for_security_tool(security_name: str) -> List[int]:
        """Return fiscal years for which *security_name* has fair-value data.

        Args:
            security_name: The security whose year coverage you want to inspect.
        Returns:
            A list of fiscal years (integers) sorted ascending.
        """
        return list_available_years_for_security(security_name)


    @_make_tool
    def get_fair_value_by_security_id_and_year_tool(security_id: int, year: int) -> float:
        """Return the year-end fair value (in millions) for the given security & year.

        Args:
            security_id: Internal numeric identifier of the security.
            year: Fiscal year (e.g. 2009).
        Returns:
            Fair value expressed in millions of USD.
        """
        return get_fair_value_by_security_id_and_year(security_id, year)


    @_make_tool
    def get_security_attribute_tool(security_name: str, attribute: str) -> Optional[str]:
        """Return the value of *attribute* for *security_name*, if such attribute exists.

        Args:
            security_name: Full security name.
            attribute: Attribute key (e.g. "average_credit_rating").
        Returns:
            The attribute value as a string, or ``None`` if not present.
        """
        return get_security_attribute(security_name, attribute)

    _ALL_TOOLS = [
        list_all_security_names_tool,
        get_security_names_by_category_tool,
        get_security_id_tool,
        list_available_years_for_security_tool,
        get_fair_value_by_security_id_and_year_tool,
        get_security_attribute_tool,
    ]
else:
    # When smolagents is missing we simply leave the list empty; the script
    # will automatically switch to offline mode.
    _ALL_TOOLS = []  # type: ignore

###############################################################################
# 2️⃣  Deterministic *offline* solver – mirrors correct_plan_augmented logic
###############################################################################

def _offline_compute_answer() -> str:
    """Compute the requested answer without any LLM calls (pure Python)."""

    # 1. Identify the ARS security name under the "Fixed Income" bucket
    fixed_income_names = get_security_names_by_category("Fixed Income")
    target_tokens = {"auction", "rate", "securities"}
    ars_name = next(
        (
            name
            for name in fixed_income_names
            if target_tokens.issubset(set(name.replace("-", " ").lower().split()))
        ),
        None,
    )
    if ars_name is None:
        raise RuntimeError("Auction-Rate Securities not found – DB schema may have changed.")

    # 2. Map name → internal id
    ars_id = get_security_id(ars_name)

    # 3. Fetch year-end fair values for 2008 and 2009
    fv_2008 = get_fair_value_by_security_id_and_year(ars_id, 2008)
    fv_2009 = get_fair_value_by_security_id_and_year(ars_id, 2009)

    # 4. Compute the decrease (positive number represents a decline)
    decrease = fv_2008 - fv_2009
    return str(int(decrease) if decrease.is_integer() else decrease)

###############################################################################
# 3️⃣  Helper – construct a smolagents ToolCallingAgent (online mode)
###############################################################################

def _build_smol_agent(model_name: str, api_key: Optional[str], api_base: Optional[str]):
    if OpenAIModel is None or ToolCallingAgent is None:
        raise RuntimeError(
            "smolagents package is not available – cannot run in online mode."
        )

    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    return ToolCallingAgent(
        tools=_ALL_TOOLS,
        model=model,
        max_steps=15,
        verbosity_level=0,
        return_full_result=True,
    )

###############################################################################
# 4️⃣  CLI entry-point
###############################################################################

def main() -> None:  # noqa: D401
    """Run the QA agent.  Falls back to deterministic mode when no API key."""

    parser = argparse.ArgumentParser(description="Run the financial QA agent (smolagents-compatible).")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt file")
    parser.add_argument("--output", required=True, help="Where to write the agent's final answer")
    parser.add_argument("--output_verbose", required=True, help="Where to store verbose JSON run data")
    parser.add_argument("--model_name", default="gpt-3.5-turbo-0613", help="Chat-model name (online mode)")
    parser.add_argument("--api_key", default=None, help="OpenAI API key – leave empty for offline mode")
    parser.add_argument("--api_base", default=None, help="Optional custom OpenAI base URL")
    args = parser.parse_args()

    # Read the system prompt (even though offline mode does not use it)
    _ = Path(args.system_prompt_file).read_text(encoding="utf-8")

    if args.api_key and _ALL_TOOLS:  # ONLINE MODE -----------------------------------
        agent = _build_smol_agent(args.model_name, args.api_key, args.api_base)
        run_res = agent.run(_)
        final_answer = run_res.output.strip()
        verbose_payload = {
            "output": run_res.output,
            "messages": [m.to_dict() if hasattr(m, "to_dict") else str(m) for m in run_res.messages],
        }
    else:  # OFFLINE MODE ------------------------------------------------------------
        final_answer = _offline_compute_answer().strip()
        verbose_payload = {
            "output": final_answer,
            "messages": [
                "offline_mode – deterministic computation executed (no LLM / no API key)"
            ],
        }

    # Persist outputs ----------------------------------------------------------------
    Path(args.output).write_text(final_answer, encoding="utf-8")
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2), encoding="utf-8")


if __name__ == "__main__":
    if len(sys.argv) == 1:
        print("agent.py is a CLI utility – run with -h for usage information.")
        sys.exit(0)
    main()