from fastapi.testclient import TestClient
import pytest

from app.main import app

client = TestClient(app)

# test '/' route
def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}

# test '/order-items/calculate-total' route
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

# test '/carts/calculate-total' route
@pytest.mark.parametrize(
    "items,total_cents",
    [
        pytest.param([{"quantity": 3, "price_cents": 0}], 0, id='order_quote_nothing_costs'),
        pytest.param([{"quantity": 3, "price_cents": 100}], 300, id='1_order_quote'),
        pytest.param([{"quantity": 1, "price_cents": 100}] * 50, 5_000, id='50_order_quotes'),
        pytest.param([
            {"quantity": 2, "price_cents": 350},
            {"quantity": 3, "price_cents": 120}
        ], 1060, id='correctly_sum_2_items'),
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
        pytest.param({}, id='payload_is_dict'),
        pytest.param({"items": []}, id='empty_items'),
        pytest.param({"items": ['a', 'b']}, id='incorrect_values_in_list'),
        pytest.param({"items": 'string'}, id='items_is_string'),
        pytest.param({"items": {}}, id='items_is_dict'),
        pytest.param({"items": [{"quantity": 1, "price_cents": 100}] * 51}, id='items_more_than_50'),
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
    assert response.json()['detail'][0]['loc'] == ['body', 'items', 1, 'quantity']