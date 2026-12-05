"""Create an ongoing demo lesson without editing historical records. Synthetic data only."""
from datetime import timedelta, datetime
from backend.core import tx, one, rows
from backend.db import now
from backend.services import lesson_phase

with tx(True) as c:
    t=one(c,"SELECT t.* FROM classes t JOIN users u ON u.id=t.professor_id WHERE t.name='Fundamentos' AND t.active=1 AND u.active=1")
    if not t: raise SystemExit('Turma Fundamentos ativa não encontrada.')
    at=now()
    lessons=rows(c,"SELECT * FROM lessons WHERE professor_id=? AND status<>'Cancelada'",(t['professor_id'],))
    live=next((x for x in lessons if lesson_phase(x,at)=='live'),None)
    if live: print(f"Já existe aula em andamento: {live['id']}")
    else:
        start=at-timedelta(minutes=1)
        end=at+timedelta(minutes=59)
        if any(not x['confirmed'] and datetime.fromisoformat(x['starts'])<end and datetime.fromisoformat(x['starts'])+timedelta(minutes=x['duration'])>start for x in lessons):
            raise SystemExit('Existe conflito com outra aula. Não foi criada aula de demonstração.')
        lid=c.execute("INSERT INTO lessons(class_id,professor_id,starts,duration,status,kind) VALUES(?,?,?,60,'Agendada','Extra')",(t['id'],t['professor_id'],start.isoformat())).lastrowid
        print(f'Aula de demonstração em andamento: {lid} (até {end.isoformat()})')
