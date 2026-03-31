"""
MessageBroker — singleton message bus with topic subscription and wildcard matching.

Wildcard rules (single-level glob, similar to MQTT):
  '*'        matches any single segment: 'task.*' matches 'task.start', 'task.done'
  '*' alone  matches every topic (catch-all)
"""

from __future__ import annotations
import fnmatch
from typing import Callable, TYPE_CHECKING

from .protocol import Message

if TYPE_CHECKING:
    from .agent import BaseAgent


class MessageBroker:
    _instance: "MessageBroker | None" = None

    # --- singleton -----------------------------------------------------------

    def __new__(cls) -> "MessageBroker":
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance._init()
        return cls._instance

    def _init(self) -> None:
        # topic -> list of (agent_id, callback)
        self.subscriptions: dict[str, list[tuple[str, Callable]]] = {}
        self.agents: dict[str, "BaseAgent"] = {}
        self.message_log: list[Message] = []

    # --- registration --------------------------------------------------------

    def register(self, agent: "BaseAgent") -> None:
        self.agents[agent.agent_id] = agent

    def unregister(self, agent_id: str) -> None:
        self.agents.pop(agent_id, None)
        for subs in self.subscriptions.values():
            subs[:] = [(aid, cb) for aid, cb in subs if aid != agent_id]

    # --- subscriptions -------------------------------------------------------

    def subscribe(self, agent_id: str, topic: str, callback: Callable) -> None:
        self.subscriptions.setdefault(topic, [])
        # avoid duplicate subscriptions for the same (agent, topic)
        if not any(aid == agent_id for aid, _ in self.subscriptions[topic]):
            self.subscriptions[topic].append((agent_id, callback))

    def unsubscribe(self, agent_id: str, topic: str) -> None:
        if topic in self.subscriptions:
            self.subscriptions[topic] = [
                (aid, cb)
                for aid, cb in self.subscriptions[topic]
                if aid != agent_id
            ]

    # --- routing -------------------------------------------------------------

    def _matching_callbacks(self, topic: str) -> list[tuple[str, Callable]]:
        """
        Return all callbacks whose subscribed pattern matches `topic`.

        Uses fnmatch for wildcard expansion:
          'task.*' → matches 'task.start', 'task.done', …
          '*'      → matches everything (catch-all)
        """
        matched: list[tuple[str, Callable]] = []
        for pattern, subs in self.subscriptions.items():
            if fnmatch.fnmatch(topic, pattern):
                matched.extend(subs)
        return matched

    def publish(self, message: Message) -> None:
        """Broadcast to all subscribers whose pattern matches message.topic."""
        self._log(message)
        for _agent_id, callback in self._matching_callbacks(message.topic):
            callback(message)

    def send(self, message: Message) -> None:
        """
        Point-to-point delivery.
        topic must be '@<agent_id>'; the message is delivered only to that agent.
        """
        self._log(message)
        target_id = message.topic.lstrip("@")
        agent = self.agents.get(target_id)
        if agent is not None:
            agent.on_message(message)

    # --- log -----------------------------------------------------------------

    def _log(self, message: Message) -> None:
        self.message_log.append(message)
        if len(self.message_log) > 100:
            self.message_log = self.message_log[-100:]

    def get_log(self, limit: int = 20) -> list[Message]:
        return self.message_log[-limit:]

    # --- introspection -------------------------------------------------------

    def get_subscriptions_summary(self) -> dict[str, list[str]]:
        """Returns {topic: [agent_id, …]} for display."""
        return {
            topic: [aid for aid, _ in subs]
            for topic, subs in self.subscriptions.items()
            if subs
        }
