"""Minimal JSON-RPC 2.0 client for Bitcoin Core's `bitcoind`/`bitcoin-qt` RPC server."""

from __future__ import annotations

import itertools
from typing import Any, Optional

import requests

from .config import ConfigError, NodeConfig, read_cookie_auth


class BitcoinRPCError(Exception):
    """Raised when the node itself returns a JSON-RPC error (bad params, wallet locked, etc.)."""

    def __init__(self, code: int, message: str):
        self.code = code
        self.message = message
        super().__init__(f"RPC error {code}: {message}")


class BitcoinRPCConnectionError(Exception):
    """Raised when the node cannot be reached at all (not running, wrong host/port, auth)."""


class BitcoinRPC:
    """A JSON-RPC client bound to one node and (optionally) one loaded wallet."""

    _id_counter = itertools.count(1)

    def __init__(self, config: NodeConfig, wallet: Optional[str] = None):
        self.config = config
        self.wallet = wallet if wallet is not None else config.wallet
        self._session = requests.Session()
        self._auth = self._resolve_auth()
        self._url = self._build_url()

    def _resolve_auth(self) -> tuple[str, str]:
        cfg = self.config
        if cfg.password:
            return cfg.user or "__cookie__", cfg.password
        if cfg.cookie_file:
            try:
                return read_cookie_auth(cfg.cookie_file)
            except OSError as exc:
                raise ConfigError(
                    f"Could not read cookie file '{cfg.cookie_file}': {exc}. "
                    "Is bitcoind running with the expected datadir/chain?"
                ) from exc
        raise ConfigError(
            "No RPC credentials found. Start bitcoind (cookie auth is used automatically), "
            "or pass --rpcuser/--rpcpassword, or set rpcuser/rpcpassword in bitcoin.conf."
        )

    def _build_url(self) -> str:
        cfg = self.config
        url = f"http://{cfg.host}:{cfg.resolved_port()}/"
        if self.wallet:
            url += f"wallet/{self.wallet}"
        return url

    def for_wallet(self, wallet_name: str) -> "BitcoinRPC":
        """Return a new client scoped to a specific wallet's RPC endpoint."""
        return BitcoinRPC(self.config, wallet=wallet_name)

    def call(self, method: str, *params: Any) -> Any:
        payload = {
            "jsonrpc": "1.0",
            "id": next(self._id_counter),
            "method": method,
            "params": list(params),
        }
        try:
            response = self._session.post(
                self._url,
                json=payload,
                auth=self._auth,
                timeout=self.config.timeout,
            )
        except requests.exceptions.ConnectionError as exc:
            raise BitcoinRPCConnectionError(
                f"Could not connect to bitcoind at {self.config.host}:{self.config.resolved_port()}. "
                "Is the node running and is the RPC port correct?"
            ) from exc
        except requests.exceptions.Timeout as exc:
            raise BitcoinRPCConnectionError(
                f"Timed out waiting for a response from bitcoind ({self.config.timeout}s)."
            ) from exc

        if response.status_code == 401:
            raise BitcoinRPCConnectionError(
                "Authentication rejected by the node (401). Check rpcuser/rpcpassword or the cookie file."
            )
        if response.status_code == 403:
            raise BitcoinRPCConnectionError(
                "Connection refused by the node's RPC allowlist (403). Check rpcallowip settings."
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise BitcoinRPCConnectionError(
                f"Node returned a non-JSON response (HTTP {response.status_code})."
            ) from exc

        error = data.get("error")
        if error:
            raise BitcoinRPCError(error.get("code", -1), error.get("message", "unknown error"))
        return data.get("result")

    def __call__(self, method: str, *params: Any) -> Any:
        return self.call(method, *params)
