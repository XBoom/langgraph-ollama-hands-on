"""购物清单 REST 接口测试（TestClient，不启 Ollama、不触网）。

路由语义与 DEMO（projects/fastapi-mcp-demo/server/main.py）一致，
只是挂在本仓的 api_prefix（/api/v1）下。
"""

PREFIX = "/api/v1"


def test_create_and_list_shopping_lists(shopping_client):
    r = shopping_client.post(
        f"{PREFIX}/shopping-lists/", json={"name": "周末采购", "description": "超市"}
    )
    assert r.status_code == 200, r.text
    body = r.json()
    assert body["name"] == "周末采购"
    assert body["description"] == "超市"
    assert body["id"] > 0
    assert "created_at" in body and "updated_at" in body

    r = shopping_client.get(f"{PREFIX}/shopping-lists/")
    assert r.status_code == 200
    names = [row["name"] for row in r.json()]
    assert "周末采购" in names


def test_shopping_list_validation(shopping_client):
    """name 为空 → 422（schema 层的 min_length）。"""
    r = shopping_client.post(f"{PREFIX}/shopping-lists/", json={"name": ""})
    assert r.status_code == 422


def test_get_shopping_list_with_items(shopping_client):
    lid = shopping_client.post(f"{PREFIX}/shopping-lists/", json={"name": "清单A"}).json()["id"]
    iid = shopping_client.post(
        f"{PREFIX}/shopping-items/",
        json={"name": "西瓜", "quantity": 2, "unit": "个", "shopping_list_id": lid},
    ).json()["id"]

    r = shopping_client.get(f"{PREFIX}/shopping-lists/{lid}")
    assert r.status_code == 200
    body = r.json()
    assert body["id"] == lid
    assert [i["name"] for i in body["items"]] == ["西瓜"]
    assert body["items"][0]["id"] == iid


def test_get_missing_shopping_list_404(shopping_client):
    r = shopping_client.get(f"{PREFIX}/shopping-lists/9999")
    assert r.status_code == 404


def test_update_and_delete_shopping_list(shopping_client):
    lid = shopping_client.post(f"{PREFIX}/shopping-lists/", json={"name": "旧名"}).json()["id"]

    r = shopping_client.put(f"{PREFIX}/shopping-lists/{lid}", json={"name": "新名"})
    assert r.status_code == 200
    assert r.json()["name"] == "新名"

    r = shopping_client.delete(f"{PREFIX}/shopping-lists/{lid}")
    assert r.status_code == 200
    assert shopping_client.get(f"{PREFIX}/shopping-lists/{lid}").status_code == 404


def test_shopping_items_crud_and_toggle(shopping_client):
    lid = shopping_client.post(f"{PREFIX}/shopping-lists/", json={"name": "清单B"}).json()["id"]

    r = shopping_client.post(
        f"{PREFIX}/shopping-items/",
        json={"name": "牛奶", "quantity": 2, "shopping_list_id": lid},
    )
    assert r.status_code == 200
    item = r.json()
    iid = item["id"]
    assert item["quantity"] == 2
    assert item["is_completed"] is False

    # 条目可按清单过滤
    r = shopping_client.get(f"{PREFIX}/shopping-items/", params={"shopping_list_id": lid})
    assert [i["id"] for i in r.json()] == [iid]

    # 勾选切换
    r = shopping_client.patch(f"{PREFIX}/shopping-items/{iid}/toggle")
    assert r.status_code == 200
    assert r.json()["is_completed"] is True
    r = shopping_client.patch(f"{PREFIX}/shopping-items/{iid}/toggle")
    assert r.json()["is_completed"] is False

    # 改条目
    r = shopping_client.put(f"{PREFIX}/shopping-items/{iid}", json={"quantity": 5, "notes": "大瓶"})
    assert r.status_code == 200
    assert r.json()["quantity"] == 5
    assert r.json()["notes"] == "大瓶"

    # 删条目
    r = shopping_client.delete(f"{PREFIX}/shopping-items/{iid}")
    assert r.status_code == 200
    assert shopping_client.get(f"{PREFIX}/shopping-items/{iid}").status_code == 404


def test_item_requires_known_list(shopping_client):
    r = shopping_client.post(
        f"{PREFIX}/shopping-items/", json={"name": "孤儿条目", "shopping_list_id": 4242}
    )
    assert r.status_code == 404


def test_delete_list_cascades_items(shopping_client):
    """删清单 → 条目随清单级联删除（ORM cascade）。"""
    lid = shopping_client.post(f"{PREFIX}/shopping-lists/", json={"name": "清单C"}).json()["id"]
    iid = shopping_client.post(
        f"{PREFIX}/shopping-items/", json={"name": "番茄酱", "shopping_list_id": lid}
    ).json()["id"]

    assert shopping_client.delete(f"{PREFIX}/shopping-lists/{lid}").status_code == 200
    assert shopping_client.get(f"{PREFIX}/shopping-items/{iid}").status_code == 404


def test_shopping_router_does_not_break_health(shopping_client):
    """加路由不影响既有接口。"""
    r = shopping_client.get(f"{PREFIX}/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
