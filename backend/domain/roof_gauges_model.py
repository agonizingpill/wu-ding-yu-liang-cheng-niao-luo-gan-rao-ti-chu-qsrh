from sqlalchemy import Boolean, CheckConstraint, Column, Float, ForeignKey, Integer, JSON, String, Table

from core.db import metadata


roof_gauges = Table('roof_gauges', metadata,
    Column('code', String(64), primary_key=True),
    Column('building', String(160), nullable=False),
    Column('tared', Boolean, nullable=False),
    Column('window', String(160), nullable=False),
    # 探头串线停判：suspended 为停判标志，epoch 为分析代次，停判一次自增一次，旧分析号随之失效
    Column('suspended', Boolean, nullable=False, default=False),
    Column('epoch', Integer, nullable=False, default=0),
    CheckConstraint('epoch >= 0'),
)
