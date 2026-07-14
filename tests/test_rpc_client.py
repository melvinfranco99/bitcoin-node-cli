import requests

import pytest

from bitcoin_node_cli.config import ConfigError, NodeConfig
from bitcoin_node_cli.rpc_client import BitcoinRPC, BitcoinRPCConnectionError, BitcoinRPCError


def _config(**overrides) -> NodeConfig:
    defaults = dict(host="127.0.0.1", port=18443, user="user", password="pass", chain="regtest")
    defaults.update(overrides)
    return NodeConfig(**defaults)


class _FakeResponse:
    def __init__(self, json_data=None, status_code=200):
        self._json_data = json_data
        self.status_code = status_code

    def json(self):
        return self._json_data


def test_call_returns_result_on_success(monkeypatch):
    rpc = BitcoinRPC(_config())

    def fake_post(url, json, auth, timeout):
        assert url == "http://127.0.0.1:18443/"
        assert json["method"] == "getblockcount"
        return _FakeResponse({"result": 800000, "error": None, "id": json["id"]})

    monkeypatch.setattr(rpc._session, "post", fake_post)
    assert rpc.call("getblockcount") == 800000


def test_wallet_scoped_client_targets_wallet_endpoint(monkeypatch):
    rpc = BitcoinRPC(_config(), wallet="mywallet")

    def fake_post(url, json, auth, timeout):
        assert url == "http://127.0.0.1:18443/wallet/mywallet"
        return _FakeResponse({"result": 1.5, "error": None, "id": json["id"]})

    monkeypatch.setattr(rpc._session, "post", fake_post)
    assert rpc.call("getbalance") == 1.5


def test_rpc_error_is_raised_with_code_and_message(monkeypatch):
    rpc = BitcoinRPC(_config())

    def fake_post(url, json, auth, timeout):
        return _FakeResponse({"result": None, "error": {"code": -18, "message": "Wallet not found"}, "id": json["id"]})

    monkeypatch.setattr(rpc._session, "post", fake_post)
    with pytest.raises(BitcoinRPCError) as exc_info:
        rpc.call("getwalletinfo")
    assert exc_info.value.code == -18
    assert "Wallet not found" in str(exc_info.value)


def test_connection_error_is_wrapped(monkeypatch):
    rpc = BitcoinRPC(_config())

    def fake_post(*args, **kwargs):
        raise requests.exceptions.ConnectionError("refused")

    monkeypatch.setattr(rpc._session, "post", fake_post)
    with pytest.raises(BitcoinRPCConnectionError):
        rpc.call("getblockcount")


def test_timeout_is_wrapped(monkeypatch):
    rpc = BitcoinRPC(_config())

    def fake_post(*args, **kwargs):
        raise requests.exceptions.Timeout("slow")

    monkeypatch.setattr(rpc._session, "post", fake_post)
    with pytest.raises(BitcoinRPCConnectionError):
        rpc.call("getblockcount")


def test_http_401_is_reported_as_auth_failure(monkeypatch):
    rpc = BitcoinRPC(_config())

    def fake_post(*args, **kwargs):
        return _FakeResponse(status_code=401)

    monkeypatch.setattr(rpc._session, "post", fake_post)
    with pytest.raises(BitcoinRPCConnectionError, match="Authentication"):
        rpc.call("getblockcount")


def test_cookie_auth_is_used_when_no_password(tmp_path):
    cookie_file = tmp_path / ".cookie"
    cookie_file.write_text("__cookie__:secrettoken")
    cfg = _config(user=None, password=None, cookie_file=str(cookie_file))
    rpc = BitcoinRPC(cfg)
    assert rpc._auth == ("__cookie__", "secrettoken")


def test_missing_credentials_raises_config_error():
    cfg = _config(user=None, password=None, cookie_file=None)
    with pytest.raises(ConfigError):
        BitcoinRPC(cfg)
