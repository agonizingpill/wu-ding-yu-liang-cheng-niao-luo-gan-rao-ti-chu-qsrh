import numpy as np

from core.queueing import bump_epoch
from core.records import get, insert, need, scan, update
from domain.roof_gauges_model import roof_gauges
from domain.weight_windows_model import weight_windows
from domain.repair_orders_model import repair_orders


def baseline_windows(conn, gauge, exclude_code=None):
    """同秤架可进基线的观测窗：仅『已登记』状态。

    串线窗（状态『串线窗』）与试敲窗（试敲记录只留存于检修单，不建观测窗）
    都不进基线。
    """
    return [x for x in scan(conn, weight_windows)
            if x['gauge'] == gauge and x['code'] != exclude_code and x['state'] == '已登记']


def open_order(conn, user, data):
    gauge = get(conn, roof_gauges, data.gauge, lock=True)
    need(not gauge['suspended'], '该秤架已停判，检修单尚未销单')
    # 同秤架不允许并存未销单检修单
    active = [x for x in scan(conn, repair_orders)
              if x['gauge'] == data.gauge and x['state'] == '检修中']
    need(not active, '该秤架已有未销单检修单')
    cross = []
    for window_code in dict.fromkeys(data.cross_windows):
        window = get(conn, weight_windows, window_code, lock=True)
        need(window['gauge'] == data.gauge, '串线窗必须属于本秤架')
        need(window['state'] == '已登记', '仅登记态观测窗可圈为串线窗')
        update(conn, weight_windows, window_code, state='串线窗')
        cross.append(window_code)
    epoch = gauge['epoch'] + 1
    # 停判与代次自增同事务写入；Redis 同步失败会抛错，整个开单事务回滚，保证一起生效
    update(conn, roof_gauges, data.gauge, suspended=True, epoch=epoch)
    row = insert(conn, repair_orders, code=data.code, gauge=data.gauge, reason=data.reason,
                 state='检修中', cross_windows=cross, tap_windows=[], opened_by=user['sub'])
    bump_epoch(data.gauge, epoch)
    return row


def close_order(conn, user, data):
    order = get(conn, repair_orders, data.code, lock=True)
    need(order['state'] == '检修中', '检修单已销单，无需重复操作')
    gauge = get(conn, roof_gauges, order['gauge'], lock=True)
    need(gauge['suspended'], '秤架未处于停判状态')
    taps = [x.model_dump() for x in data.taps]
    codes = [x['code'] for x in taps]
    need(len(set(codes)) == 3, '三次试敲须使用不同试敲窗号')
    matrix = np.asarray([x['probes'] for x in taps], dtype=float)
    need(np.isfinite(matrix).all(), '试敲读数须为有限数值')
    # 逐路试敲：每一路都应能单独响应，即三次试敲各自的主导通道互不重复
    leaders = [int(np.argmax(np.abs(row))) for row in matrix]
    need(len(set(leaders)) == 3, '逐路试敲未出现三路各自单独响应，不能销单')
    # 三路响应矩阵须可逆（满秩）：成比例串线时行列式为 0、秩不足 3
    need(int(np.linalg.matrix_rank(matrix)) >= 3,
         '试敲响应仍成比例，探头串线未排除，不能销单')
    update(conn, roof_gauges, order['gauge'], suspended=False)
    return update(conn, repair_orders, data.code, state='已销单',
                  tap_windows=taps, closed_by=user['sub'])
