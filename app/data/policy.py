"""政策短摘要仓储（MCP lookup 与 RAG 事实对齐）。"""

from __future__ import annotations

POLICY_BY_TOPIC: dict[str, str] = {
    "refund": (
        "退款政策：订单支付后 7 天内可无理由退款，商品须完好；"
        "无理由退款由买家承担退回运费，质量问题由卖家承担往返运费；"
        "审核一般 1–3 个工作日，原路退回。"
    ),
    "shipping": (
        "配送政策：满 99 元包邮，未满收运费 8 元；"
        "主流城市默认 2–3 天送达，下单后 24 小时内发出（法定节假日顺延）。"
    ),
    "warranty": (
        "质保政策：电子产品自签收日起 12 个月有限质保；"
        "人为损坏/进液/擅自拆修不在保；配件质保 3 个月。"
    ),
}


def lookup_policy(topic: str) -> str:
    key = topic.lower().strip()
    return POLICY_BY_TOPIC.get(
        key, f"未找到主题：{topic}（可选：{', '.join(POLICY_BY_TOPIC)}）"
    )
