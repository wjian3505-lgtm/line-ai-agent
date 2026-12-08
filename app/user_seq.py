"""每個 LINE 帳號自己的編號。

資料庫 id 仍是整張表的流水號，畫面上的 #編號用 seq。
同一個人的號碼各自往下加，刪掉的號碼不回收。
"""
from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from .models import UserSeqCounter


def month_key(when) -> str:
    return when.strftime("%Y-%m")


def next_expense_seq(session: Session, user_id: str, when) -> tuple[int, str]:
    """記帳編號每月從 1 排。已有資料的月份沿用該月最大號，不重編舊紀錄。"""
    from .models import Expense

    key = month_key(when)
    bucket = f"expenses:{key}"
    row = session.scalar(
        select(UserSeqCounter).where(
            UserSeqCounter.user_id == user_id,
            UserSeqCounter.bucket == bucket,
        )
    )
    if row is None:
        current = session.scalar(
            select(func.max(Expense.seq)).where(
                Expense.user_id == user_id,
                Expense.seq_month == key,
            )
        )
        row = UserSeqCounter(user_id=user_id, bucket=bucket, last_seq=int(current or 0))
        session.add(row)
        session.flush()
    row.last_seq = int(row.last_seq) + 1
    session.flush()
    return int(row.last_seq), key


def find_expense_in_month(session: Session, user_id: str, seq: int, when):
    from .models import Expense

    return session.scalar(
        select(Expense).where(
            Expense.user_id == user_id,
            Expense.seq == int(seq),
            Expense.seq_month == month_key(when),
        )
    )


def next_seq(session: Session, model, user_id: str) -> int:
    bucket = model.__tablename__
    row = session.scalar(
        select(UserSeqCounter).where(
            UserSeqCounter.user_id == user_id,
            UserSeqCounter.bucket == bucket,
        )
    )
    if row is None:
        current = session.scalar(select(func.max(model.seq)).where(model.user_id == user_id))
        row = UserSeqCounter(user_id=user_id, bucket=bucket, last_seq=int(current or 0))
        session.add(row)
        session.flush()
    row.last_seq = int(row.last_seq) + 1
    session.flush()
    return int(row.last_seq)


def find_by_seq(session: Session, model, user_id: str, seq: int):
    return session.scalar(
        select(model).where(model.user_id == user_id, model.seq == int(seq))
    )


def show_no(row) -> int:
    seq = getattr(row, "seq", None)
    if seq is None:
        return int(row.id)
    return int(seq)
