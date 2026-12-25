"""兼容层：旧 `agent.*` 导入重定向到 `app.*`（请改用 app 包）。"""

from __future__ import annotations

import warnings

warnings.warn(
    "package 'agent' is a compatibility shim; import from 'app.*' instead",
    DeprecationWarning,
    stacklevel=2,
)
