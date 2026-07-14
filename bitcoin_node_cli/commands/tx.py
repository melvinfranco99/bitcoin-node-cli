"""Raw transaction and address utilities that don't require a wallet."""

from __future__ import annotations

from typing import List

import typer

from ..context import get_ctx, handle_errors
from ..formatting import print_json, print_kv

app = typer.Typer(help="Inspect raw transactions, UTXOs, and addresses.")


@app.command("get")
@handle_errors
def get_transaction(
    ctx: typer.Context,
    txid: str = typer.Argument(..., help="Transaction ID."),
    verbose: bool = typer.Option(True, help="Decode fields instead of returning raw hex."),
) -> None:
    """Fetch a transaction from the node (requires txindex=1 for arbitrary historical txs)."""
    print_json(get_ctx(ctx).rpc().call("getrawtransaction", txid, verbose))


@app.command("decode")
@handle_errors
def decode(ctx: typer.Context, hex_string: str = typer.Argument(..., help="Raw transaction hex.")) -> None:
    """Decode a raw transaction hex blob without needing it to be known to the node."""
    print_json(get_ctx(ctx).rpc().call("decoderawtransaction", hex_string))


@app.command("utxo")
@handle_errors
def utxo(
    ctx: typer.Context,
    txid: str = typer.Argument(...),
    vout: int = typer.Argument(...),
    include_mempool: bool = typer.Option(True, help="Include unconfirmed mempool state."),
) -> None:
    """Show a UTXO's status (null if it's already been spent)."""
    result = get_ctx(ctx).rpc().call("gettxout", txid, vout, include_mempool)
    if result is None:
        print_kv("UTXO", {"status": "spent or not found"})
    else:
        print_json(result)


@app.command("proof")
@handle_errors
def proof(ctx: typer.Context, txids: List[str] = typer.Argument(..., help="One or more transaction IDs.")) -> None:
    """Generate a merkle proof that the given transactions are in a block (requires txindex)."""
    print_kv("Proof", {"hex": get_ctx(ctx).rpc().call("gettxoutproof", txids)})


@app.command("verify-proof")
@handle_errors
def verify_proof(ctx: typer.Context, proof_hex: str = typer.Argument(...)) -> None:
    """Verify a merkle proof produced by `tx proof`."""
    print_json(get_ctx(ctx).rpc().call("verifytxoutproof", proof_hex))


@app.command("validate-address")
@handle_errors
def validate_address(ctx: typer.Context, address: str = typer.Argument(...)) -> None:
    """Check whether an address is well-formed and show its script details."""
    print_json(get_ctx(ctx).rpc().call("validateaddress", address))


@app.command("create-multisig")
@handle_errors
def create_multisig(
    ctx: typer.Context,
    required: int = typer.Argument(..., help="Number of signatures required (m of n)."),
    keys: List[str] = typer.Argument(..., help="Public keys or addresses (n of them)."),
) -> None:
    """Build an m-of-n multisig address from a set of public keys."""
    print_json(get_ctx(ctx).rpc().call("createmultisig", required, keys))
