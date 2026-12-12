from fastapi import APIRouter, Depends
from sqlalchemy.exc import IntegrityError, OperationalError

from src.constants.enums import Role
from src.models.base import Session
from src.schemas.requests import CheckoutInput
from src.services import checkouts
from src.services.auth import current_user, roles
from src.services.errors import BusinessError

router = APIRouter(prefix='/api/checkouts', tags=['领样交接'])

RETRYABLE = (1213, 1205)  # MySQL 死锁 / 锁等待超时


@router.post('')
def acquire(body: CheckoutInput, user=Depends(roles(Role.ANALYST, Role.SUPERVISOR))):
    """领样请求先落单再抢架位；重复请求号并发时会撞唯一约束或死锁，
    回滚后用同一请求号再试，最终落到同一条领样单，归属不变。"""
    for attempt in range(4):
        try:
            with Session.begin() as db:
                item, _created = checkouts.acquire(db, body, user['sub'])
            return item
        except IntegrityError:
            if attempt == 3:
                raise
        except OperationalError as error:
            if error.orig.args[0] not in RETRYABLE or attempt == 3:
                raise
    raise BusinessError('领样请求繁忙，请重试', 503)


@router.get('/{checkout_id}')
def lookup(checkout_id: int, _user=Depends(current_user)):
    with Session() as db:
        return checkouts.lookup(db, checkout_id)


@router.put('/{checkout_id}/release')
def release(checkout_id: int, station: str | None = None,
            user=Depends(roles(Role.ANALYST, Role.SUPERVISOR))):
    with Session.begin() as db:
        return checkouts.release(db, checkout_id, user['sub'], station)
