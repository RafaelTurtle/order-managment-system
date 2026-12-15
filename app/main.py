from typing import Annotated
from fastapi import FastAPI
from pydantic import BaseModel, Strict, Field

app = FastAPI()

# validation class
class OrderQuote(BaseModel):
    quantity: Annotated[int, Strict, Field(gt=0)]
    price_cents: Annotated[int, Strict,  Field(ge=0)]

class BatchOfOrderQuote(BaseModel):
    items: Annotated[list[OrderQuote], Strict, Field(min_length=1, max_length=50)]

# routes and handlers
@app.get("/")
async def root():
    return {"msg": "Hello World"}

@app.post("/orders/quote")
async def calc_order_quote(order_quote: OrderQuote):
    return { "total_cents": order_quote.quantity * order_quote.price_cents }

@app.post("/orders/quote/batch")
async def calc_order_quote_batchX(order_quote_batch: BatchOfOrderQuote):
    total_cents = sum(item.quantity * item.price_cents for item in order_quote_batch.items)
    return { "total_cents": total_cents }
