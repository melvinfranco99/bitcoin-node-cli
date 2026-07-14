"""Resolves how to reach a Bitcoin Core node: host, port, and RPC auth.

Precedence (highest first): explicit CLI flags > environment variables >
autodetected ``bitcoin.conf`` / cookie file in the standard datadir for the
current OS and network.
"""

from __future__ import annotations

import os
import platform
from dataclasses import dataclass
from pathlib import Path
from typing import Optional

DEFAULT_PORTS = {
    "main": 8332,
    "test": 18332,
    "regtest": 18443,
    "signet": 38332,
}

# Subdirectory of the datadir used for non-mainnet networks.
NETWORK_SUBDIR = {
    "main": "",
    "test": "testnet3",
    "regtest": "regtest",
    "signet": "signet",
}

CHAIN_ALIASES = {
    "mainnet": "main",
    "main": "main",
    "testnet": "test",
    "test": "test",
    "regtest": "regtest",
    "signet": "signet",
}


class ConfigError(RuntimeError):
    """Raised when the node's RPC endpoint or credentials cannot be resolved."""


@dataclass
class NodeConfig:
    host: str = "127.0.0.1"
    port: Optional[int] = None
    user: Optional[str] = None
    password: Optional[str] = None
    cookie_file: Optional[str] = None
    chain: str = "main"
    wallet: Optional[str] = None
    timeout: float = 30.0

    def resolved_port(self) -> int:
        return self.port or DEFAULT_PORTS[self.chain]

    def has_auth(self) -> bool:
        return bool(self.password) or bool(self.cookie_file)


def default_datadir() -> Path:
    """Return Bitcoin Core's default datadir for the current OS."""
    system = platform.system()
    if system == "Windows":
        base = os.environ.get("APPDATA")
        if not base:
            base = str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "Bitcoin"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Bitcoin"
    # Linux and other POSIX systems.
    return Path.home() / ".bitcoin"


def _network_datadir(datadir: Path, chain: str) -> Path:
    sub = NETWORK_SUBDIR.get(chain, "")
    return datadir / sub if sub else datadir


def _parse_conf(path: Path) -> dict:
    """Parse a bitcoin.conf file into {"": {top-level}, "main": {...}, "test": {...}, ...}."""
    sections: dict = {"": {}}
    current = ""
    if not path.is_file():
        return sections
    for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip().lower()
            sections.setdefault(current, {})
            continue
        if "=" not in line:
            continue
        key, _, value = line.partition("=")
        sections.setdefault(current, {})[key.strip()] = value.strip()
    return sections


def _lookup(sections: dict, chain: str, key: str) -> Optional[str]:
    """Network-specific values (inside [main]/[test]/[regtest]/[signet]) win over top-level ones."""
    section_name = "test" if chain == "test" else chain
    if section_name in sections and key in sections[section_name]:
        return sections[section_name][key]
    if key in sections.get("", {}):
        return sections[""][key]
    return None


def load_config(
    *,
    host: Optional[str] = None,
    port: Optional[int] = None,
    user: Optional[str] = None,
    password: Optional[str] = None,
    cookie_file: Optional[str] = None,
    chain: Optional[str] = None,
    datadir: Optional[str] = None,
    wallet: Optional[str] = None,
) -> NodeConfig:
    """Build a NodeConfig from explicit args, environment variables, and bitcoin.conf."""

    env = os.environ
    chain_raw = chain or env.get("BITCOIN_CHAIN") or "main"
    resolved_chain = CHAIN_ALIASES.get(chain_raw.lower())
    if resolved_chain is None:
        raise ConfigError(
            f"Unknown chain '{chain_raw}'. Expected one of: main, test/testnet, regtest, signet."
        )

    base_datadir = Path(datadir).expanduser() if datadir else (
        Path(env["BITCOIN_DATADIR"]).expanduser() if env.get("BITCOIN_DATADIR") else default_datadir()
    )
    conf_path = base_datadir / "bitcoin.conf"
    sections = _parse_conf(conf_path)

    resolved_host = (
        host
        or env.get("BITCOIN_RPC_HOST")
        or _lookup(sections, resolved_chain, "rpcconnect")
        or "127.0.0.1"
    )

    port_str = port or env.get("BITCOIN_RPC_PORT") or _lookup(sections, resolved_chain, "rpcport")
    resolved_port = int(port_str) if port_str else None

    resolved_user = user or env.get("BITCOIN_RPC_USER") or _lookup(sections, resolved_chain, "rpcuser")
    resolved_password = (
        password or env.get("BITCOIN_RPC_PASSWORD") or _lookup(sections, resolved_chain, "rpcpassword")
    )

    resolved_cookie = cookie_file or env.get("BITCOIN_RPC_COOKIE_FILE")
    if not resolved_cookie and not resolved_password:
        conf_cookie_dir = _lookup(sections, resolved_chain, "rpccookiefile")
        network_dir = _network_datadir(base_datadir, resolved_chain)
        candidate = Path(conf_cookie_dir) if conf_cookie_dir else network_dir / ".cookie"
        if candidate.is_file():
            resolved_cookie = str(candidate)

    resolved_wallet = wallet or env.get("BITCOIN_RPC_WALLET") or None

    cfg = NodeConfig(
        host=resolved_host,
        port=resolved_port,
        user=resolved_user,
        password=resolved_password,
        cookie_file=resolved_cookie,
        chain=resolved_chain,
        wallet=resolved_wallet,
    )
    return cfg


def read_cookie_auth(cookie_file: str) -> tuple[str, str]:
    """Read a Bitcoin Core .cookie file, returning (user, password)."""
    content = Path(cookie_file).read_text(encoding="utf-8").strip()
    if ":" not in content:
        raise ConfigError(f"Malformed cookie file: {cookie_file}")
    user, _, password = content.partition(":")
    return user, password
