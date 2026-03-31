"""
BaseAgent — AgentForge 的 Agent 基类

设计原则：
  - 每个 agent 有独立的 inbox / outbox 队列，与总线解耦
  - 消息传递通过 send() 写 outbox，由 MessageBus.dispatch() 统一路由
  - 子类只需实现 process()，专注业务逻辑
"""

from __future__ import annotations

import uuid
from abc import ABC, abstractmethod
from typing import List, Optional

from .protocol import Message, MessageType


class BaseAgent(ABC):
    """
    Agent 基类。

    构造参数：
        agent_id  - 全局唯一的 agent 标识符
    """

    def __init__(self, agent_id: str) -> None:
        self.agent_id = agent_id
        # inbox：收到的消息队列（由总线 dispatch 写入）
        self.inbox:  List[Message] = []
        # outbox：待发送的消息队列（由 send() 写入，dispatch 消费）
        self.outbox: List[Message] = []

    # ------------------------------------------------------------------ #
    # 消息发送
    # ------------------------------------------------------------------ #

    def send(
        self,
        to: str,
        type: MessageType,
        payload: dict,
        reply_to: Optional[str] = None,
    ) -> Message:
        """
        构造一条消息并放入 outbox，等待 dispatch 路由。

        参数：
            to       - 目标 agent ID；广播时传 "*"
            type     - 消息类型（MessageType 枚举）
            payload  - 消息内容 dict
            reply_to - 可选，被回复消息的 ID（线程追踪用）
        返回：
            构造好的 Message 对象
        """
        msg = Message(
            from_agent=self.agent_id,
            to_agent=to,
            type=type,
            payload=payload,
            reply_to=reply_to,
        )
        self.outbox.append(msg)
        return msg

    # ------------------------------------------------------------------ #
    # 消息接收
    # ------------------------------------------------------------------ #

    def receive(self, message: Message) -> None:
        """由总线调用，把路由来的消息放入 inbox。"""
        self.inbox.append(message)

    # ------------------------------------------------------------------ #
    # 处理逻辑（子类实现）
    # ------------------------------------------------------------------ #

    @abstractmethod
    def process(self) -> None:
        """
        处理 inbox 中的所有待处理消息。
        子类在这里读取 inbox、调用 send() 产生回复，然后清空已处理的消息。
        """
        ...

    # ------------------------------------------------------------------ #
    # 线程追踪
    # ------------------------------------------------------------------ #

    def get_thread(self, message_id: str) -> List[Message]:
        """
        从 inbox + outbox 中追踪以 message_id 为根的完整对话线程。

        算法：
          1. 找到 message_id 对应的根消息
          2. 广度优先，递归找所有 reply_to 指向已收集消息的后续消息
        返回按 timestamp 排序的消息列表。
        """
        all_msgs = self.inbox + self.outbox

        # 建立 id → Message 索引
        by_id: dict[str, Message] = {m.id: m for m in all_msgs}

        # 找根消息（可能不在本 agent 的队列里，只收录已知的）
        collected_ids: set[str] = set()

        # 先把根消息加入
        if message_id in by_id:
            collected_ids.add(message_id)

        # BFS：找所有 reply_to 指向已收集 ID 的消息
        changed = True
        while changed:
            changed = False
            for m in all_msgs:
                if m.id not in collected_ids and m.reply_to in collected_ids:
                    collected_ids.add(m.id)
                    changed = True

        # 按时间排序返回
        thread = [by_id[mid] for mid in collected_ids if mid in by_id]
        thread.sort(key=lambda m: m.timestamp)
        return thread

    def __repr__(self) -> str:
        return (
            f"{self.__class__.__name__}("
            f"id={self.agent_id!r}, "
            f"inbox={len(self.inbox)}, "
            f"outbox={len(self.outbox)})"
        )
