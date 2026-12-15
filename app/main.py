from typing import Annotated
from fastapi import FastAPI
from pydantic import BaseModel, Strict, Field

app = FastAPI()

database = {}

# validation class
class OrderItem(BaseModel):
    quantity: Annotated[int, Strict, Field(gt=0)]
    price_cents: Annotated[int, Strict,  Field(ge=0)]

class Cart(BaseModel):
    items: Annotated[list[OrderItem], Strict, Field(min_length=1, max_length=50)]

# routes and handlers
@app.get("/")
async def root():
    return {"msg": "Hello World"}

@app.post("/order-items/calculate-total")
async def calculate_order_item(order_item: OrderItem):
    return { "total_cents": order_item.quantity * order_item.price_cents }

@app.post("/carts/calculate-total")
async def calculate_cart(cart: Cart):
    total_cents = sum(item.quantity * item.price_cents for item in cart.items)
    return { "total_cents": total_cents }
