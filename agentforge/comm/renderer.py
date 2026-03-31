"""Rich-based renderers for MessageBus visualisation."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.progress import BarColumn, Progress, TextColumn
from rich.table import Table
from rich.text import Text

from .protocol import Message, MessageBus

_CONSOLE = Console()

# Priority thresholds
_HIGH = 3   # red
_MED  = 2   # yellow
_LOW  = 1   # green (default)


def _priority_label(priority: int) -> Text:
    """Return a coloured priority badge."""
    if priority >= _HIGH:
        return Text(f"  P{priority}  ", style="bold white on red")
    if priority == _MED:
        return Text(f"  P{priority}  ", style="bold black on yellow")
    return Text(f"  P{priority}  ", style="bold white on green")


def _fmt_time(msg: Message) -> str:
    return msg.timestamp.strftime("%H:%M:%S")


def _body_preview(body: str, width: int = 50) -> str:
    return body[:width] + ("…" if len(body) > width else "")


class InboxPanel:
    """Rich renderer for agent inboxes and bus overview.

    Parameters
    ----------
    console:
        Optionally inject a :class:`rich.console.Console`; defaults to a
        shared module-level instance.
    """

    def __init__(self, console: Console | None = None) -> None:
        self.console = console or _CONSOLE

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def render_inbox(self, bus: MessageBus, agent_id: str) -> Table:
        """Build a Rich Table of all unread messages for *agent_id*.

        Priority column is colour-coded:
        - ``priority >= 3`` → red background
        - ``priority == 2`` → yellow background
        - ``priority == 1`` → green background
        """
        messages = bus.peek_inbox(agent_id)

        table = Table(
            title=f"[bold cyan]📬 Inbox: {agent_id}[/bold cyan]  "
                  f"[dim]({len(messages)} message{'s' if len(messages) != 1 else ''})[/dim]",
            show_header=True,
            header_style="bold magenta",
            border_style="bright_blue",
            expand=True,
        )
        table.add_column("Priority", justify="center", no_wrap=True, width=9)
        table.add_column("From", style="cyan", no_wrap=True)
        table.add_column("Subject", style="bold white")
        table.add_column("Time", style="dim", no_wrap=True, width=10)
        table.add_column("Preview", style="white")

        for msg in messages:
            table.add_row(
                _priority_label(msg.priority),
                msg.from_agent,
                msg.subject,
                _fmt_time(msg),
                _body_preview(msg.body),
            )

        return table

    def render_bus_overview(self, bus: MessageBus) -> Panel:
        """Build a Rich Panel showing every agent's unread message count.

        The count is rendered as a mini progress bar (bar fills relative
        to the largest inbox in the bus).
        """
        agents = sorted(bus.all_agents())
        if not agents:
            return Panel("[dim]No agents registered.[/dim]", title="Bus Overview")

        counts = {a: bus.inbox_size(a) for a in agents}
        max_count = max(counts.values()) or 1

        progress = Progress(
            TextColumn("[bold]{task.description}", justify="right"),
            BarColumn(bar_width=30),
            TextColumn("[bold cyan]{task.completed}[/bold cyan] msg"),
            console=self.console,
            expand=False,
        )

        task_ids = {}
        for agent in agents:
            tid = progress.add_task(agent, total=max_count, completed=counts[agent])
            task_ids[agent] = tid

        return Panel(
            progress,
            title="[bold yellow]🚌 MessageBus Overview[/bold yellow]",
            border_style="yellow",
            padding=(1, 2),
        )

    # ------------------------------------------------------------------
    # Convenience print helpers
    # ------------------------------------------------------------------

    def print_inbox(self, bus: MessageBus, agent_id: str) -> None:
        """Print the inbox table for *agent_id* directly to the console."""
        self.console.print(self.render_inbox(bus, agent_id))

    def print_overview(self, bus: MessageBus) -> None:
        """Print the bus overview panel directly to the console."""
        self.console.print(self.render_bus_overview(bus))
