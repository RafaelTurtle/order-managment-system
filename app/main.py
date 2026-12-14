from fastapi import FastAPI
from pydantic import BaseModel
from fastapi.testclient import TestClient

app = FastAPI()

@app.get("/")
async def root():
    return {"message": "Hello World"}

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
class OrderQuote(BaseModel):
    quantity: int
    price_cents: int

@app.post("/order/quote/")
async def calc_order_quote(order_quote: OrderQuote):
    breakpoint()
    return order_quote.quantity * order_quote.price_cents

# тесты:
client = TestClient(app)

def test_read_main():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"msg": "Hello World"}