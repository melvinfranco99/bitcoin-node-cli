"""Shared application context and error handling for all command modules."""

from __future__ import annotations

import functools
from dataclasses import dataclass
from typing import Optional

import typer

from .config import ConfigError, NodeConfig
from .formatting import print_error
from .rpc_client import BitcoinRPC, BitcoinRPCConnectionError, BitcoinRPCError


@dataclass
class AppContext:
    config: NodeConfig

    def rpc(self, wallet: Optional[str] = None) -> BitcoinRPC:
        return BitcoinRPC(self.config, wallet=wallet)


def get_ctx(ctx: typer.Context) -> AppContext:
    return ctx.obj


def handle_errors(func):
    """Turn RPC/connection/config errors into a clean CLI error message instead of a traceback."""

    @functools.wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except (BitcoinRPCError, BitcoinRPCConnectionError, ConfigError) as exc:
            print_error(str(exc))
            raise typer.Exit(code=1)

    return wrapper
