from uuid import UUID, uuid7
from sqlalchemy import String, BigInteger
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.dialects import postgresql


class Base(DeclarativeBase):
    pass


class Order(Base):
    __tablename__ = "orders"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        default=uuid7
    )
    status: Mapped[str] = mapped_column(String(250), default='created')
    total_cents: Mapped[int] = mapped_column(BigInteger)
    items: Mapped[list[dict[str, int]]] = mapped_column(postgresql.JSONB)

    # def build_json(self) -> dict:
    #     return {
    #         "id": str(self.id),
    #         "status": self.status,
    #         "items": self.items,
    #         "total_cents": self.total_cents
    #     }

    def __repr__(self) -> str:
        return f"Order(id={self.id!r}, status={self.status!r}, total_cents={self.total_cents!r}, items={self.items!r})"

# with Session(sync_engine) as session:
#     order1 = Order(
#         total_cents=933,
#         items=[
#             {"quantity": 2, "price_cents": 350},
#             {"quantity": 3, "price_cents": 10**9}
#         ],
#     )
