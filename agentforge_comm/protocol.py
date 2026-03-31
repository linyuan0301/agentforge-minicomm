"""
消息协议定义
AgentForge 通信的核心数据结构：Message dataclass + MessageType 枚举
"""

import json
import uuid
from dataclasses import dataclass, field, asdict
from enum import Enum
from datetime import datetime, timezone
from typing import Optional


class MessageType(str, Enum):
    """消息类型枚举"""
    REQUEST   = "REQUEST"    # 请求：发起任务或查询
    RESPONSE  = "RESPONSE"   # 响应：回复某个 REQUEST
    BROADCAST = "BROADCAST"  # 广播：发给所有 agent（to_agent 为 "*"）
    ACK       = "ACK"        # 确认：收到并处理完毕


@dataclass
class Message:
    """
    Agent 间通信的标准消息格式。

    字段说明：
        id          - 全局唯一消息 ID（UUID4）
        from_agent  - 发送方 agent ID
        to_agent    - 接收方 agent ID；BROADCAST 时固定为 "*"
        type        - 消息类型（MessageType 枚举）
        payload     - 消息内容（任意键值对 dict）
        timestamp   - 发送时间（ISO 8601 UTC 字符串）
        reply_to    - 可选，指向被回复消息的 ID，用于线程追踪
    """
    from_agent: str
    to_agent:   str
    type:       MessageType
    payload:    dict
    id:         str           = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp:  str           = field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    reply_to:   Optional[str] = None

    # ------------------------------------------------------------------ #
    # 序列化 / 反序列化
    # ------------------------------------------------------------------ #

    def to_json(self) -> str:
        """序列化为 JSON 字符串（单行，适合写入 .jsonl）"""
        d = asdict(self)
        d["type"] = self.type.value   # 枚举 → 字符串
        return json.dumps(d, ensure_ascii=False)

    @classmethod
    def from_json(cls, raw: str) -> "Message":
        """从 JSON 字符串反序列化"""
        d = json.loads(raw)
        d["type"] = MessageType(d["type"])  # 字符串 → 枚举
        return cls(**d)

    def __repr__(self) -> str:
        return (
            f"Message(id={self.id[:8]}…, "
            f"{self.from_agent}→{self.to_agent}, "
            f"type={self.type.value})"
        )
