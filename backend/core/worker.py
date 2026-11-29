import json
from pathlib import Path
from traceback import print_exc

from core.queueing import QUEUE, broker, current_epoch
from domain.learning import calculate

pulse = Path('/tmp/compute-heartbeat')

def stale(job):
    """停判后旧分析号失效：任务入队时代次落后于秤架当前代次即作废。"""
    epoch = current_epoch(job.get('gauge', ''))
    return epoch is not None and job.get('epoch', 0) < epoch

def serve():
    while True:
        broker.ping()
        pulse.touch()
        item = broker.blmove(QUEUE, f'{QUEUE}:processing', timeout=2, src='LEFT', dest='RIGHT')
        if item is None:
            continue
        job = json.loads(item)
        status = {'owner': job['owner'], 'input': job['input'], 'epoch': job.get('epoch', 0),
                  'gauge': job.get('gauge', '')}
        try:
            if stale(job):
                status.update(status='rejected', detail='秤架已停判，旧分析号失效，请重算')
            else:
                status.update(status='ready', result=calculate(job['input']))
        except ValueError as exc:
            status.update(status='rejected', detail=str(exc))
        except Exception:
            print_exc()
            status.update(status='rejected', detail='计算失败，请检查输入和 worker 日志')
        with broker.pipeline() as pipe:
            pipe.set(f'compute:{job["token"]}', json.dumps(status, allow_nan=False), ex=86400)
            pipe.lrem(f'{QUEUE}:processing', 1, item)
            pipe.execute()
        pulse.touch()

if __name__ == '__main__':
    for raw in broker.lrange(f'{QUEUE}:processing', 0, -1):
        with broker.pipeline() as pipe:
            pipe.lpush(QUEUE, raw)
            pipe.lrem(f'{QUEUE}:processing', 1, raw)
            pipe.execute()
    serve()
