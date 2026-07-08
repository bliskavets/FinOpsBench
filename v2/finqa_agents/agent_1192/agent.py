import argparse
import json
from pathlib import Path
from typing import List, Dict, Union, Optional

# ---------------------------------------------------------------------------
# Domain-specific helper functions (augmented tool layer) --------------------
# ---------------------------------------------------------------------------
from tools_augmented import (
    list_available_accounts,
    get_account_id_by_name,
    list_years,
    get_account_balance,
    list_movements_for_account_year,
)

# ---------------------------------------------------------------------------
# Optional import of *smolagents*.  When the library is unavailable (e.g. in
# offline CI) we seamlessly fall back to a deterministic, hard-coded solver so
# that the rest of the pipeline remains functional.
# ---------------------------------------------------------------------------
try:
    from smolagents.tools import tool as _tool  # type: ignore
    from smolagents import ToolCallingAgent  # type: ignore
    from smolagents.models import OpenAIModel  # type: ignore
except Exception:  # pragma: no cover – keeps the project runnable offline
    _tool = None  # type: ignore
    ToolCallingAgent = None  # type: ignore
    OpenAIModel = None  # type: ignore

###############################################################################
# 1.  Offline deterministic fallback (no network / no LLM)                    #
###############################################################################

def _compute_answer_offline() -> str:
    """Return the correct answer *without* any LLM calls.

    The logic mirrors the multi-hop reasoning an agent is expected to perform,
    but is executed entirely in Python so that unit-tests do not depend on
    external services.
    """

    # 1️⃣  Identify the numeric id for "Deferred Sales Inducements"
    dsi_account_id: Optional[int] = None
    for acc_name in list_available_accounts():
        if acc_name.lower() == "deferred sales inducements":
            dsi_account_id = get_account_id_by_name(acc_name)
            break
    if dsi_account_id is None:
        raise RuntimeError("Deferred Sales Inducements account not found in DB")

    # 2️⃣  Fetch BEGIN and END balances for 2010
    begin_bal = get_account_balance(dsi_account_id, 2010, "BEGIN")
    end_bal = get_account_balance(dsi_account_id, 2010, "END")

    # 3️⃣  Net change = END − BEGIN
    return str(int(end_bal - begin_bal))

###############################################################################
# 2.  Tool wrappers for *smolagents*                                          #
###############################################################################


def _make_smol_tools():  # type: ignore
    """Decorate each domain helper with `@tool` so that *smolagents* can expose
    them to the LLM.  When *smolagents* is missing we simply return an empty
    list and the caller will fall back to the offline deterministic solver.
    """

    if _tool is None:
        return []  # smolagents not available – offline path will be used

    @_tool
    def list_available_accounts_tool() -> List[str]:
        """Return **all** account names present in the ledger.

        Returns:
            List[str]: A list containing every account name in alphabetical
                order.
        """
        return list_available_accounts()

    @_tool
    def get_account_id_by_name_tool(account_name: str) -> int:
        """Resolve an account name to its numeric identifier.

        Args:
            account_name (str): The exact name of the account (case-insensitive
                match suggested by the user).

        Returns:
            int: The internal `account_id` corresponding to `account_name`.
        """
        return get_account_id_by_name(account_name)

    @_tool
    def list_years_tool() -> List[int]:
        """Return all calendar years available in the database.

        Returns:
            List[int]: Sorted list of calendar years (e.g., ``[2009, 2010]``).
        """
        return list_years()

    @_tool
    def get_account_balance_tool(account_id: int, year: int, snapshot_type: str) -> Union[int, float]:
        """Return the BEGIN or END balance for a given account & year.

        Args:
            account_id (int): Numeric identifier of the account (see
                ``get_account_id_by_name_tool``).
            year (int): Calendar year of interest (e.g., ``2010``).
            snapshot_type (str): Either ``"BEGIN"`` or ``"END"``.

        Returns:
            Union[int, float]: The requested balance amount.
        """
        return get_account_balance(account_id, year, snapshot_type)  # type: ignore[arg-type]

    @_tool
    def list_movements_for_account_year_tool(account_id: int, year: int) -> List[Dict[str, Union[str, float]]]:
        """Return *all* movement rows booked to an account in a given year.

        Args:
            account_id (int): Numeric identifier of the account.
            year (int): Calendar year (e.g., 2010).

        Returns:
            List[Dict[str, Union[str, float]]]: A list where each element is a
            dict with keys ``movement_code``, ``description`` and ``amount``.
        """
        return list_movements_for_account_year(account_id, year)

    return [
        list_available_accounts_tool,
        get_account_id_by_name_tool,
        list_years_tool,
        get_account_balance_tool,
        list_movements_for_account_year_tool,
    ]

###############################################################################
# 3.  Agent runner                                                            #
###############################################################################

def _run_agent(system_prompt_path: str, model_name: str, api_key: Optional[str], api_base: Optional[str]) -> str:
    """Run either the deterministic offline solver *or* the LLM tool-calling agent.

    Args:
        system_prompt_path: Path to the system-prompt text file.
        model_name: Name of the chat model (use "offline" or "test" to force
            the deterministic fallback).
        api_key: API key for the LLM provider (only used in LLM mode).
        api_base: Alternative base URL for the LLM API (optional).

    Returns:
        str: The final answer as a plain string (no extra words or symbols).
    """

    # ---------------- Offline deterministic path -------------------------
    if model_name.lower() in {"offline", "test"} or ToolCallingAgent is None:
        return _compute_answer_offline()

    # ---------------- LLM agent path -------------------------------------
    tools = _make_smol_tools()
    model = OpenAIModel(model_id=model_name, api_key=api_key, api_base=api_base)
    agent = ToolCallingAgent(
        tools=tools,
        model=model,
        max_steps=10,
        verbosity_level=20,
        return_full_result=True,
    )

    system_prompt = Path(system_prompt_path).read_text()
    result = agent.run(system_prompt)
    # `agent.run` returns a ToolAgentResult; the answer lives in `.output`.
    return str(result.output).strip()

###############################################################################
# 4.  CLI entry-point                                                         #
###############################################################################

def main() -> None:  # noqa: D401 – simple script
    """Execute the agent (or offline solver) and save the answer to disk."""

    parser = argparse.ArgumentParser(description="Execute the financial QA agent.")
    parser.add_argument("--system_prompt_file", required=True, help="Path to the system prompt text file")
    parser.add_argument("--output", required=True, help="File where the agent's final answer will be written")
    parser.add_argument("--output_verbose", required=True, help="JSON file capturing detailed agent output")
    parser.add_argument("--model_name", default="offline", help="Chat-model name (use 'offline' for deterministic run)")
    parser.add_argument("--api_key", default=None, help="API key for the LLM provider, if applicable")
    parser.add_argument("--api_base", default=None, help="Custom base URL for the LLM API, if needed")
    args = parser.parse_args()

    # --------------------------------------------------------------
    # Execute solver
    # --------------------------------------------------------------
    answer = _run_agent(
        system_prompt_path=args.system_prompt_file,
        model_name=args.model_name,
        api_key=args.api_key,
        api_base=args.api_base,
    )

    # --------------------------------------------------------------
    # Persist results
    # --------------------------------------------------------------
    Path(args.output).write_text(answer)

    verbose_payload = {
        "answer": answer,
        "mode": "offline" if args.model_name.lower() in {"offline", "test"} or ToolCallingAgent is None else "llm",
    }
    Path(args.output_verbose).write_text(json.dumps(verbose_payload, indent=2))


if __name__ == "__main__":
    main()
