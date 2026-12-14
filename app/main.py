from typing import Annotated
from fastapi import FastAPI
from pydantic import AfterValidator, BaseModel, Strict

app = FastAPI()

@app.get("/")
async def root():
    return {"msg": "Hello World"}

# 1-вая итерация (можно сделать запрос через /docs)
# class Order(BaseModel):
#     quantity: int
#     price_cents: int

# @app.post("/order/quote/")
# async def create_item(quantity: int | None = None, price_cents: int | None = None):
#     try:
#         breakpoint()
#         order = Order(quantity=quantity, price_cents=price_cents)
#     except Exception:
#         return { "status": 422, "msg": "incorrect type"}
#     else:
#         if order.quantity <= 0 or order.price_cents < 0:
#             return { "status": "422", "msg": "quantity or price cents error"}

#         return { "status": "200", "total_price": order.quantity * order.price_cents }
#     finally:
#         print('finish')

# 2-вая итерация
def is_positive(value: int) -> int:
    if value < 0:
        raise ValueError(f'{value} is negative number')
    return value

def is_number(value: int) -> int:
    if value < 1:
        raise ValueError(f'{value} is not number')
    return value

class OrderQuote(BaseModel):
    quantity: Annotated[int, Strict, AfterValidator(is_number)]
    price_cents: Annotated[int, Strict,  AfterValidator(is_positive)]

# class OrderQuote(BaseModel):
#     quantity: int
#     price_cents: int

@app.post("/orders/quote")
async def calc_order_quote(order_quote: OrderQuote):
    return { "total_cents": order_quote.quantity * order_quote.price_cents }
