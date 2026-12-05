"""Business operations for the Sprint 4 use cases; controllers manage HTTP/auth/transactions."""

from datetime import date, datetime, timedelta

import re, secrets, logging

from .core import rows, one, fail

from .db import now, audit, password_hash, password_ok, BELTS

def manager_values(d, creating):
    cpf = re.sub('\\D', '', d.cpf)
    if not all((x.strip() for x in (d.name, d.username, d.email, d.phone, d.shift))) or len(cpf) != 11 or '@' not in d.email or (d.birth >= now().date()) or (d.hired < d.birth):
        fail('Confira os campos obrigatórios, CPF, e-mail e datas.')
    if (creating or d.password) and len(d.password) < 8:
        fail('A senha precisa ter pelo menos 8 caracteres.')
    return (d.name.strip(), d.username.strip(), d.email.strip().lower(), cpf, d.phone.strip(), str(d.birth), str(d.hired), d.salary_cents, d.shift.strip())

def next_rank(b, d):
    if b not in BELTS or not 0 <= d <= 4 or b == 'Preta':
        return None
    return (b, d + 1) if d < 4 else (BELTS[BELTS.index(b) + 1], 0)

def lesson(c, id, prof):
    l = one(c, 'SELECT l.*,t.name class_name FROM lessons l JOIN classes t ON t.id=l.class_id WHERE l.id=? AND l.professor_id=? AND t.professor_id=?', (id, prof, prof))
    if not l:
        fail('Aula não encontrada ou não autorizada.', 404)
    return l

def roster(c, l):
    if l['confirmed']:
        return rows(c, 'SELECT a.student_id id,u.name,a.present FROM attendance a JOIN users u ON u.id=a.student_id WHERE a.lesson_id=? ORDER BY u.name', (l['id'],))
    return rows(c, 'SELECT u.id,u.name,0 present FROM enrollments e JOIN users u ON u.id=e.student_id WHERE e.class_id=? AND e.active=1 AND u.active=1 ORDER BY u.name', (l['class_id'],))

def lesson_phase(l, at=None):
    at = at or now()
    start = datetime.fromisoformat(l['starts'])
    if l['confirmed'] or at >= start + timedelta(minutes=l['duration']):
        return 'past'
    if at < start:
        return 'future'
    return 'past' if l['status'] == 'Cancelada' else 'live'

def available(l):
    return lesson_phase(l) == 'live'

def lesson_summary(l, at=None):
    phase = lesson_phase(l, at)
    return {**l, 'phase': phase, 'available': phase == 'live'}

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

class GerenteService:
    @staticmethod
    def listar(c,q):
        return rows(c, "SELECT id,name,username,email,cpf,phone,birth,hired,salary_cents,shift,active FROM users WHERE role='GERENTE' AND (name LIKE ? OR username LIKE ?) ORDER BY name", ('%' + q + '%', '%' + q + '%'))

    @staticmethod
    def criar(c,d,u):
        v = manager_values(d, True)
        cur = c.execute("INSERT INTO users(name,username,email,cpf,phone,birth,hired,salary_cents,shift,password,role) VALUES(?,?,?,?,?,?,?,?,?,?,'GERENTE')", (*v, password_hash(d.password)))
        audit(c, u['id'], 'gerente.criar', cur.lastrowid)
        return {'id': cur.lastrowid}

    @staticmethod
    def atualizar(c,id,d,u):
        v = manager_values(d, False)
        if not c.execute("UPDATE users SET name=?,username=?,email=?,cpf=?,phone=?,birth=?,hired=?,salary_cents=?,shift=? WHERE id=? AND role='GERENTE'", (*v, id)).rowcount:
            fail('Gerente não encontrado.', 404)
        if d.password:
            c.execute('UPDATE users SET password=? WHERE id=?', (password_hash(d.password), id))
            c.execute('DELETE FROM sessions WHERE user_id=?', (id,))
        audit(c, u['id'], 'gerente.editar', id)
        return {'ok': True}

    @staticmethod
    def inativar(c,id,u):
        if not c.execute("UPDATE users SET active=0 WHERE id=? AND role='GERENTE'", (id,)).rowcount:
            fail('Gerente não encontrado.', 404)
        c.execute('DELETE FROM sessions WHERE user_id=?', (id,))
        audit(c, u['id'], 'gerente.inativar', id)
        return {'ok': True}

class MatriculaService:
    @staticmethod
    def listar(c):
        return {'students': rows(c, 'SELECT u.id,u.name,s.belt FROM students s JOIN users u ON u.id=s.id WHERE u.active=1 ORDER BY u.name'), 'classes': rows(c, 'SELECT c.id,c.name,c.capacity,(SELECT COUNT(*) FROM enrollments e WHERE e.class_id=c.id AND e.active=1) enrolled FROM classes c WHERE c.active=1 ORDER BY name'), 'enrollments': rows(c, 'SELECT e.id,u.name student,t.name class_name FROM enrollments e JOIN users u ON u.id=e.student_id JOIN classes t ON t.id=e.class_id WHERE e.active=1 ORDER BY t.name,u.name')}

    @staticmethod
    def matricular(c,d,u):
        t = one(c, 'SELECT * FROM classes WHERE id=? AND active=1', (d.class_id,))
        if not t or not one(c, 'SELECT s.id FROM students s JOIN users u ON u.id=s.id WHERE s.id=? AND u.active=1', (d.student_id,)):
            fail('Aluno ou turma inexistente/inativo.')
        if one(c, 'SELECT id FROM enrollments WHERE student_id=? AND class_id=? AND active=1', (d.student_id, d.class_id)):
            fail('Aluno já matriculado nesta turma.', 409)
        if c.execute('SELECT COUNT(*) FROM enrollments WHERE class_id=? AND active=1', (d.class_id,)).fetchone()[0] >= t['capacity']:
            fail('Turma sem vagas.', 409)
        c.execute('INSERT INTO enrollments(student_id,class_id) VALUES(?,?) ON CONFLICT(student_id,class_id) DO UPDATE SET active=1', (d.student_id, d.class_id))
        audit(c, u['id'], 'matricula.criar', f'{d.student_id}/{d.class_id}')
        return {'ok': True}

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

class ChamadaService:
    @staticmethod
    def listar_aulas(c,u):
        data = rows(c, 'SELECT l.*,t.name class_name FROM lessons l JOIN classes t ON t.id=l.class_id WHERE l.professor_id=? AND t.professor_id=? ORDER BY l.starts DESC', (u['id'], u['id']))
        at = now()
        return [lesson_summary(l, at) for l in data]

    @staticmethod
    def abrir(c,id,u):
        l = lesson(c, id, u['id'])
        summary = lesson_summary(l)
        return {'lesson': summary, 'students': roster(c, l) if summary['available'] or l['confirmed'] else [], 'available': summary['available']}

    @staticmethod
    def confirmar(c,id,d,u):
        l = lesson(c, id, u['id'])
        if not available(l):
            fail('Só é possível finalizar a chamada de uma aula em andamento.', 409)
        students = roster(c, l)
        ids = {x['id'] for x in students}
        present = set(d.present_ids)
        if not ids or not present <= ids or len(present) != len(d.present_ids):
            fail('Lista de alunos inválida.')
        for sid in ids:
            c.execute('INSERT INTO attendance VALUES(?,?,?) ON CONFLICT(lesson_id,student_id) DO UPDATE SET present=excluded.present', (id, sid, int(sid in present)))
        c.execute('UPDATE lessons SET confirmed=COALESCE(confirmed,?) WHERE id=?', (now().isoformat(), id))
        audit(c, u['id'], 'aula.finalizar', id)
        return {'present': len(present), 'absent': len(ids - present), 'eligible': [x['name'] for x in students if progress(c, x['id'])['eligible']]}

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

class AulaDAO:
    @staticmethod
    def consultar_semana(c, start, end):
        return rows(c, """SELECT l.id,l.class_id,c.name class_name,u.name professor,l.starts,l.duration,l.status,l.kind FROM lessons l JOIN classes c ON c.id=l.class_id JOIN users u ON u.id=l.professor_id WHERE c.active=1 AND substr(l.starts,1,10)>=? AND substr(l.starts,1,10)<? ORDER BY l.starts""", (str(start),str(end)))

class MatriculaDAO:
    @staticmethod
    def contar_inscritos_por_turma(c):
        return {r['class_id']: r['total'] for r in rows(c, "SELECT e.class_id,COUNT(*) total FROM enrollments e JOIN users u ON u.id=e.student_id WHERE e.active=1 AND u.active=1 GROUP BY e.class_id")}

class RegistroErroService:
    @staticmethod
    def registrar(operacao, status):
        logging.getLogger('tatame').warning('Operação %s retornou status %s', operacao, status)

class TurmaDAO:
    @staticmethod
    def listar_ativas(c):
        return rows(c,'SELECT c.id,c.name,c.level,c.age_group,u.name professor FROM classes c JOIN users u ON u.id=c.professor_id WHERE c.active=1 ORDER BY c.name')

class HorarioTurmaDAO:
    @staticmethod
    def listar(c, turma_id):
        return rows(c,'SELECT weekday,start,duration FROM schedules WHERE class_id=? ORDER BY weekday,start',(turma_id,))

from pydantic import BaseModel
class ResumoAulaDTO(BaseModel):
    id:int; class_id:int; class_name:str; professor:str; starts:str; duration:int; status:str; kind:str; enrolled:int
class ResumoTurmaDTO(BaseModel):
    id:int; name:str; level:str; age_group:str; professor:str; schedules:list[dict]
class AgendaService:
    @staticmethod
    def consultar_agenda(c, class_id=None, weekday=None, week=None):
        start=week or now().date(); start-=timedelta(days=start.weekday()); end=start+timedelta(days=7)
        data=AulaDAO.consultar_semana(c,start,end)
        counts=MatriculaDAO.contar_inscritos_por_turma(c)
        for a in data: a['enrolled']=counts.get(a['class_id'],0)
        return {'week':str(start),'lessons':[ResumoAulaDTO(**x) for x in data if (class_id is None or x['class_id']==class_id) and (weekday is None or datetime.fromisoformat(x['starts']).weekday()==weekday)]}
class TurmaService:
    @staticmethod
    def listar_turmas_ativas(c):
        data=TurmaDAO.listar_ativas(c)
        return [ResumoTurmaDTO(**t,schedules=HorarioTurmaDAO.listar(c,t['id'])) for t in data]
class AuthService:
    @staticmethod
    def autenticar(c, username, password):
        u=one(c,'SELECT * FROM users WHERE username=?',(username.strip(),))
        if not u or not password_ok(password,u['password']) or not u['active']: fail('Usuário ou senha inválidos.',401)
        token=secrets.token_urlsafe(32)
        c.execute('DELETE FROM sessions WHERE expires<=?',(now().isoformat(),))
        c.execute('INSERT INTO sessions VALUES(?,?,?)',(token,u['id'],(now()+timedelta(hours=8)).isoformat()))
        return token,{k:u[k] for k in ('id','name','username','role')}

