"""Read and save progress. The user always comes from the session, never from the request."""

from fastapi import APIRouter, HTTPException
from sqlalchemy import delete, func, select, tuple_
from sqlalchemy.dialects.postgresql import insert

from app import security
from app.accounts import CurrentUser
from app.config import get_settings
from app.db import Db
from app.models import ProgressItem
from app.schemas import ItemsIn, ItemsOut

router = APIRouter(prefix="/api/progress", tags=["progress"])


@router.get("")
def read(user: CurrentUser, db: Db) -> ItemsOut:
    rows = db.scalars(select(ProgressItem).where(ProgressItem.user_id == user.id)).all()
    return ItemsOut.model_validate({"items": rows}, from_attributes=True)


@router.patch("", status_code=204)
def save(body: ItemsIn, user: CurrentUser, db: Db) -> None:
    security.limit("save", str(user.id), 240, 60)
    latest = {(i.kind, i.key): i.value for i in body.items}  # the last one wins
    gone = [k for k, v in latest.items() if v is None]
    # A fixed order, so two requests at once cannot block each other.
    keep = sorted(((k, v) for k, v in latest.items() if v is not None), key=lambda x: x[0])
    if gone:
        db.execute(
            delete(ProgressItem).where(
                ProgressItem.user_id == user.id,
                tuple_(ProgressItem.kind, ProgressItem.key).in_(gone),
            )
        )
    if keep:
        rows = insert(ProgressItem).values(
            [{"user_id": user.id, "kind": k[0], "key": k[1], "value": v} for k, v in keep]
        )
        db.execute(
            rows.on_conflict_do_update(
                index_elements=["user_id", "kind", "key"],
                set_={"value": rows.excluded.value, "updated_at": func.now()},
            )
        )
        total = db.scalar(select(func.count()).where(ProgressItem.user_id == user.id))
        if total > get_settings().max_items_per_user:
            raise HTTPException(413, "This account has reached its storage limit.")
    db.commit()
