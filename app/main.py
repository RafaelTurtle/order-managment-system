from uuid import UUID, uuid7
from sqlalchemy import create_engine
from typing import Annotated
from fastapi import FastAPI, status, Response, HTTPException
from pydantic import BaseModel, Strict, Field
from sqlalchemy import text

app = FastAPI()

# postgresql+psycopg://user:password@host:port/dbname[?key=value&key=value...]
# sync_engine = create_engine(
#     f"postgresql+psycopg://{environ["POSTGRES_USER"]}:{environ["POSTGRES_PASSWORD"]}@localhost/{environ["POSTGRES_DB"]}"    
# )

# postgresql+psycopg://user:password@host:port/dbname[?key=value&key=value...]
sync_engine = create_engine(
    f"postgresql+psycopg://postgres:postgres@localhost/order-managment-system"    
)

breakpoint()

database = {
    "order": {}
}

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


# routes and handlers
@app.get("/")
async def root():
    return {"msg": "Hello World"}


@app.get("/orders/{id}")
async def get_order(id: UUID):
    id = str(id)
    if id not in database["order"].keys():
        raise HTTPException(status_code=404, detail="Order not found")

    return database['order'][id]


@app.post("/orders", status_code=status.HTTP_201_CREATED)
async def create_order(response: Response, order_items: OrderItems):
    order_id = str(uuid7())
    response.headers["Location"] = f"/orders/{order_id}"

    database["order"][order_id] = {
        "id": order_id,
        "status": "created",
        "items": prepare_items(order_items),
        "total_cents": calc_order_total(order_items)
    }
    return database["order"][order_id]


@app.post("/order-items/calculate-total")
async def calculate_order_item_total(order_item: OrderItem):
    return { "total_cents": order_item.quantity * order_item.price_cents }


@app.post("/carts/calculate-total")
async def calculate_cart_total(order_items: OrderItems):
    return { "total_cents": calc_order_total(order_items) }
