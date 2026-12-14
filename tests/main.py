from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}

def test_calc_order_quote():
    response = client.post("/order/quote/",
        json={
            "quantity": 3,
            "price_cents": 100 
        },
    )
    assert response.status_code == 200
    assert response.json() == { "total_price": 300 }

def test_calc_order_quote_unsupported_params():
    response = client.post("/order/quote/",
        json={
            "unsupported": "params",
            "quantity": 3,
            "price_cents": "100"
        },
    )
    assert response.status_code == 200
    assert response.json() == { "total_price": 300 }

def test_calc_order_quote_when_quantity_0():
    response = client.post("/order/quote/",
        json={
            "quantity": 0,
            "price_cents": 100
        },
    )
    assert response.status_code == 200
    assert response.json() == { "total_price": 0 }

def test_calc_order_quote_when_price_cents_is_string_number():
    response = client.post("/order/quote/",
        json={
            "quantity": 3,
            "price_cents": "100"
        },
    )
    assert response.status_code == 200
    assert response.json() == { "total_price": 300 }

def test_calc_order_quote_when_price_cents_is_string():
    response = client.post("/order/quote/",
        json={
            "quantity": 3,
            "price_cents": "string"
        },
    )
    assert response.status_code == 422

def test_calc_order_quote_when_skip_requirement_field():
    response = client.post("/order/quote/",
        json={"quantity": 3},
    )
    assert response.status_code == 422

def test_calc_order_quote_when_price_cents_is_minus():
    response = client.post("/order/quote/",
        json={
            "quantity": 3,
            "price_cents": -100
        },
    )
    assert response.status_code == 422


