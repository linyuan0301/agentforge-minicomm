# AgentForge MiniComm

A lightweight, zero-dependency agent communication protocol PoC for the AgentForge ecosystem.

## What is this?

MiniComm provides a minimal publish/subscribe + point-to-point message bus so that multiple agents can talk to each other without knowing about each other directly. It is designed as a building block for multi-agent pipelines.

## Core Concepts

| Concept | Description |
|---|---|
| **Message** | Immutable data envelope: `id`, `sender`, `topic`, `payload`, `msg_type`, `timestamp` |
| **MessageBroker** | Singleton bus. Maintains agent registry, subscriptions, and a 100-message log |
| **Topic subscription** | Agents subscribe to topic patterns. `task.*` matches `task.start`, `task.done`, etc. `*` catches everything |
| **Wildcard matching** | Single-level glob via `fnmatch`. Patterns like `review.*` or `*` work out of the box |
| **Point-to-point (`send`)** | Use topic `@<agent_id>` to route directly to one agent |

## Run the demo

```bash
python agentforge_comm/demo.py
```

Then try:
```
agentforge> start my-saas-app
agentforge> log 20
agentforge> agents
agentforge> send planner {"name": "side-project"}
```

## Integrate in 3 lines

```python
from agentforge_comm import MessageBroker, BaseAgent

broker = MessageBroker()

class MyAgent(BaseAgent):
    def __init__(self):
        super().__init__("my-agent", broker)
        self.subscribe("data.ready", lambda msg: print(msg.payload))

agent = MyAgent()
agent.publish("data.ready", {"rows": 42})
```

## What's next

- **Async support** — swap synchronous dispatch for `asyncio` queues
- **Cycle detection** — warn when A→B→A topic chains could loop indefinitely
- **Message priority** — ordered delivery for time-sensitive events
- **Persistence** — replay log from disk on restart (e.g. SQLite or JSONL)
- **Remote transport** — replace in-process calls with WebSocket / Redis pub-sub
