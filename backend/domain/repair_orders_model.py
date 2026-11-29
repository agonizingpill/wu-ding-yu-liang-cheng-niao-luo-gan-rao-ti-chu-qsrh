from sqlalchemy import CheckConstraint, Column, ForeignKey, JSON, String, Table

from core.db import metadata


repair_orders = Table('repair_orders', metadata,
    Column('code', String(64), primary_key=True),
    Column('gauge', String(160), ForeignKey('roof_gauges.code'), nullable=False),
    Column('reason', String(160), nullable=False),
    Column('state', String(160), nullable=False),
    Column('cross_windows', JSON, nullable=False),
    Column('tap_windows', JSON, nullable=False),
    Column('opened_by', String(100), nullable=False),
    Column('closed_by', String(100), nullable=True),
    CheckConstraint("state in ('检修中', '已销单')"),
)
