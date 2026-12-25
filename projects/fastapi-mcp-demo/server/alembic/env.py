from logging.config import fileConfig

from sqlalchemy import engine_from_config
from sqlalchemy import pool

from alembic import context

# 在此处导入你的模型
from models import Base
from database import DATABASE_URL

# 这是 Alembic Config 对象，它提供对 .ini 文件中各值的访问。
config = context.config

# 解释配置文件以进行 Python 日志记录。
# 这一行基本上会配置日志记录器。
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# 在此处添加模型的 MetaData 对象，
# 以供 'autogenerate' 支持使用
target_metadata = Base.metadata

# 其他值可以从 config 中获取，其定义需求见 env.py：
# my_important_option = config.get_main_option("my_important_option")
# ... 等等。

def get_url():
    return DATABASE_URL

def run_migrations_offline() -> None:
    """以“离线”模式运行迁移。

    此配置仅使用 URL 来配置 context，不创建 Engine（虽然也可以传 Engine）。
    由于跳过了 Engine 的创建，我们甚至不需要可用的 DBAPI。

    调用 context.execute() 会把给定的字符串原样输出到脚本输出中。

    """
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """以“在线”模式运行迁移。

    在这种场景下，我们需要创建一个 Engine，
    并把一个连接关联到 context 上。

    """
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )

    with connectable.connect() as connection:
        context.configure(
            connection=connection, target_metadata=target_metadata
        )

        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
