"""Shared rich-based output helpers: BTC/sat formatting, tables, prompts, errors."""

from __future__ import annotations

from typing import Any, Iterable, Mapping, Sequence

from rich.console import Console
from rich.json import JSON
from rich.panel import Panel
from rich.prompt import Confirm, Prompt
from rich.table import Table

console = Console()
error_console = Console(stderr=True, style="red")

SATS_PER_BTC = 100_000_000


def format_btc(amount: float) -> str:
    """Format a BTC amount the way Bitcoin Core itself does: fixed 8 decimals."""
    return f"{amount:,.8f} BTC"


def btc_to_sats(amount: float) -> int:
    return round(amount * SATS_PER_BTC)


def sats_to_btc(sats: int) -> float:
    return sats / SATS_PER_BTC


def format_duration(total_seconds: int) -> str:
    """Render a second count as e.g. '2d 4h 13m 5s'."""
    days, rem = divmod(total_seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes, seconds = divmod(rem, 60)
    parts = []
    if days:
        parts.append(f"{days}d")
    if hours:
        parts.append(f"{hours}h")
    if minutes:
        parts.append(f"{minutes}m")
    parts.append(f"{seconds}s")
    return " ".join(parts)


def print_kv(title: str, data: Mapping[str, Any]) -> None:
    table = Table(title=title, show_header=False, box=None, padding=(0, 2, 0, 0))
    table.add_column(style="bold cyan")
    table.add_column()
    for key, value in data.items():
        table.add_row(str(key), str(value))
    console.print(table)


def print_rows(title: str, columns: Sequence[str], rows: Iterable[Sequence[Any]]) -> None:
    table = Table(title=title, header_style="bold cyan")
    for col in columns:
        table.add_column(col)
    row_count = 0
    for row in rows:
        table.add_row(*(str(cell) for cell in row))
        row_count += 1
    if row_count == 0:
        console.print(f"[dim]No entries for {title}.[/dim]")
        return
    console.print(table)


def print_json(data: Any) -> None:
    import json

    console.print(JSON(json.dumps(data, default=str)))


def print_error(message: str) -> None:
    error_console.print(Panel(message, title="Error", border_style="red"))


def print_success(message: str) -> None:
    console.print(Panel(message, title="Success", border_style="green"))


def confirm(prompt: str, *, default: bool = False) -> bool:
    return Confirm.ask(prompt, default=default)


def prompt_secret(label: str) -> str:
    return Prompt.ask(label, password=True)
