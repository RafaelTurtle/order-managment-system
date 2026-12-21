from uuid import UUID, uuid7
from sqlalchemy import String, BIGINT
from sqlalchemy.orm import DeclarativeBase
from sqlalchemy.orm import Mapped
from sqlalchemy.orm import mapped_column
from sqlalchemy.dialects import postgresql

class Base(DeclarativeBase):
    pass

class Order(Base):
    __tablename__ = "order"

    id: Mapped[UUID] = mapped_column(
        primary_key=True,
        server_default=uuid7
    )
    status: Mapped[str] = mapped_column(String(250), default='created')
    total_cents: Mapped[BIGINT]
    items: Mapped[postgresql.JSONB]

    def __repr__(self) -> str:
        return f"Order(id={self.id!r}, status={self.status!r}, total_cents={self.total_cents!r}), items={self.items!r})"

from sqlalchemy.orm import Session

with Session(sync_engine) as session:
    order1 = Order(
        total_cents=933,
        items=[{"items": [
                        {"quantity": 2, "price_cents": 350},
                        {"quantity": 3, "price_cents": 10**9}
                    ]}],
    )

    session.add_all([order1])

    session.commit()
