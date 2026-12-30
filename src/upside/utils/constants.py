"""Environment URLs and protocol constants for the UpsideMAX API.

Contract IDs, coin IDs, price/quantity scales, and tick/step sizes are **not**
constants — they are server-assigned and differ per environment. Always read
them from ``Info.configs()`` rather than hardcoding.
"""

# REST + WebSocket base URLs. A base URL is the scheme + host only; the SDK
# appends ``/info``, ``/exchange`` for REST and derives the ``/ws`` path. Mainnet
# is the default.
DEVNET_API_URL = "https://api-dev.upsidemax.xyz"
MAINNET_API_URL = "https://api.upsidemax.xyz"

# EIP-712 signing domain (see https://docs.upsidemax.xyz/guide/authentication).
# The chain id differs per environment and is part of every signature.
DEVNET_CHAIN_ID = 9767
MAINNET_CHAIN_ID = 9788
# Chain id that ``Exchange`` signs with for each known base URL; any other URL
# falls back to the Mainnet id unless ``chain_id`` is passed.
CHAIN_IDS = {
    DEVNET_API_URL: DEVNET_CHAIN_ID,
    MAINNET_API_URL: MAINNET_CHAIN_ID,
    "https://dev.upsidemax.xyz": DEVNET_CHAIN_ID,
    "https://upsidemax.xyz": MAINNET_CHAIN_ID,
}

# Web-app hosts that earlier releases used as base URLs, and the API host each
# one is rewritten to. Requests to a web-app host are treated as browser traffic.
WEB_APP_API_HOSTS = {"upsidemax.xyz": "api.upsidemax.xyz", "dev.upsidemax.xyz": "api-dev.upsidemax.xyz"}

# Network tag carried by every typed action (first struct field and in the
# action JSON): "Mainnet" on chain id 9788, "Testnet" on any other chain.
# A value that does not match the network is rejected with 400.
UPSIDE_CHAIN_MAINNET = "Mainnet"
UPSIDE_CHAIN_TESTNET = "Testnet"


def upside_chain_for(chain_id: int) -> str:
    """The ``upsideChain`` value the server expects on ``chain_id``."""
    return UPSIDE_CHAIN_MAINNET if chain_id == MAINNET_CHAIN_ID else UPSIDE_CHAIN_TESTNET


# Default environment: used when no ``base_url`` / ``chain_id`` is given.
DEFAULT_API_URL = MAINNET_API_URL
CHAIN_ID = MAINNET_CHAIN_ID
DOMAIN_NAME = "Exchange"
DOMAIN_VERSION = "1"
VERIFYING_CONTRACT = "0x0000000000000000000000000000000000000000"
# Source string folded into the Agent-path struct.
AGENT_SOURCE = "b"

# Batch limits enforced by the gateway.
MAX_ORDERS_PER_REQUEST = 10
MAX_CANCELS_PER_REQUEST = 10

# Max orders in one userOrders / ordersByIds / ordersByCloids answer (and the
# openOrders snapshot). Past it the list is cut and ``truncated`` is true.
MAX_ORDERS_PER_QUERY = 850

# Max ids in one ordersByIds / ordersByCloids request; more is a 400.
MAX_QUERY_IDS = 256

# Max rows per page for the history queries (userFills / orderHistory /
# userFundingFlows); also their default. Asking for more is a 400.
MAX_HISTORY_LIMIT = 1000

# Trigger price feed for conditional orders and TP/SL. Only these two are
# accepted -- LAST (2) is rejected with "invalid tp/sl trigger type".
TRIGGER_TYPE_MARK = 0
TRIGGER_TYPE_ORACLE = 1

# Order type placed once a TP/SL leg triggers (tpOrderType / slOrderType).
# Required whenever the matching trigger price is set.
TPSL_ORDER_TYPE_LIMIT = 1
TPSL_ORDER_TYPE_MARKET = 2

# Direction of a trigger order / TP-SL leg (t.trigger.tpsl).
TPSL_TAKE_PROFIT = "tp"
TPSL_STOP_LOSS = "sl"

# Account margin sharing mode (setMarginShareType).
MARGIN_SHARE_UNIFIED = 0
MARGIN_SHARE_PORTFOLIO = 1

# Market-order slippage cap (updateSlippageSetting), scaled by 1e4. The
# server defaults to 1000 (10%) and accepts (0, 10000].
DEFAULT_MARKET_SLIPPAGE_BPS = 1000
MAX_MARKET_SLIPPAGE_BPS = 10000

# Candle intervals accepted by ``candleSnapshot`` and the ``candle`` WS channel.
INTERVALS = (
    "1m",
    "3m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "8h",
    "12h",
    "1d",
    "3d",
    "1w",
    "1M",
)

# Time-in-force values accepted by the ``order`` action.
TIF_GTC = "Gtc"
TIF_IOC = "Ioc"
TIF_ALO = "Alo"
TIF_FOK = "Fok"
TIFS = (TIF_GTC, TIF_IOC, TIF_ALO, TIF_FOK)

# Envelope ``sync`` flag: only these actions accept it. Every other action is
# always answered synchronously and rejects the flag (400 SYNC_NOT_APPLICABLE).
SYNC_ACTIONS = ("order", "cancel", "cancelByCloid", "cancelAll", "modify")
