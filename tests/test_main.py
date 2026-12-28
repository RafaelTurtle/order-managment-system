from app.main import app
from uuid import uuid7
from fastapi.testclient import TestClient
import pytest

# для sqlalchemy
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

# импорт models
from app.models import Order, Base


client = TestClient(app)

# для начала работы нужно создать такую бд в docker compose exec db
test_engine = create_engine(f"postgresql+psycopg://postgres:postgres@localhost/order-managment-system-test", echo=True)

# fixture:
@pytest.fixture(scope="session")
def init_test_database():
    from _pytest.monkeypatch import MonkeyPatch
    # from pytest import MonkeyPatch | в чем разница между верхним импортом?

    Base.metadata.create_all(test_engine)
    mpatch = MonkeyPatch()
    mpatch.setattr("app.main.sync_engine", test_engine)
    yield
    mpatch.undo()

@pytest.fixture
def safe_create_order():
    yield
    with Session(test_engine) as session:
        session.query(Order).delete()
        session.commit()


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


@pytest.mark.parametrize("payload,expected_loc,expected_error_type",
    [
        pytest.param(
            {"quantity": 3, "price_cents": "100"},
            ['body', 'price_cents'],
            'int_type',
            id="price_cents_is_numeric_string"
        ),
        pytest.param(
            {"quantity": "3", "price_cents": 100},
            ['body', 'quantity'],
            'int_type',
            id="quantity_is_numeric_string"
        ),
        pytest.param(
            {"quantity": 3, "price_cents": 10**9},
            ['body', 'price_cents'],
            'less_than',
            id="price_cents_above_maximum"
        ),
        pytest.param(
            {"quantity": 10**4, "price_cents": 100},
            ['body', 'quantity'],
            'less_than',
            id="quantity_above_maximum"
        )
    ])
def test_calculate_order_item_total_rejects_invalid_fields(payload, expected_loc, expected_error_type):
    response = client.post("/order-items/calculate-total", json=payload)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == expected_loc
    assert response.json()["detail"][0]["type"] == expected_error_type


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
        pytest.param([
            {"quantity": 10**4 - 1, "price_cents": 10**9 - 1}] * 50,
            499_949_999_500_050,
            id="50_order_quotes"),
        pytest.param([
            {"quantity": 2, "price_cents": 350},
            {"quantity": 3, "price_cents": 120}
        ], 1060, id="correctly_sum_2_items"),
    ]
)
def test_calculate_cart_returns_total_without_redirect(items, total_cents):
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
def test_calculate_cart_rejects(payload):
    response = client.post("/carts/calculate-total",json=payload, follow_redirects=False)
    assert response.status_code == 422


@pytest.mark.parametrize("payload,expected_loc,expected_error_type",
    [
        pytest.param(
            {"items": [
                {"quantity": 2, "price_cents": 350},
                {"quantity": "3", "price_cents": 120}
            ]},
            ["body", "items", 1, "quantity"],
            'int_type',
            id="quantity_is_numeric_string"
        ),
        pytest.param(
            {"items": [
                {"quantity": 2, "price_cents": 350},
                {"quantity": 3, "price_cents": 10**9}
            ]},
            ["body", "items", 1, "price_cents"],
            'less_than',
            id="price_cents_above_maximum"
        ),
        pytest.param(
            {"items": [
                {"quantity": 2, "price_cents": "350"},
                {"quantity": 3, "price_cents": 120}
            ]},
            ["body", "items", 0, "price_cents"],
            'int_type',
            id="price_cents_is_numeric_string"
        ),
        pytest.param(
            {"items": [
                {"quantity": 10**4, "price_cents": 350},
                {"quantity": 3, "price_cents": 120}
            ]},
            ["body", "items", 0, "quantity"],
            'less_than',
            id="quantity_above_maximum"
        )
    ])
def test_calculate_cart_total_rejects_invalid_fields(payload, expected_loc, expected_error_type):
    response = client.post("/carts/calculate-total", json=payload, follow_redirects=False)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == expected_loc
    assert response.json()["detail"][0]["type"] == expected_error_type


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
def test_create_order(payload, init_test_database, safe_create_order):
    response = client.post("/orders", json=payload, follow_redirects=False)
    response_json = response.json()
    order_id = response_json["id"]

    assert response.status_code == 201
    assert response.headers["location"] == f"/orders/{order_id}"
    assert response_json == {
        "id": order_id,
        "status": "created",
        "items": [
            {"quantity": 2, "price_cents": 350},
            {"quantity": 3, "price_cents": 120}
        ],
        "total_cents": 1060
    }

    with Session(test_engine) as session:
        assert len(session.scalars(select(Order)).all()) == 1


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
def test_create_order_generate_uniq_uuids(payload, init_test_database, safe_create_order):
    response_01 = client.post("/orders", json=payload, follow_redirects=False)
    response_json_01 = response_01.json()
    order_id_01 = response_json_01["id"]

    response_02 = client.post("/orders", json=payload, follow_redirects=False)
    response_json_02 = response_02.json()
    order_id_02 = response_json_02["id"]

    assert order_id_01 != order_id_02

    with Session(test_engine) as session:
        assert len(session.scalars(select(Order)).all()) == 2


@pytest.mark.parametrize("payload,expected_loc,expected_error_type",
    [
        pytest.param(
            {"items": [{"quantity": "2", "price_cents": 350}]},
            ["body", "items", 0, "quantity"],
            'int_type',
            id="quantity_is_numeric_string"
        ),
        pytest.param(
            {"items": [{"quantity": 2, "price_cents": "350"}]},
            ["body", "items", 0, "price_cents"],
            'int_type',
            id="price_cents_is_numeric_string"
        ),
        pytest.param(
            {"items": [{"quantity": 10**4, "price_cents": 350}]},
            ["body", "items", 0, "quantity"],
            'less_than',
            id="quantity_above_maximum"
        ),
        pytest.param(
            {"items": [{"quantity": 2, "price_cents": 10**9}]},
            ["body", "items", 0, "price_cents"],
            'less_than',
            id="price_cents_above_maximum"
        )
    ])
def test_create_order_rejects_invalid_fields(
    payload,
    expected_loc,
    expected_error_type,
    init_test_database,
) -> None:
    response = client.post("/orders", json=payload, follow_redirects=False)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == expected_loc
    assert response.json()["detail"][0]["type"] == expected_error_type

    with Session(test_engine) as session:
        assert len(session.scalars(select(Order)).all()) == 0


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
def test_read_order(payload, init_test_database, safe_create_order):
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

    with Session(test_engine) as session:
        assert len(session.scalars(select(Order)).all()) == 1


def test_read_order_rejected_not_found_order(init_test_database):
    response = client.get(f"/orders/{uuid7()}", follow_redirects=False)

    assert response.status_code == 404
    assert response.json() == { "detail": "Order not found" }


def test_read_order_rejected_invalid_id(init_test_database):
    response = client.get("/orders/invalid_id", follow_redirects=False)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["path", "id"]
