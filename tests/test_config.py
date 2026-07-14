import pytest

from bitcoin_node_cli.config import ConfigError, DEFAULT_PORTS, load_config


def test_explicit_args_take_precedence_over_everything(tmp_path, monkeypatch):
    monkeypatch.setenv("BITCOIN_RPC_HOST", "env-host")
    monkeypatch.setenv("BITCOIN_RPC_PORT", "1111")
    cfg = load_config(host="explicit-host", port=2222, datadir=str(tmp_path))
    assert cfg.host == "explicit-host"
    assert cfg.port == 2222


def test_env_vars_take_precedence_over_bitcoin_conf(tmp_path, monkeypatch):
    (tmp_path / "bitcoin.conf").write_text("rpcuser=confuser\nrpcpassword=confpass\n")
    monkeypatch.setenv("BITCOIN_RPC_USER", "envuser")
    monkeypatch.delenv("BITCOIN_RPC_PASSWORD", raising=False)
    cfg = load_config(datadir=str(tmp_path))
    assert cfg.user == "envuser"
    assert cfg.password == "confpass"


def test_reads_rpcuser_and_password_from_bitcoin_conf(tmp_path):
    (tmp_path / "bitcoin.conf").write_text("rpcuser=alice\nrpcpassword=secret\nrpcport=9999\n")
    cfg = load_config(datadir=str(tmp_path))
    assert cfg.user == "alice"
    assert cfg.password == "secret"
    assert cfg.port == 9999


def test_network_specific_section_overrides_top_level(tmp_path):
    (tmp_path / "bitcoin.conf").write_text(
        "rpcuser=mainuser\n[test]\nrpcuser=testuser\n"
    )
    cfg = load_config(datadir=str(tmp_path), chain="test")
    assert cfg.user == "testuser"

    cfg_main = load_config(datadir=str(tmp_path), chain="main")
    assert cfg_main.user == "mainuser"


def test_cookie_file_autodetected_when_no_password(tmp_path):
    (tmp_path / "regtest").mkdir()
    cookie = tmp_path / "regtest" / ".cookie"
    cookie.write_text("__cookie__:abc123")
    cfg = load_config(datadir=str(tmp_path), chain="regtest")
    assert cfg.cookie_file == str(cookie)
    assert cfg.has_auth()


def test_explicit_password_wins_over_cookie_autodetect(tmp_path):
    (tmp_path / "regtest").mkdir()
    (tmp_path / "regtest" / ".cookie").write_text("__cookie__:abc123")
    cfg = load_config(datadir=str(tmp_path), chain="regtest", password="explicit-pass")
    assert cfg.cookie_file is None
    assert cfg.password == "explicit-pass"


def test_unknown_chain_raises_config_error(tmp_path):
    with pytest.raises(ConfigError):
        load_config(datadir=str(tmp_path), chain="not-a-real-chain")


@pytest.mark.parametrize(
    "chain,expected_port",
    [("main", 8332), ("test", 18332), ("regtest", 18443), ("signet", 38332)],
)
def test_default_ports_per_chain(tmp_path, chain, expected_port):
    cfg = load_config(datadir=str(tmp_path), chain=chain)
    assert cfg.resolved_port() == expected_port
    assert DEFAULT_PORTS[chain] == expected_port


def test_chain_aliases_are_normalized(tmp_path):
    assert load_config(datadir=str(tmp_path), chain="mainnet").chain == "main"
    assert load_config(datadir=str(tmp_path), chain="testnet").chain == "test"
