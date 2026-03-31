"""
AgentForge MiniComm — interactive demo CLI.

Simulates an AI project build pipeline:
  PlannerAgent  → breaks a project into tasks
  CoderAgent    → picks up tasks and implements them
  ReviewerAgent → reviews code, pass or fail
  LoggerAgent   → watches every message and prints coloured logs
"""

from __future__ import annotations
import random
import time
import datetime
import sys
import os

# allow running as a script from any directory
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agentforge_comm.protocol import Message
from agentforge_comm.broker import MessageBroker
from agentforge_comm.agent import BaseAgent

# ── ANSI colours ─────────────────────────────────────────────────────────────
RESET  = "\033[0m"
BOLD   = "\033[1m"
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
MAGENTA= "\033[95m"
BLUE   = "\033[94m"
DIM    = "\033[2m"

AGENT_COLORS = {
    "planner":  CYAN,
    "coder":    GREEN,
    "reviewer": YELLOW,
    "logger":   MAGENTA,
}

def agent_color(agent_id: str) -> str:
    return AGENT_COLORS.get(agent_id, BLUE)

def ts() -> str:
    return datetime.datetime.now().strftime("%H:%M:%S")

# ── Agents ───────────────────────────────────────────────────────────────────

class PlannerAgent(BaseAgent):
    def __init__(self, broker: MessageBroker):
        super().__init__("planner", broker)
        self.subscribe("project.start", self._on_project_start)

    def _on_project_start(self, msg: Message) -> None:
        project = msg.payload.get("name", "unnamed")
        time.sleep(random.uniform(0.3, 0.6))
        tasks = [f"{project}/auth", f"{project}/api", f"{project}/ui"]
        print(f"  {CYAN}[planner]{RESET} Breaking '{project}' into {len(tasks)} tasks")
        self.publish("task.created", {"tasks": tasks, "project": project})


class CoderAgent(BaseAgent):
    def __init__(self, broker: MessageBroker):
        super().__init__("coder", broker)
        self.subscribe("task.*", self._on_task)

    def _on_task(self, msg: Message) -> None:
        # only act on task.created, ignore task.done etc.
        if msg.topic != "task.created":
            return
        tasks = msg.payload.get("tasks", [])
        for task in tasks:
            time.sleep(random.uniform(0.3, 0.8))
            print(f"  {GREEN}[coder]{RESET}   Implementing {task!r} …")
            self.publish("task.done", {"task": task, "lines": random.randint(40, 200)})


class ReviewerAgent(BaseAgent):
    def __init__(self, broker: MessageBroker):
        super().__init__("reviewer", broker)
        self.subscribe("task.done", self._on_task_done)

    def _on_task_done(self, msg: Message) -> None:
        task = msg.payload.get("task", "?")
        lines = msg.payload.get("lines", 0)
        time.sleep(random.uniform(0.3, 0.6))
        passed = random.random() > 0.3
        if passed:
            print(f"  {YELLOW}[reviewer]{RESET} ✓ {task!r} ({lines} lines) — PASS")
            self.publish("review.pass", {"task": task})
        else:
            print(f"  {RED}[reviewer]{RESET} ✗ {task!r} ({lines} lines) — FAIL (needs revision)")
            self.publish("review.fail", {"task": task, "reason": "style violations"})


class LoggerAgent(BaseAgent):
    def __init__(self, broker: MessageBroker):
        super().__init__("logger", broker)
        self.subscribe("*", self._on_any)

    def _on_any(self, msg: Message) -> None:
        color = agent_color(msg.sender)
        print(
            f"  {DIM}[{ts()}] {color}{msg.sender}{RESET}{DIM} → "
            f"{msg.topic}{RESET}{DIM}  {msg.payload}{RESET}"
        )


# ── Banner & helpers ──────────────────────────────────────────────────────────

BANNER = f"""{BOLD}{CYAN}
 █████╗  ██████╗ ███████╗███╗   ██╗████████╗███████╗ ██████╗ ██████╗  ██████╗ ███████╗
██╔══██╗██╔════╝ ██╔════╝████╗  ██║╚══██╔══╝██╔════╝██╔═══██╗██╔══██╗██╔════╝ ██╔════╝
███████║██║  ███╗█████╗  ██╔██╗ ██║   ██║   █████╗  ██║   ██║██████╔╝██║  ███╗█████╗
██╔══██║██║   ██║██╔══╝  ██║╚██╗██║   ██║   ██╔══╝  ██║   ██║██╔══██╗██║   ██║██╔══╝
██║  ██║╚██████╔╝███████╗██║ ╚████║   ██║   ██║     ╚██████╔╝██║  ██║╚██████╔╝███████╗
╚═╝  ╚═╝ ╚═════╝ ╚══════╝╚═╝  ╚═══╝   ╚═╝   ╚═╝      ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ╚══════╝
{RESET}{BOLD}{BLUE}
        ███╗   ███╗██╗███╗   ██╗██╗ ██████╗ ██████╗ ███╗   ███╗███╗   ███╗
        ████╗ ████║██║████╗  ██║██║██╔════╝██╔═══██╗████╗ ████║████╗ ████║
        ██╔████╔██║██║██╔██╗ ██║██║██║     ██║   ██║██╔████╔██║██╔████╔██║
        ██║╚██╔╝██║██║██║╚██╗██║██║██║     ██║   ██║██║╚██╔╝██║██║╚██╔╝██║
        ██║ ╚═╝ ██║██║██║ ╚████║██║╚██████╗╚██████╔╝██║ ╚═╝ ██║██║ ╚═╝ ██║
        ╚═╝     ╚═╝╚═╝╚═╝  ╚═══╝╚═╝ ╚═════╝ ╚═════╝ ╚═╝     ╚═╝╚═╝     ╚═╝
{RESET}"""

HELP_TEXT = f"""
{BOLD}Commands:{RESET}
  {GREEN}start <project_name>{RESET}   — trigger the build pipeline for a project
  {GREEN}log [n]{RESET}               — show last n messages (default 10)
  {GREEN}agents{RESET}                — list registered agents and their subscriptions
  {GREEN}send <agent_id> <msg>{RESET} — send a direct message to an agent
  {GREEN}help{RESET}                  — show this help
  {GREEN}quit{RESET}                  — exit
"""

def print_agents(broker: MessageBroker) -> None:
    summary = broker.get_subscriptions_summary()
    print(f"\n{BOLD}Registered agents:{RESET}")
    for agent_id, agent in broker.agents.items():
        color = agent_color(agent_id)
        subs = agent.get_subscriptions()
        print(f"  {color}{BOLD}{agent_id}{RESET}  subscribes to: {', '.join(subs) or '(none)'}")
    print()

def print_log(broker: MessageBroker, limit: int = 10) -> None:
    msgs = broker.get_log(limit)
    if not msgs:
        print(f"  {DIM}(no messages yet){RESET}")
        return
    print(f"\n{BOLD}Last {len(msgs)} messages:{RESET}")
    for m in msgs:
        color = agent_color(m.sender)
        t = datetime.datetime.fromtimestamp(m.timestamp).strftime("%H:%M:%S")
        print(f"  {DIM}[{t}]{RESET} {color}{m.sender}{RESET} → {BOLD}{m.topic}{RESET}  {m.payload}")
    print()

# ── Main CLI loop ─────────────────────────────────────────────────────────────

def main() -> None:
    print(BANNER)

    # Reset singleton for a clean run
    MessageBroker._instance = None
    broker = MessageBroker()

    planner  = PlannerAgent(broker)   # noqa: F841
    coder    = CoderAgent(broker)     # noqa: F841
    reviewer = ReviewerAgent(broker)  # noqa: F841
    logger   = LoggerAgent(broker)    # noqa: F841

    print(f"{BOLD}Pipeline ready.{RESET}  Type {GREEN}help{RESET} for commands.\n")
    print_agents(broker)

    while True:
        try:
            raw = input(f"{BOLD}{BLUE}agentforge>{RESET} ").strip()
        except (EOFError, KeyboardInterrupt):
            print(f"\n{DIM}bye!{RESET}")
            break

        if not raw:
            continue

        parts = raw.split(maxsplit=1)
        cmd = parts[0].lower()
        arg = parts[1] if len(parts) > 1 else ""

        if cmd == "quit":
            print(f"{DIM}bye!{RESET}")
            break

        elif cmd == "help":
            print(HELP_TEXT)

        elif cmd == "agents":
            print_agents(broker)

        elif cmd == "start":
            name = arg.strip() or "my-project"
            print(f"\n{BOLD}Starting project:{RESET} {name}\n")
            from agentforge_comm.protocol import Message as Msg
            msg = Msg(sender="cli", topic="project.start", payload={"name": name})
            broker.publish(msg)
            print()

        elif cmd == "log":
            try:
                limit = int(arg) if arg else 10
            except ValueError:
                limit = 10
            print_log(broker, limit)

        elif cmd == "send":
            sub_parts = arg.split(maxsplit=1)
            if len(sub_parts) < 2:
                print(f"  {RED}Usage: send <agent_id> <message>{RESET}")
            else:
                target, payload_str = sub_parts[0], sub_parts[1]
                from agentforge_comm.protocol import Message as Msg
                msg = Msg(
                    sender="cli",
                    topic=f"@{target}",
                    payload={"text": payload_str},
                    msg_type="request",
                )
                broker.send(msg)
                print(f"  {DIM}→ sent to {target!r}{RESET}")

        else:
            print(f"  {RED}Unknown command:{RESET} {cmd!r}  (type {GREEN}help{RESET})")


if __name__ == "__main__":
    main()
