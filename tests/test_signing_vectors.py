"""EIP-712 digests pinned to the server's reference vectors.

Agent-path values are the server's reference vectors (2026-10-23). Typed-path
values were recomputed when ``string upsideChain`` became the first struct
field (2026-11-04); the same encoder reproduces the typed vectors published on
the documentation's Authentication page. All are over the Devnet domain
(chainId 9767, ``upsideChain`` "Testnet"). A mismatch here means the server
would recover a different signer: ``401 SIGNATURE_INVALID``.
"""

import pytest

from upside.utils import constants
from upside.utils.signing import action_hash, eip712_digest

NONCE = 1788825823650
A = "0xabababababababababababababababababababab"
B = "0xCDCDcdcdCDCDcdcdCDCDcdcdCDCDcdcdCDCDcdcd"

VECTORS = [
    ({"type": "registerAccount", "address": A}, "713020d499fe7755dc00168e0afe5c9ae3563b55d5c03c2cbe3985c070385ab4"),
    (
        {"type": "registerAccount", "address": A, "marketDeployerId": 1},
        "7f6f6f4391f24a11ed872108b9a028c7529cb84ad3fe660edd879f58a913b5d9",
    ),
    (
        {"type": "registerAccount", "address": A, "marketDeployerId": 0},
        "42c0a18df6561a03fed5cb12b7a174ec11ae65c88ead4e403d819b93437328c8",
    ),
    (
        {"type": "approveAgent", "agentAddress": B, "agentName": "bot-1", "validUntil": 1788912223650},
        "6ca4f2f931bd630423cf44acdfe3914ce95f3c132a02d0940ecc109970bb03ab",
    ),
    ({"type": "revokeAgent", "agentAddress": B}, "63ef786d0e184224d1cb331530352a8746f2b3aa809cb3b6f1896794a3ca5e4f"),
    (
        {"type": "lockCollateral", "marketDeployerId": 7, "coinId": 3, "amount": "1000000"},
        "61261e8d4f75bcd1176b794b31a367029adcd1fb2418af31b162965bbcb9f228",
    ),
    (
        {"type": "unlockCollateral", "marketDeployerId": 7, "coinId": 3, "amount": "1000000"},
        "916c356a8c44e0d7a8bb505acbd638dbc1ecb2d76d553cfee8c523e960ffabb1",
    ),
    (
        {
            "type": "transferBetweenDeployers",
            "fromMarketDeployerId": 7,
            "toMarketDeployerId": 9,
            "coinId": 3,
            "amount": "1000000",
        },
        "73801181f0fcccef927009631b67530e036876a68d1e4f0c2fc5d6a6745606cc",
    ),
    (
        {"type": "approveAgent", "agentAddress": B, "agentName": 'a"bé', "validUntil": 1},
        "1cecf4e359ac8c28de63bd22c0bb06a81dcd95fe96b17af1c6d977f9ea03662a",
    ),
    (
        {"type": "order", "coin": "BTC", "isBuy": True, "sz": "0.5", "px": "65000"},
        "e6159334f973cacc60e342be396a0377a16d2bb6890464384b4e588ef20941bc",
    ),
    (
        {"type": "submitPrice", "item": [{"coin": "BTC", "px": "65000"}]},
        "22b45bb64b5cfc488c7201549126915ec24eafe62739e86a4667d51d3e28b445",
    ),
]


@pytest.mark.parametrize("action, expected", VECTORS, ids=[f"{a['type']}-{i}" for i, (a, _) in enumerate(VECTORS)])
def test_digest_matches_server_vector(action, expected):
    assert eip712_digest(dict(action), NONCE, chain_id=constants.DEVNET_CHAIN_ID).hex() == expected


def test_typed_uint_given_as_string_is_refused_locally():
    """The server hashes a uint only from a JSON number; a string would never verify."""
    with pytest.raises(TypeError):
        eip712_digest(
            {"type": "registerAccount", "address": A, "marketDeployerId": "1"},
            NONCE,
            chain_id=constants.DEVNET_CHAIN_ID,
        )
    with pytest.raises(TypeError):
        eip712_digest(
            {"type": "lockCollateral", "marketDeployerId": True, "coinId": 3, "amount": "1"},
            NONCE,
            chain_id=constants.DEVNET_CHAIN_ID,
        )


def test_agent_hash_keeps_non_ascii_as_raw_utf8():
    """The server's canonical JSON writes non-ASCII bytes verbatim (no \\u escapes)."""
    from eth_utils import keccak

    action = {"type": "order", "coin": "BTCé", "n": "\t"}
    canonical = '{"coin":"BTCé","n":"\\t","type":"order"}'.encode()
    assert action_hash(action, 1) == keccak(canonical + (1).to_bytes(8, "big"))


# The typed vectors published on the Authentication page (Devnet, nonce 1778572951477).
DOC_NONCE = 1778572951477
DOC_VECTORS = [
    (
        {"type": "registerAccount", "address": "0x19e7e376e7c213b7e7e7e46cc70a5dd086daff2a"},
        "7105311153ce520bb82d8dfbe3e968bc8ce5b1cf5093343bb97525dda8def6fa",
    ),
    (
        {"type": "revokeAgent", "agentAddress": "0x2222222222222222222222222222222222222222"},
        "444f332d7775b8d692413d43f478e91fc6dea794aa380c69e4fe6765c2c70b05",
    ),
    (
        {"type": "lockCollateral", "marketDeployerId": 1, "coinId": 1, "amount": "1000"},
        "11b1ff3f7d36442f1b89f522f5dc782a80c5763356815179cc8d77c0da4571a1",
    ),
]


@pytest.mark.parametrize("action, expected", DOC_VECTORS, ids=[a["type"] for a, _ in DOC_VECTORS])
def test_digest_matches_documented_typed_vector(action, expected):
    assert eip712_digest(dict(action), DOC_NONCE, chain_id=constants.DEVNET_CHAIN_ID).hex() == expected


@pytest.mark.parametrize(
    "chain_id, tag",
    [(constants.MAINNET_CHAIN_ID, "Mainnet"), (constants.DEVNET_CHAIN_ID, "Testnet"), (424242, "Testnet")],
)
def test_typed_action_gets_upside_chain_for_its_network(chain_id, tag):
    action = {"type": "revokeAgent", "agentAddress": A}
    eip712_digest(action, NONCE, chain_id=chain_id)
    assert action["upsideChain"] == tag


def test_explicit_upside_chain_is_kept_and_signed():
    pinned = {"type": "revokeAgent", "agentAddress": A, "upsideChain": "Testnet"}
    injected = {"type": "revokeAgent", "agentAddress": A}
    on_mainnet = eip712_digest(dict(pinned), NONCE, chain_id=constants.MAINNET_CHAIN_ID)
    assert pinned["upsideChain"] == "Testnet"
    assert on_mainnet != eip712_digest(injected, NONCE, chain_id=constants.MAINNET_CHAIN_ID)


def test_agent_path_action_gets_no_upside_chain():
    action = {"type": "cancelAll", "a": 1}
    eip712_digest(action, NONCE, chain_id=constants.MAINNET_CHAIN_ID)
    assert "upsideChain" not in action
