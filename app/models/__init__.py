"""ORM 模型包：SQLAlchemy 2.0 声明式模型。

只放「表结构」，不含业务逻辑（业务在 app/services/）。
模型统一继承 `app.data.db.Base`，由它托管 metadata 与建表。
"""

from __future__ import annotations

__all__ = ["shopping"]
