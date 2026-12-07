"""Regras de negócio: turmas."""

from backend.core import fail, one, rows
from backend.db import audit


def class_list(c,prof=None):
    data=rows(c,'SELECT t.*,u.name professor,(SELECT COUNT(*) FROM enrollments e WHERE e.class_id=t.id AND e.active=1) enrolled FROM classes t JOIN users u ON t.professor_id=u.id'+(' WHERE t.professor_id=? AND t.active=1' if prof else '')+' ORDER BY t.name',(prof,) if prof else ())
    for t in data: t['schedules']=rows(c,'SELECT weekday,start,duration FROM schedules WHERE class_id=? ORDER BY weekday,start',(t['id'],))
    return data


def write_class(c,d,id=None):
    if not d.name.strip() or not one(c,"SELECT 1 FROM users WHERE id=? AND role='PROFESSOR' AND active=1",(d.professor_id,)): fail('Informe nome e professor ativo.')
    if len({(s.weekday,s.start) for s in d.schedules})!=len(d.schedules): fail('Horários duplicados.')
    if id:
        old=one(c,'SELECT * FROM classes WHERE id=?',(id,))
        if not old: fail('Turma não encontrada.',404)
        if old['professor_id']!=d.professor_id and one(c,'SELECT 1 FROM lessons WHERE class_id=?',(id,)): fail('Turma já possui aulas; mantenha o professor nesta POC.',409)
        if one(c,'SELECT COUNT(*) n FROM enrollments WHERE class_id=? AND active=1',(id,))['n']>d.capacity: fail('Capacidade menor que o total de matriculados.',409)
        c.execute('UPDATE classes SET name=?,level=?,age_group=?,capacity=?,professor_id=? WHERE id=?',(d.name.strip(),d.level,d.age_group,d.capacity,d.professor_id,id)); c.execute('DELETE FROM schedules WHERE class_id=?',(id,))
    else: id=c.execute('INSERT INTO classes(name,level,age_group,capacity,professor_id) VALUES(?,?,?,?,?)',(d.name.strip(),d.level,d.age_group,d.capacity,d.professor_id)).lastrowid
    c.executemany('INSERT INTO schedules(class_id,weekday,start,duration) VALUES(?,?,?,?)',[(id,s.weekday,s.start.strftime('%H:%M'),s.duration) for s in d.schedules]); return id


class GestaoTurmaService:
    @staticmethod
    def listar(c):
        return {'classes': class_list(c), 'professors': rows(c, "SELECT id,name FROM users WHERE role='PROFESSOR' AND active=1 ORDER BY name")}

    @staticmethod
    def criar(c,d,u):
        id = write_class(c, d)
        audit(c, u['id'], 'turma.criar', id)
        return {'id': id}

    @staticmethod
    def atualizar(c,id,d,u):
        write_class(c, d, id)
        audit(c, u['id'], 'turma.editar', id)
        return {'ok': True}

    @staticmethod
    def inativar(c,id,u):
        if not c.execute('UPDATE classes SET active=0 WHERE id=?', (id,)).rowcount:
            fail('Turma não encontrada.', 404)
        c.execute('UPDATE enrollments SET active=0 WHERE class_id=?', (id,))
        audit(c, u['id'], 'turma.inativar', id)
        return {'ok': True}
