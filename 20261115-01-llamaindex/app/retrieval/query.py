
from dataclasses import dataclass

# Query 创建后不允许修改，避免检索过程中问题被意外改变
# 减少实例属性存储开销
# 统一创建入口，后续可以扩展其他 Query 类型，而不影响当前 Simple Query
@dataclass(frozen=True, slots=True)
class SimpleQuery:
    """简单查询对象"""

    text: str

    def __post_init__(self) -> None:
        normalized = self.text.strip()

        if not normalized:
            raise ValueError("Query 不能为空")

        object.__setattr__(self, "text", normalized)

    @classmethod
    def from_text(cls, text: str) -> "SimpleQuery":
        """从原始用户问题创建 Query"""
        if not isinstance(text, str):
            raise TypeError("Query 必须是字符串")

        return cls(text=text)
