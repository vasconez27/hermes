from __future__ import annotations

import uuid

import click
from rich.console import Console
from rich.markdown import Markdown
from rich.panel import Panel
from rich.prompt import Prompt
from rich.table import Table

from .config import get_api_key, get_config, save_config
from .memory import Memory

console = Console()


@click.group(invoke_without_command=True)
@click.pass_context
def main(ctx: click.Context) -> None:
    """Hermes — the agent that grows with you."""
    if ctx.invoked_subcommand is None:
        # Default: drop straight into chat.
        ctx.invoke(chat)


# ---------------------------------------------------------------------------
# setup
# ---------------------------------------------------------------------------

@main.command()
def setup() -> None:
    """Configure Hermes (API key, preferences)."""
    console.print(Panel("[bold blue]Hermes Setup[/bold blue]", expand=False))

    config = get_config()

    api_key = Prompt.ask(
        "Anthropic API key",
        default=config.get("api_key") or "",
        password=True,
    )
    if api_key:
        config["api_key"] = api_key

    save_config(config)
    console.print("[green]✓ Configuration saved.[/green]")
    console.print("\nRun [bold]hermes[/bold] to start chatting.")


# ---------------------------------------------------------------------------
# chat
# ---------------------------------------------------------------------------

@main.command()
@click.option("--session", "-s", default=None, help="Resume a named session ID.")
def chat(session: str | None) -> None:
    """Start an interactive chat session."""
    from .agent import HermesAgent

    if not get_api_key():
        console.print("[red]No API key configured. Run 'hermes setup' first.[/red]")
        raise SystemExit(1)

    session_id = session or str(uuid.uuid4())[:8]
    agent = HermesAgent(session_id=session_id)
    mem = agent.memory
    s = mem.stats()

    console.print(
        Panel(
            f"[bold blue]Hermes[/bold blue]  [dim]session {session_id}[/dim]\n"
            f"[dim]{s['facts']} facts · {s['searches']} searches · {s['sessions']} sessions[/dim]",
            expand=False,
        )
    )
    console.print("[dim]Type 'exit' or press Ctrl-D to quit.[/dim]\n")

    while True:
        try:
            user_input = Prompt.ask("[bold]>[/bold]")
        except (KeyboardInterrupt, EOFError):
            console.print("\n[dim]Goodbye.[/dim]")
            break

        if user_input.strip().lower() in ("exit", "quit", "bye", "q"):
            console.print("[dim]Goodbye.[/dim]")
            break

        if not user_input.strip():
            continue

        with console.status("[dim]Thinking...[/dim]", spinner="dots"):
            response = agent.run(user_input)

        console.print()
        console.print(Markdown(response))
        console.print()


# ---------------------------------------------------------------------------
# run  (non-interactive / scripted)
# ---------------------------------------------------------------------------

@main.command("run")
@click.argument("prompt")
@click.option("--session", "-s", default=None, help="Session ID to use.")
def run_cmd(prompt: str, session: str | None) -> None:
    """Run a single prompt and print the response."""
    from .agent import HermesAgent

    if not get_api_key():
        console.print("[red]No API key configured. Run 'hermes setup' first.[/red]")
        raise SystemExit(1)

    agent = HermesAgent(session_id=session)
    response = agent.run(prompt)
    console.print(Markdown(response))


# ---------------------------------------------------------------------------
# memory
# ---------------------------------------------------------------------------

@main.command("memory")
@click.option("--sessions", is_flag=True, help="List recent sessions.")
def memory_cmd(sessions: bool) -> None:
    """Show memory statistics."""
    mem = Memory()
    s = mem.stats()

    console.print(Panel("[bold blue]Memory[/bold blue]", expand=False))

    table = Table.grid(padding=(0, 2))
    table.add_row("Facts stored", f"[bold]{s['facts']}[/bold]")
    table.add_row("Searches cached", f"[bold]{s['searches']}[/bold]")
    table.add_row("Sessions", f"[bold]{s['sessions']}[/bold]")
    table.add_row("Total exchanges", f"[bold]{s['exchanges']}[/bold]")
    console.print(table)

    if sessions:
        console.print()
        rows = mem.list_sessions()
        if rows:
            t = Table("Session", "Started", "Turns", show_header=True)
            for r in rows:
                t.add_row(r["session_id"], r["started"][:19], str(r["turns"]))
            console.print(t)
        else:
            console.print("[dim]No sessions yet.[/dim]")

    recent = mem.get_recent_searches(limit=5)
    if recent:
        console.print("\n[bold]Recent searches:[/bold]")
        for item in recent:
            console.print(f"  [dim]·[/dim] {item['query']}")
