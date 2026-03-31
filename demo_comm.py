#!/usr/bin/env python3
"""Demo: agent-to-agent communication via MessageBus.

Run:
    python demo_comm.py

Simulates three agents (planner, executor, monitor) exchanging messages and
visualises the message flow using Rich.
"""

from __future__ import annotations

import time
from datetime import datetime, timedelta

from rich.console import Console
from rich.rule import Rule
from rich.spinner import Spinner
from rich.live import Live
from rich.text import Text

from agentforge.comm.protocol import Message, MessageBus
from agentforge.comm.renderer import InboxPanel

console = Console()
renderer = InboxPanel(console)

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _ts(offset_seconds: int = 0) -> datetime:
    """Return utcnow() shifted by *offset_seconds* (for realistic timestamps)."""
    return datetime.utcnow() + timedelta(seconds=offset_seconds)


def section(title: str) -> None:
    console.print()
    console.print(Rule(f"[bold yellow]{title}[/bold yellow]", style="yellow"))
    console.print()


def pause(msg: str = "", seconds: float = 0.6) -> None:
    if msg:
        console.print(f"[dim]  ⏳  {msg}[/dim]")
    time.sleep(seconds)


# ---------------------------------------------------------------------------
# Build the message bus and populate it
# ---------------------------------------------------------------------------

def build_bus() -> MessageBus:
    """Create and populate a MessageBus with a realistic collaboration scenario."""
    bus = MessageBus()

    messages: list[Message] = [
        # planner → executor  (high priority task assignment)
        Message(
            from_agent="planner",
            to_agent="executor",
            subject="[TASK] Crawl pricing data — batch #42",
            body=(
                "Please fetch the latest pricing data for all tracked SKUs. "
                "Target URL list is attached in artifact store under key=batch_42. "
                "Deadline: next heartbeat cycle. Retry on HTTP 429."
            ),
            priority=3,
            timestamp=_ts(-120),
        ),
        # planner → executor  (normal priority follow-up)
        Message(
            from_agent="planner",
            to_agent="executor",
            subject="[TASK] Generate daily summary report",
            body=(
                "After pricing crawl completes, compile the summary report. "
                "Template: /templates/daily_summary.md. "
                "Output to artifacts with tag=daily_report."
            ),
            priority=2,
            timestamp=_ts(-100),
        ),
        # monitor → planner  (alert: high priority)
        Message(
            from_agent="monitor",
            to_agent="planner",
            subject="[ALERT] executor CPU > 90% for 3 consecutive cycles",
            body=(
                "Executor agent CPU utilisation has exceeded 90% threshold for "
                "3 consecutive heartbeat cycles. Consider throttling task queue "
                "or spawning a second executor lane."
            ),
            priority=3,
            timestamp=_ts(-90),
        ),
        # executor → planner  (normal: task status update)
        Message(
            from_agent="executor",
            to_agent="planner",
            subject="[STATUS] batch #42 crawl: 78% complete",
            body=(
                "Pricing crawl batch #42 is 78% complete (312/400 SKUs). "
                "3 retries due to rate limiting on vendor-C endpoint. "
                "ETA ~4 minutes."
            ),
            priority=2,
            timestamp=_ts(-60),
        ),
        # monitor → executor  (low priority maintenance hint)
        Message(
            from_agent="monitor",
            to_agent="executor",
            subject="[INFO] Cache TTL recommendation",
            body=(
                "Response cache hit rate is 12% — below the 40% target. "
                "Consider increasing TTL from 300s to 900s for stable endpoints."
            ),
            priority=1,
            timestamp=_ts(-50),
        ),
        # planner → monitor  (normal: ack the alert)
        Message(
            from_agent="planner",
            to_agent="monitor",
            subject="[ACK] CPU alert received — throttling in progress",
            body=(
                "Acknowledged CPU alert. Temporarily reducing executor lane "
                "concurrency from 4 → 2 until utilisation drops below 70%. "
                "Will auto-restore on next healthy check."
            ),
            priority=2,
            timestamp=_ts(-40),
        ),
        # executor → planner  (high priority: task failure)
        Message(
            from_agent="executor",
            to_agent="planner",
            subject="[FAIL] vendor-C endpoint returning 503",
            body=(
                "vendor-C /api/prices is returning HTTP 503 after 5 retries. "
                "Marking 88 SKUs as stale. Recommend escalating or skipping "
                "vendor-C for this batch."
            ),
            priority=3,
            timestamp=_ts(-20),
        ),
        # monitor → planner  (low priority: periodic health digest)
        Message(
            from_agent="monitor",
            to_agent="planner",
            subject="[HEALTH] System digest — all other agents nominal",
            body=(
                "Heartbeat check: planner ✓  executor ✓ (degraded)  monitor ✓. "
                "Memory usage stable. Disk I/O within normal range. "
                "No other anomalies detected in the last 10 minutes."
            ),
            priority=1,
            timestamp=_ts(-5),
        ),
    ]

    with Live(
        Spinner("dots", text=Text(" Sending messages to bus…", style="cyan")),
        console=console,
        refresh_per_second=12,
    ):
        for msg in messages:
            bus.send(msg)
            time.sleep(0.08)

    console.print(f"[green]✓[/green] {len(messages)} messages delivered to bus.\n")
    return bus


# ---------------------------------------------------------------------------
# Demo flow
# ---------------------------------------------------------------------------

def main() -> None:
    console.print()
    console.print(
        Rule(
            "[bold white on blue]  AgentForge · MiniComm Demo  [/bold white on blue]",
            style="blue",
        )
    )
    console.print()

    # 1. Populate
    section("Step 1 · Populating the MessageBus")
    bus = build_bus()
    pause(seconds=0.4)

    # 2. Global overview
    section("Step 2 · Bus Overview (all agents)")
    renderer.print_overview(bus)
    pause(seconds=0.8)

    # 3. Per-agent inboxes
    for agent in ("planner", "executor", "monitor"):
        section(f"Step 3 · Inbox: {agent}")
        renderer.print_inbox(bus, agent)
        pause(seconds=0.8)

    # 4. Demonstrate receive() — consume planner's highest-priority message
    section("Step 4 · planner calls receive() — consuming top message")
    msg = bus.receive("planner")
    if msg:
        console.print(
            f"[bold green]  ▶  Received:[/bold green] "
            f"[cyan](P{msg.priority})[/cyan] "
            f"[bold]{msg.subject}[/bold]  "
            f"[dim]from {msg.from_agent}[/dim]"
        )
        console.print(f"[dim]     {msg.body[:120]}[/dim]\n")
    pause("Re-rendering planner inbox after receive()…", 0.5)
    renderer.print_inbox(bus, "planner")
    pause(seconds=0.6)

    # 5. Demonstrate receive() on executor — consume two messages
    section("Step 5 · executor calls receive() twice")
    for i in range(2):
        msg = bus.receive("executor")
        if msg:
            console.print(
                f"[bold green]  ▶  [{i+1}] Received:[/bold green] "
                f"[cyan](P{msg.priority})[/cyan] "
                f"[bold]{msg.subject}[/bold]  "
                f"[dim]from {msg.from_agent}[/dim]"
            )
    console.print()
    pause("Re-rendering executor inbox…", 0.5)
    renderer.print_inbox(bus, "executor")
    pause(seconds=0.6)

    # 6. Final bus overview
    section("Step 6 · Final Bus Overview")
    renderer.print_overview(bus)

    console.print()
    console.print(
        Rule("[bold blue]Demo complete[/bold blue]", style="blue")
    )
    console.print()


if __name__ == "__main__":
    main()
