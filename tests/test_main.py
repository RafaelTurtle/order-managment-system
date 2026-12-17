from uuid import UUID, uuid4
from fastapi.testclient import TestClient
from app.main import database
import pytest

from app.main import app

client = TestClient(app)

# test "/" route
def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}

# test "/order-items/calculate-total" route
def test_quote_returns_total_without_redirect():
    response = client.post("/order-items/calculate-total",
        json={
            "quantity": 3,
            "price_cents": 100 
        },
        follow_redirects=False
    )
    assert response.status_code == 200
    assert response.json() == { "total_cents": 300 }

def test_calc_order_quote_unsupported_params():
    response = client.post("/order-items/calculate-total",
        json={
            "unsupported": "params",
            "quantity": 3,
            "price_cents": 100
        },
    )
    assert response.status_code == 200
    assert response.json() == { "total_cents": 300 }

def test_calc_order_quote_when_quantity_0():
    response = client.post("/order-items/calculate-total",
        json={
            "quantity": 0,
            "price_cents": 100
        },
    )
    assert response.status_code == 422

@pytest.mark.parametrize(
    "payload",
    [
        pytest.param(
            {"quantity": 3, "price_cents": "100"},
            id="string_price_cents",
        ),
        pytest.param(
            {"quantity": "3", "price_cents": 100},
            id="string_quantity",
        ),
    ],
)
def test_order_quote_rejects_numeric_strings(payload):
    response = client.post("/order-items/calculate-total", json=payload)
    assert response.status_code == 422

def test_calc_order_quote_when_price_cents_is_0():
    response = client.post("/order-items/calculate-total",
        json={
            "quantity": 12,
            "price_cents": 0
        },
    )
    assert response.status_code == 200
    assert response.json() == { "total_cents": 0 }

def test_calc_order_quote_when_price_cents_is_string():
    response = client.post("/order-items/calculate-total",
        json={
            "quantity": 3,
            "price_cents": "string"
        },
    )
    assert response.status_code == 422

def test_calc_order_quote_when_skip_requirement_field():
    response = client.post("/order-items/calculate-total",
        json={"quantity": 3},
    )
    assert response.status_code == 422

def test_calc_order_quote_when_price_cents_is_minus():
    response = client.post("/order-items/calculate-total",
        json={
            "quantity": 3,
            "price_cents": -100
        },
    )
    assert response.status_code == 422


# test "/carts/calculate-total" route
@pytest.mark.parametrize(
    "items,total_cents",
    [
        pytest.param([{"quantity": 3, "price_cents": 0}], 0, id="order_quote_nothing_costs"),
        pytest.param([{"quantity": 3, "price_cents": 100}], 300, id="1_order_quote"),
        pytest.param([{"quantity": 1, "price_cents": 100}] * 50, 5_000, id="50_order_quotes"),
        pytest.param([
            {"quantity": 2, "price_cents": 350},
            {"quantity": 3, "price_cents": 120}
        ], 1060, id="correctly_sum_2_items"),
    ]
)
def test_quote_batch_returns_total_without_redirect(items, total_cents):
    response = client.post("/carts/calculate-total",
        json={"items": items},
        follow_redirects=False
    )
    assert response.status_code == 200
    assert response.json() == { "total_cents": total_cents }


@pytest.mark.parametrize("payload",
    [
        pytest.param({}, id="payload_is_dict"),
        pytest.param({"items": []}, id="empty_items"),
        pytest.param({"items": ["a", "b"]}, id="incorrect_values_in_list"),
        pytest.param({"items": "string"}, id="items_is_string"),
        pytest.param({"items": {}}, id="items_is_dict"),
        pytest.param({"items": [{"quantity": 1, "price_cents": 100}] * 51}, id="items_more_than_50"),
    ]
)
def test_quote_batch_reject(payload):
    response = client.post("/carts/calculate-total",json=payload, follow_redirects=False)
    assert response.status_code == 422


def test_quote_batch_reject_second_order_quote_have_string_field():
    response = client.post("/carts/calculate-total",
        json={"items": [
            {"quantity": 2, "price_cents": 350},
            {"quantity": "3", "price_cents": 120}
        ]},
        follow_redirects=False
    )
    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "items", 1, "quantity"]


@pytest.mark.parametrize("payload",
    [
        pytest.param({
            "items": [
                {"quantity": 2, "price_cents": 350},
                {"quantity": 3, "price_cents": 120}
            ]
        }, id="payload_is_dict"),
    ]
)
def test_create_order(payload, monkeypatch):
    # использовал monkeypatch, чтоб тест не зависел от вызова других функций 
    # (до этого при вызове test_read_order и после test_create_order падала ошибка)
    monkeypatch.setitem(database, "order", {})

    response = client.post("/orders", json=payload, follow_redirects=False)
    response_json = response.json()
    order_id = response_json["id"]

    assert response.status_code == 201
    assert response.headers["location"] == f"/orders/{order_id}"
    assert len(database['order']) == 1
    assert response_json == {
        "id": order_id,
        "status": "created",
        "items": [
            {"quantity": 2, "price_cents": 350},
            {"quantity": 3, "price_cents": 120}
        ],
        "total_cents": 1060
    }

@pytest.mark.parametrize("payload",
    [
        pytest.param({
            "items": [
                {"quantity": 2, "price_cents": 350},
                {"quantity": 3, "price_cents": 120}
            ]
        }, id="payload_is_dict"),
    ]
)
def test_create_order_generate_uniq_uuids(payload, monkeypatch):
    monkeypatch.setitem(database, "order", {})

    response_01 = client.post("/orders", json=payload, follow_redirects=False)
    response_json_01 = response_01.json()
    order_id_01 = response_json_01["id"]

    response_02 = client.post("/orders", json=payload, follow_redirects=False)
    response_json_02 = response_02.json()
    order_id_02 = response_json_02["id"]

    assert order_id_01 != order_id_02


@pytest.mark.parametrize("payload", [{"items": [{"quantity": "2", "price_cents": 350}]}])
def test_create_order_rejected_invalid_body(payload):
    response = client.post("/orders", json=payload, follow_redirects=False)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ['body', 'items', 0, 'quantity']


@pytest.mark.parametrize("payload",
    [
        pytest.param({
            "items": [
                {"quantity": 2, "price_cents": 350},
                {"quantity": 3, "price_cents": 120}
            ]
        }, id="payload_is_dict"),
    ]
)
def test_read_order(payload, monkeypatch):
    monkeypatch.setitem(database, "order", {})

    post_response = client.post("/orders", json=payload, follow_redirects=False)
    order_id = post_response.json()["id"]

    get_response = client.get(post_response.headers["location"], follow_redirects=False)

    assert get_response.status_code == 200
    assert get_response.json() == {
        "id": order_id,
        "status": "created",
        "items": [
            {"quantity": 2, "price_cents": 350},
            {"quantity": 3, "price_cents": 120}
        ],
        "total_cents": 1060
    }


def test_read_order_rejected_not_found_order():
    response = client.get(f"/orders/{uuid4()}", follow_redirects=False)

    assert response.status_code == 404
    assert response.json() == { "detail": "Order not found" }


def test_read_order_rejected_invalid_id():
    response = client.get("/orders/invalid_id", follow_redirects=False)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ['path', 'id']
