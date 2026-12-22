import uuid
from typing import Annotated
from fastapi import FastAPI, HTTPException, status, Response
from pydantic import BaseModel, Strict, Field

# для sqlalchemy
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

# импорт models
from .models import Base, Order

app = FastAPI()

# TODO: нужно будет использовать .env для составления этой ссылки по хорошему
# postgresql+psycopg://user:password@host:port/dbname[?key=value&key=value...]
# sync_engine = create_engine(
#     f"postgresql+psycopg://{environ["POSTGRES_USER"]}:{environ["POSTGRES_PASSWORD"]}@localhost/{environ["POSTGRES_DB"]}"    
# )

# postgresql+psycopg://user:password@host:port/dbname[?key=value&key=value...]
sync_engine = create_engine(
    f"postgresql+psycopg://postgres:postgres@localhost/order-managment-system"
)

# TODO: пока что создание моделей таким образом (дальше на Alembic перейду)
Base.metadata.create_all(sync_engine)

# validation class
class OrderItem(BaseModel):
    # При 50 позициях максимальная сумма - 50 * 9_999 * 999_999_999 центов
    # Она укладывается в безопасный для JavaScript диапазон до 2**53 - 1
    quantity: Annotated[int, Strict, Field(gt=0, lt=10**4)]
    price_cents: Annotated[int, Strict,  Field(ge=0, lt=10**9)]

class OrderItems(BaseModel):
    items: Annotated[list[OrderItem], Strict, Field(min_length=1, max_length=50)]


# helper methods
def prepare_items(order_items: OrderItems) -> list[dict[str, int] | None]:
    items = []
    for item in order_items.items:
        items.append({"quantity": item.quantity, "price_cents": item.price_cents})

    return items


def calc_order_total(order_items: OrderItems) -> int:
    return sum(item.quantity * item.price_cents for item in order_items.items)

def order_serializer(order: Order) -> dict:
    return {
        "id": str(order.id),
        "status": order.status,
        "items": order.items,
        "total_cents": order.total_cents
    }


# routes and handlers
@app.get("/")
async def root():
    return {"msg": "Hello World"}


@app.get("/orders/{id}")
async def get_order(id: uuid.UUID):
    build_json = None
    with Session(sync_engine) as session:
        order = session.get(Order, id)

        if order is None:
            raise HTTPException(status_code=404, detail="Order not found")

        build_json = order_serializer(order)

    return build_json


@app.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_order(response: Response, order_items: OrderItems):
    build_json = None
    with Session(sync_engine) as session:
        order = Order(
            total_cents=calc_order_total(order_items),
            items=prepare_items(order_items),
        )

        session.add(order)
        session.flush()

        build_json = order_serializer(order)
        session.commit()

    response.headers["Location"] = f"/orders/{build_json["id"]}"
    return build_json


@app.post("/order-items/calculate-total")
async def calculate_order_item_total(order_item: OrderItem):
    return { "total_cents": order_item.quantity * order_item.price_cents }


@app.post("/carts/calculate-total")
async def calculate_cart_total(order_items: OrderItems):
    return { "total_cents": calc_order_total(order_items) }
