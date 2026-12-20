"""The ``/exchange`` actions this SDK can emit, found by driving every public ``Exchange`` method.

Shared by the parity test and by the tooling that generates ``tests/data/server_signing.json``,
so both agree on what "an action the SDK sends" is. Needs only the SDK itself (no pytest).
"""

import ast
import copy
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional, Set

from upside import Exchange
from upside.utils import constants, signing

EXCHANGE_SOURCE = Path(signing.__file__).resolve().parent.parent / "exchange.py"

PRIVATE_KEY = "0x" + "01" * 32
AGENT_ADDRESS = "0x" + "cd" * 20
ORDER = {"asset": 1, "is_buy": True, "size": "1", "price": "50", "reduce_only": False, "is_market": False}

# One or more calls per public ``Exchange`` method. A new public method fails the
# parity test until it is listed here.
EXCHANGE_CALLS: Dict[str, List[Callable[[Exchange], Any]]] = {
    "register_account": [
        lambda ex: ex.register_account(invite_code="A3K9Q2"),
        lambda ex: ex.register_account(invite_code="A3K9Q2", market_deployer_id=1),
        lambda ex: ex.register_account(invite_code="A3K9Q2", market_deployer_id=0),
    ],
    "enroll_user_to_market_deployer": [lambda ex: ex.enroll_user_to_market_deployer(2)],
    "approve_agent": [
        lambda ex: ex.approve_agent(agent_address=AGENT_ADDRESS, agent_name="bot1", valid_until=1),
        lambda ex: ex.approve_agent(),
    ],
    "revoke_agent": [lambda ex: ex.revoke_agent(AGENT_ADDRESS)],
    "order": [
        lambda ex: ex.order(asset=1, is_buy=True, size="10", price="50", cloid=7),
        lambda ex: ex.order(
            asset=1,
            is_buy=True,
            size="1",
            price="50",
            tp_price="60",
            tp_limit_price="60",
            tp_order_type=1,
            sl_price="40",
            sl_limit_price="40",
            sl_order_type=2,
        ),
    ],
    "trigger_order": [
        lambda ex: ex.trigger_order(asset=1, is_buy=False, size="1", price="49", trigger_px="50", tpsl="sl")
    ],
    "market_order": [lambda ex: ex.market_order(asset=1, is_buy=True, size="10", price="55")],
    "bulk_orders": [lambda ex: ex.bulk_orders([dict(ORDER), dict(ORDER, is_buy=False)], sync=True)],  # type: ignore
    "cancel": [lambda ex: ex.cancel(asset=1, oid=3, sync=False)],
    "bulk_cancel": [lambda ex: ex.bulk_cancel([{"asset": 1, "oid": 3}, {"asset": 2, "oid": "4"}])],
    "cancel_by_cloid": [lambda ex: ex.cancel_by_cloid(asset=1, cloid=123)],
    "bulk_cancel_by_cloid": [lambda ex: ex.bulk_cancel_by_cloid([{"asset": 1, "cloid": "123"}])],
    "cancel_all": [lambda ex: ex.cancel_all(asset=1)],
    "modify": [lambda ex: ex.modify(asset=1, oid=12345, price="150")],
    "update_leverage": [lambda ex: ex.update_leverage(asset=1, leverage=20)],
    "update_margin_mode": [lambda ex: ex.update_margin_mode(asset=1, is_cross=False)],
    "update_isolated_margin": [lambda ex: ex.update_isolated_margin(asset=1, ntli=5000)],
    "update_slippage_setting": [lambda ex: ex.update_slippage_setting(market_deployer_id=1, market_slippage_bps=500)],
    "set_margin_share_type": [lambda ex: ex.set_margin_share_type(1)],
    "tp_sl": [lambda ex: ex.tp_sl(asset=1, tp_price="90000", tp_limit_price="90000", tp_order_type=1)],
    "cancel_tp_sl": [lambda ex: ex.cancel_tp_sl(asset=1)],
    "cancel_conditional": [lambda ex: ex.cancel_conditional(oid=734796988633055604)],
    "lock_collateral": [lambda ex: ex.lock_collateral(1, 1, "1000")],
    "unlock_collateral": [lambda ex: ex.unlock_collateral(1, 1, "1000")],
    "transfer_between_deployers": [lambda ex: ex.transfer_between_deployers(1, 2, 1, "1000")],
    "transfer_md_to_share_group": [lambda ex: ex.transfer_md_to_share_group(1, 3, 1, "1000")],
    "transfer_share_group_to_md": [lambda ex: ex.transfer_share_group_to_md(3, 1, 1, "1000")],
    "lock_into_share_group": [lambda ex: ex.lock_into_share_group(3, 1, "1000")],
    "unlock_from_share_group": [lambda ex: ex.unlock_from_share_group(3, 1, "1000")],
}


class _Response:
    status_code = 200
    ok = True
    text = '{"status": "ok", "response": {"data": {}}}'

    def json(self) -> Any:
        return {"status": "ok", "response": {"data": {}}}


class RecordingSession:
    """Stands in for ``requests.Session``: records every POST, answers ``ok``."""

    def __init__(self) -> None:
        self.headers: Dict[str, str] = {}
        self.requests: List[Dict[str, Any]] = []

    def post(self, url: str, json: Optional[Any] = None, timeout: Optional[Any] = None) -> _Response:  # noqa: A002
        self.requests.append({"url": url, "json": json, "timeout": timeout})
        return _Response()

    def close(self) -> None:  # pragma: no cover
        pass


def public_exchange_methods() -> Set[str]:
    return {name for name, value in vars(Exchange).items() if callable(value) and not name.startswith("_")}


def sent_actions(base_url: str = constants.DEVNET_API_URL) -> List[Dict[str, Any]]:
    """Drive every listed ``Exchange`` call and return the actions put on the wire."""
    actions: List[Dict[str, Any]] = []
    for calls in EXCHANGE_CALLS.values():
        for call in calls:
            ex = Exchange(PRIVATE_KEY, base_url=base_url)
            session = RecordingSession()
            ex.session = session  # type: ignore[assignment]
            call(ex)
            actions.extend(copy.deepcopy(r["json"]["action"]) for r in session.requests)
    return actions


def literal_action_types(source: Optional[str] = None) -> Set[str]:
    """``"type": "<literal>"`` entries of dict displays in ``exchange.py`` (catches unexercised branches)."""
    if source is None:
        source = EXCHANGE_SOURCE.read_text(encoding="utf-8")
    found: Set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                if (
                    isinstance(key, ast.Constant)
                    and key.value == "type"
                    and isinstance(value, ast.Constant)
                    and isinstance(value.value, str)
                ):
                    found.add(value.value)
    return found


def sdk_action_types() -> Set[str]:
    """Every action type the SDK can emit: exercised on both networks, plus literals and typed tables."""
    sent = {a["type"] for url in (constants.DEVNET_API_URL, constants.MAINNET_API_URL) for a in sent_actions(url)}
    return sent | literal_action_types() | set(signing._TYPED) | set(signing._TYPED_WITH_FIELD)


def sdk_structs(action_type: str) -> Set[str]:
    """Every struct string the SDK may sign ``action_type`` with."""
    structs = {signing._TYPED[action_type]} if action_type in signing._TYPED else set()
    structs.update(signing._TYPED_WITH_FIELD.get(action_type, {}).values())
    return structs
