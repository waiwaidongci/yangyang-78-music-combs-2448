from datetime import datetime

from sqlalchemy import Boolean, ForeignKey, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from src.constants.enums import CheckoutStatus
from src.models.base import Base, UTC_DATETIME, utc_now


class Checkout(Base):
    """一次领样请求；同一台同一请求号只落一条，重试原样回放，不另开取样板。"""

    __tablename__ = 'checkouts'
    __table_args__ = (UniqueConstraint('station', 'request_id', name='uq_checkout_request'),)

    id: Mapped[int] = mapped_column(primary_key=True)
    run_id: Mapped[int] = mapped_column(ForeignKey('runs.id'), index=True)
    station: Mapped[str] = mapped_column(String(100))
    request_id: Mapped[str] = mapped_column(String(100))
    sample_code: Mapped[str] = mapped_column(String(64), index=True)
    status: Mapped[str] = mapped_column(String(16), default=CheckoutStatus.WAITING, index=True)
    # 排在谁后面：首次答复时定下，重试原样回放，不随后续易主而变化。
    holder_station: Mapped[str | None] = mapped_column(String(100), nullable=True)
    # 可取样的交接单号；只有拿到留样才有，重试沿用同一张。
    ticket: Mapped[str | None] = mapped_column(String(40), nullable=True, unique=True)
    created_at: Mapped[datetime] = mapped_column(UTC_DATETIME, default=utc_now)
    released_at: Mapped[datetime | None] = mapped_column(UTC_DATETIME, nullable=True)


class SampleShelf(Base):
    """架上的实物留样。一件留样同一时段至多一个持有人，行锁就是独占点。"""

    __tablename__ = 'sample_shelf'

    sample_code: Mapped[str] = mapped_column(String(64), primary_key=True)
    on_shelf: Mapped[bool] = mapped_column(Boolean, default=True)
    holder_checkout_id: Mapped[int | None] = mapped_column(
        ForeignKey('checkouts.id'), nullable=True, unique=True,
    )
    holder_station: Mapped[str | None] = mapped_column(String(100), nullable=True)
    acquired_at: Mapped[datetime | None] = mapped_column(UTC_DATETIME, nullable=True)
