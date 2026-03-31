"""Core message protocol: Message dataclass and MessageBus."""

from __future__ import annotations

import uuid
from collections import defaultdict, deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass(order=False)
class Message:
    """A single message exchanged between agents.

    Fields
    ------
    id          : Unique message identifier (UUID string).
    from_agent  : Sender agent id.
    to_agent    : Recipient agent id.
    subject     : Short subject line.
    body        : Full message body.
    timestamp   : Creation time (UTC).
    priority    : Delivery priority; higher numbers are delivered first (default 1).
    """

    from_agent: str
    to_agent: str
    subject: str
    body: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: datetime = field(default_factory=datetime.utcnow)
    priority: int = 1

    # Allow rich comparisons by priority so we can sort inboxes.
    def __lt__(self, other: "Message") -> bool:  # noqa: D105
        return self.priority < other.priority

    def __le__(self, other: "Message") -> bool:  # noqa: D105
        return self.priority <= other.priority

    def __gt__(self, other: "Message") -> bool:  # noqa: D105
        return self.priority > other.priority

    def __ge__(self, other: "Message") -> bool:  # noqa: D105
        return self.priority >= other.priority


class MessageBus:
    """In-memory message bus that routes messages to per-agent inboxes.

    Inboxes are kept sorted by priority (descending) so that
    :meth:`receive` always returns the highest-priority message first.
    """

    def __init__(self) -> None:
        # agent_id -> deque of Messages sorted descending by priority
        self._inboxes: defaultdict[str, deque[Message]] = defaultdict(deque)

    # ------------------------------------------------------------------
    # Write
    # ------------------------------------------------------------------

    def send(self, message: Message) -> None:
        """Deliver *message* to the recipient's inbox.

        Messages are inserted so that the inbox remains sorted by
        priority (highest first).
        """
        inbox = self._inboxes[message.to_agent]
        # Convert to list, insert in sorted position, convert back.
        messages = list(inbox)
        messages.append(message)
        messages.sort(key=lambda m: m.priority, reverse=True)
        self._inboxes[message.to_agent] = deque(messages)

    # ------------------------------------------------------------------
    # Read
    # ------------------------------------------------------------------

    def receive(self, agent_id: str) -> Optional[Message]:
        """Pop and return the highest-priority message for *agent_id*.

        Returns ``None`` when the inbox is empty.
        """
        inbox = self._inboxes.get(agent_id)
        if not inbox:
            return None
        return inbox.popleft()

    def peek_inbox(self, agent_id: str) -> list[Message]:
        """Return all pending messages for *agent_id* without consuming them."""
        return list(self._inboxes.get(agent_id, deque()))

    def clear_inbox(self, agent_id: str) -> None:
        """Discard all messages in *agent_id*'s inbox."""
        self._inboxes[agent_id] = deque()

    # ------------------------------------------------------------------
    # Introspection
    # ------------------------------------------------------------------

    def all_agents(self) -> list[str]:
        """Return every agent id that has (or had) an inbox."""
        return list(self._inboxes.keys())

    def inbox_size(self, agent_id: str) -> int:
        """Return the number of unread messages for *agent_id*."""
        return len(self._inboxes.get(agent_id, deque()))
