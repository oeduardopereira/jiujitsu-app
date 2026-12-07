"""Regras de negócio: graduacao."""

from backend.core import fail, one, rows
from backend.db import BELTS, audit, now


def next_rank(b, d):
    if b not in BELTS or not 0 <= d <= 4 or b == 'Preta':
        return None
    return (b, d + 1) if d < 4 else (BELTS[BELTS.index(b) + 1], 0)


def progress(c, sid):
    s = one(c, 'SELECT s.*,u.name,u.active FROM students s JOIN users u ON u.id=s.id WHERE s.id=?', (sid,))
    if not s:
        fail('Aluno não encontrado.', 404)
    last = one(c, 'SELECT created FROM graduations WHERE student_id=? ORDER BY id DESC LIMIT 1', (sid,))
    since = last['created'] if last else s['started']
    attendance = rows(c, 'SELECT a.lesson_id FROM attendance a JOIN lessons l ON l.id=a.lesson_id WHERE a.student_id=? AND a.present=1 AND l.starts>=? AND l.status<>?', (sid, since, 'Cancelada'))
    overdue = bool(one(c, "SELECT 1 FROM invoices WHERE student_id=? AND status='Em atraso'", (sid,)))
    rule = one(c, 'SELECT min_sessions FROM rules WHERE belt=? AND degree=?', (s['belt'], s['degree']))
    nxt = next_rank(s['belt'], s['degree'])
    n = rule['min_sessions'] if rule else None
    return {**s, 'count': len(attendance), 'required': n, 'overdue': overdue, 'eligible': bool(s['active'] and nxt and n and (len(attendance) >= n) and (not overdue)), 'next': nxt, 'lesson_ids': [a['lesson_id'] for a in attendance]}


def professor_student(c, sid, prof):
    if not one(c, 'SELECT 1 FROM enrollments e JOIN classes t ON t.id=e.class_id JOIN users u ON u.id=e.student_id WHERE e.student_id=? AND e.active=1 AND t.active=1 AND t.professor_id=? AND u.active=1', (sid, prof)):
        fail('Aluno não pertence às suas turmas ativas.', 403)


class RegraGraduacaoService:
    @staticmethod
    def listar(c):
        return rows(c, 'SELECT * FROM rules ORDER BY rowid')

    @staticmethod
    def salvar(c,d,u):
        if not next_rank(d.belt, d.degree):
            fail('Transição inválida.')
        c.execute('INSERT INTO rules VALUES(?,?,?) ON CONFLICT(belt,degree) DO UPDATE SET min_sessions=excluded.min_sessions', (d.belt, d.degree, d.min_sessions))
        audit(c, u['id'], 'regra.editar', d.model_dump())
        return {'ok': True}


class GraduacaoService:
    @staticmethod
    def listar(c,u):
        students = rows(c, 'SELECT DISTINCT e.student_id FROM enrollments e JOIN classes t ON t.id=e.class_id JOIN users u ON u.id=e.student_id WHERE e.active=1 AND t.active=1 AND t.professor_id=? AND u.active=1', (u['id'],))
        data = [progress(c, s['student_id']) for s in students]
        return {'students': data, 'history': rows(c, 'SELECT g.*,u.name student FROM graduations g JOIN users u ON u.id=g.student_id WHERE g.professor_id=? ORDER BY g.id DESC', (u['id'],))}

    @staticmethod
    def conceder(c,d,u):
        professor_student(c, d.student_id, u['id'])
        p = progress(c, d.student_id)
        if (p['belt'], p['degree']) != (d.expected_belt, d.expected_degree):
            fail('Graduação mudou. Atualize a lista.', 409)
        if not p['next']:
            fail('Aluno já está na faixa máxima.')
        if d.exceptional:
            if not d.reason.strip():
                fail('Justificativa obrigatória.')
            if d.target not in ('next', 'belt'):
                fail('Tipo inválido.')
            nxt = (BELTS[BELTS.index(p['belt']) + 1], 0) if d.target == 'belt' else tuple(p['next'])
        else:
            if not p['eligible']:
                fail('Aluno não atende aos critérios regulares.', 409)
            nxt = tuple(p['next'])
        cur = c.execute('INSERT INTO graduations(student_id,professor_id,old_belt,old_degree,new_belt,new_degree,kind,reason,created) VALUES(?,?,?,?,?,?,?,?,?)', (d.student_id, u['id'], p['belt'], p['degree'], *nxt, 'Excepcional' if d.exceptional else 'Normal', d.reason.strip() if d.exceptional else '', now().isoformat()))
        if not d.exceptional:
            c.executemany('INSERT INTO graduation_attendance VALUES(?,?,?)', [(cur.lastrowid, lid, d.student_id) for lid in p['lesson_ids']])
        c.execute('UPDATE students SET belt=?,degree=? WHERE id=?', (*nxt, d.student_id))
        audit(c, u['id'], 'graduacao.conceder', cur.lastrowid)
        return {'belt': nxt[0], 'degree': nxt[1]}
