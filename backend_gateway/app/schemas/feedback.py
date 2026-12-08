"""使用指南反馈 schemas."""
from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.base import UTCModel

FeedbackKind = Literal["share", "stuck", "suggest"]
FeedbackStatus = Literal["new", "done"]


class GuideFeedbackCreate(BaseModel):
    kind: FeedbackKind
    guide_title: str = Field(min_length=1, max_length=200)
    guide_path: str = Field(default="", max_length=300)
    # 空白内容由接口再挡一道 —— Field(min_length=1) 管不住 "  \n "
    content: str = Field(min_length=1, max_length=8000)


class GuideFeedbackUpdate(BaseModel):
    status: FeedbackStatus


class GuideFeedbackOut(UTCModel):
    id: int
    kind: str
    guide_title: str
    guide_path: str = ""
    content: str
    user_id: int | None = None
    username: str = ""
    role: str = ""
    status: str
    created_at: datetime | None = None

    model_config = ConfigDict(from_attributes=True)


class GuideFeedbackPage(BaseModel):
    items: list[GuideFeedbackOut]
    total: int
    # 全库待处理数 —— 不受当前筛选影响, 设置页目录/标题上用它
    pending: int = 0