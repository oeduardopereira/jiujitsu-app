from datetime import timedelta
from test_api import client, login
from backend.db import now
from backend.core import tx
from backend.services import lesson_phase

def test_phase_boundaries():
    t=now(); l={'starts':t.isoformat(),'duration':60,'confirmed':None,'status':'Agendada'}
    assert lesson_phase(l,t-timedelta(seconds=1))=='future'
    assert lesson_phase(l,t)=='live'
    assert lesson_phase(l,t+timedelta(minutes=59,seconds=59))=='live'
    assert lesson_phase(l,t+timedelta(minutes=60))=='past'
    assert lesson_phase({**l,'confirmed':t.isoformat()},t)=='past'
    assert lesson_phase({**l,'status':'Cancelada'},t)=='past'

def test_locked_attendance(client):
    login(client,'professor')
    with tx(True) as c:
        c.execute('UPDATE lessons SET starts=? WHERE id=9',((now()-timedelta(hours=2)).isoformat(),))
    p='/api/lessons/9/attendance'
    assert client.get(p).json()['students']==[]
    assert client.put(p,json={'present_ids':[4]}).status_code==409
    with tx(True) as c:
        c.execute('UPDATE lessons SET starts=? WHERE id=9',((now()+timedelta(hours=2)).isoformat(),))
    assert client.put(p,json={'present_ids':[4]}).status_code==409
    assert client.get(p).json()['lesson']['phase']=='future'
    with tx(True) as c:
        c.execute('UPDATE lessons SET starts=? WHERE id=9',((now()-timedelta(minutes=1)).isoformat(),))
    login(client,'ana')
    assert client.put(p,json={'present_ids':[4]}).status_code==403
