from sqlalchemy import select

from core.queueing import submit, result, current_epoch
from core.records import get, insert, need, scan, update
from domain.roof_gauges_model import roof_gauges
from domain.weight_windows_model import weight_windows
from domain.artifact_flags_model import artifact_flags
from domain.rain_series_model import rain_series
from domain.learning import separable
from domain.repair_orders_service import baseline_windows


def decompose(conn, user, data):
    row=get(conn,weight_windows,data.window_code)
    gauge=get(conn,roof_gauges,row['gauge'])
    need(not gauge['suspended'],'秤架处于停判状态，请先在检修单完成试敲销单')
    history=baseline_windows(conn,row['gauge'],exclude_code=row['code'])
    need(len(history)>=30,'至少需要同秤架三十窗基线')
    # 串线时三路成比例，分解照样可能给分；分不出三路必须停判，禁止提交分析
    need(separable(history),'三路基线成比例无法区分，疑似探头串线，请停判并开检修单')
    return submit(user,{'target':row,'baseline':history},epoch=gauge['epoch'])


def classify_pulse(conn, user, data):
    run=result(user,data.token)
    target=get(conn,weight_windows,run['input']['target']['code'],lock=True)
    gauge=get(conn,roof_gauges,target['gauge'],lock=True)
    need(not gauge['suspended'],'秤架处于停判状态，旧分析结果不得签认')
    # 停判后旧分析号失效：修好重算前，晚回的旧分一律拒绝签认
    need(gauge['epoch']==run.get('epoch',0),'分析号已随停判失效，请重新分解后再签认')
    live_epoch=current_epoch(gauge['code'])
    need(live_epoch is None or live_epoch==run.get('epoch',0),'分析号已随停判失效，请重新分解后再签认')
    need(target['state']=='已登记','观测窗此前已有处置')
    need(data.action in ('保留','排除'),'选择保留或排除')
    metrics=run['result']
    if data.action=='排除':
        need(not target['protected'],'人工保留窗口禁止剔除')
        need(metrics['score']>metrics['cutoff'],'无足够残差证据剔除')
    row=insert(conn,artifact_flags,code=data.code,window_code=target['code'],score=metrics['score'],
        limit_value=metrics['cutoff'],action=data.action,token=data.token)
    update(conn,weight_windows,target['code'],state='脉冲排除' if data.action=='排除' else '人工保留')
    return row
