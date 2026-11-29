from fastapi import APIRouter, Depends

from core.auth import actor, allow
from core.audit import record
from core.db import transaction
from core.records import scan
from domain import repair_orders_service as service
from domain.repair_orders_model import repair_orders
from domain.repair_orders_schemas import OpenOrder, CloseOrder

router = APIRouter()

@router.get('/repair_orders')
def list_repair_orders(user=Depends(actor)):
    with transaction() as conn:
        return scan(conn, repair_orders)


@router.post('/repair_orders/open-order')
def open_order(data: OpenOrder, user=Depends(actor)):
    allow(user, ('operator', 'reviewer'))
    with transaction() as conn:
        output = service.open_order(conn, user, data)
        record(conn, user, 'repair_orders.open_order')
        return output


@router.post('/repair_orders/close-order')
def close_order(data: CloseOrder, user=Depends(actor)):
    allow(user, ('reviewer',))
    with transaction() as conn:
        output = service.close_order(conn, user, data)
        record(conn, user, 'repair_orders.close_order')
        return output
