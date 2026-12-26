from pydantic import BaseModel, Field, ConfigDict


class UserInfo(BaseModel):
    """用户信息结构"""

    model_config = ConfigDict(extra="forbid")

    name: str = Field(
        description="用户姓名",
        min_length=1,
    )

    age: int | None = Field(
        default=None,
        description="用户年龄，没有提供时返回 null",
        ge=0,
        le=150,
    )

    city: str | None = Field(
        min_length=1,
        default=None,
        description="用户所在城市，没有提供时返回 null"
    )

    hobbies: list[str] = Field(
        description="用户兴趣爱好",
        default_factory=list,
    )

class UserList(BaseModel):
    """多个用户的信息"""

    users: list[UserInfo] = Field(
        description="提取到的用户列表"
    )