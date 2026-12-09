"""合并 0036 双分支产生的两个 head

0036_guide_feedback 与 0036_add_integration_credentials 都基于 0035,
但后续 0037~0044 只接了 integration_credentials 那条, guide_feedback 成了
孤立 head —— 后端启动只跑 `alembic upgrade head` (单 head), 双 head 会直接报错。
本文件仅做合流, 不执行 DDL。

Revision ID: 0045_merge_heads
Revises: 0044_add_download_events, 0036_guide_feedback
Create Date: 2026-12-09
"""

revision = "0045_merge_heads"
down_revision = ("0036_guide_feedback", "0044_add_download_events")
branch_labels = None
depends_on = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
