from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from src.constants.enums import CheckoutStatus, Decision, RunStatus
from src.models.base import Session, utc_now
from src.models.checkouts import Checkout, SampleShelf
from src.models.reviews import Review
from src.models.runs import Run
from src.services.audit import record
from src.services.errors import BusinessError


def ticket_for(checkout_id):
    return f'LY-{checkout_id:06d}'


def view(item):
    return {
        'checkout_id': item.id,
        'run_id': item.run_id,
        'station': item.station,
        'request_id': item.request_id,
        'sample_code': item.sample_code,
        'status': item.status,
        'ticket': item.ticket,
        'holder_station': item.holder_station if item.status == CheckoutStatus.WAITING else None,
        'created_at': item.created_at,
        'released_at': item.released_at,
    }


def _holder_name(db, sample_code):
    """当前持有人（尽力而为）。真正在抢的那台可能尚未提交，
    此时读不到名字，答复仍如实给出 waiting。"""
    shelf = db.scalar(select(SampleShelf).where(SampleShelf.sample_code == sample_code))
    return shelf.holder_station if shelf and shelf.holder_station else None


def _replay(db, station, request_id):
    item = db.scalar(
        select(Checkout).where(Checkout.station == station, Checkout.request_id == request_id)
    )
    return None if item is None else view(item)


def ensure_shelf(sample_code):
    """确保这件留样在架上。

    只有首次领某件留样才落架位，且单独用一个短事务提交放锁，
    避免首次落架的开销和锁卷进领样抢锁的主事务。重复落架视为已有。
    """
    with Session() as probe:
        if probe.scalar(select(SampleShelf.sample_code).where(SampleShelf.sample_code == sample_code)):
            return
    try:
        with Session.begin() as db:
            db.add(SampleShelf(sample_code=sample_code, on_shelf=True))
    except IntegrityError:
        pass


def _approved(db, run_id):
    run = db.get(Run, run_id)
    if run is None:
        raise BusinessError('计算单不存在', 404)
    if run.status != RunStatus.SUCCEEDED:
        raise BusinessError('计算单尚未完成，不能领样', 409)
    review = db.scalar(select(Review).where(Review.run_id == run_id))
    if review is not None and review.decision != Decision.APPROVED:
        raise BusinessError('计算单已打回，不能领样', 409)
    return run


def acquire(db, body, actor):
    """提交一次领样请求。

    同一台同一请求号重放原答复：归属不变，也不另开可取样的单子。
    新请求先落领样单，再用跳锁读抢占架子上的留样行：
    行被另一台锁着就立刻跳过、当场回 waiting（不排队等待）；
    抢到且无人持有才开可取样的交接单。
    同一请求号并发重复时，唯一约束触发 IntegrityError，由调用方回滚重试，
    重试时上面的重放分支会看到已提交的那条。
    """
    replayed = _replay(db, body.station, body.request_id)
    if replayed is not None:
        return replayed, False

    _approved(db, body.run_id)
    ensure_shelf(body.sample_code)

    item = Checkout(
        run_id=body.run_id, station=body.station, request_id=body.request_id,
        sample_code=body.sample_code, status=CheckoutStatus.WAITING,
    )
    db.add(item)
    db.flush()

    # SKIP LOCKED：行正被另一台领用时立即跳过而不是排队，答复因此有界。
    shelf = db.scalar(
        select(SampleShelf)
        .where(SampleShelf.sample_code == body.sample_code)
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    )
    if shelf is None or not shelf.on_shelf:
        if shelf is not None and not shelf.on_shelf:
            raise BusinessError('该留样不在架上', 409)
        record(db, actor, 'checkout.waiting', f'{item.id}:{body.sample_code}')
        item.holder_station = _holder_name(db, body.sample_code)
        return view(item), True
    if shelf.holder_checkout_id is None:
        shelf.holder_checkout_id = item.id
        shelf.holder_station = body.station
        shelf.acquired_at = utc_now()
        item.status = CheckoutStatus.GRANTED
        item.ticket = ticket_for(item.id)
        record(db, actor, 'checkout.granted', f'{item.id}:{body.sample_code}')
        return view(item), True
    record(db, actor, 'checkout.waiting', f'{item.id}:{body.sample_code}')
    item.holder_station = shelf.holder_station
    return view(item), True


def release(db, checkout_id, actor, station=None):
    """一盘做完，交回留样。重复交回幂等。

    带入台号时只允许该台交回自己领到的留样；不带台号视为工具员经手收回。
    """
    item = db.get(Checkout, checkout_id, with_for_update=True)
    if item is None:
        raise BusinessError('领样单不存在', 404)
    if item.status == CheckoutStatus.RELEASED:
        return view(item)
    if item.status != CheckoutStatus.GRANTED:
        raise BusinessError('尚未取得该留样，不能交回', 409)
    if station is not None and station != item.station:
        raise BusinessError('只有领到该留样的台能交回', 409)
    shelf = db.scalar(
        select(SampleShelf).where(SampleShelf.sample_code == item.sample_code).with_for_update()
    )
    if shelf is not None and shelf.holder_checkout_id == item.id:
        shelf.holder_checkout_id = None
        shelf.holder_station = None
        shelf.acquired_at = None
    item.status = CheckoutStatus.RELEASED
    item.released_at = utc_now()
    record(db, actor, 'checkout.released', f'{item.id}:{item.sample_code}')
    return view(item)


def lookup(db, checkout_id):
    item = db.get(Checkout, checkout_id)
    if item is None:
        raise BusinessError('领样单不存在', 404)
    return view(item)
