"""Additional academic MVP use cases, using the existing transaction/auth helpers."""
from .main import app, tx, user, rows, one, fail, progress, professor_student, now, audit, password_hash, BELTS, Enrollment
from .db import TZ
from fastapi import Request
from pydantic import BaseModel, Field
from datetime import date, datetime, timedelta, time
import re, calendar
from typing import Literal

MANAGEMENT=('ADMIN','GERENTE')
def upgrade():
    with tx(True) as c:
        for table,columns in {'users':{'belt':"TEXT NOT NULL DEFAULT 'Preta'"},'students':{'monthly_cents':'INTEGER NOT NULL DEFAULT 9000','due_day':'INTEGER NOT NULL DEFAULT 10','guardian_name':"TEXT NOT NULL DEFAULT ''",'guardian_phone':"TEXT NOT NULL DEFAULT ''"},'invoices':{'amount_cents':'INTEGER NOT NULL DEFAULT 9000','competence':"TEXT NOT NULL DEFAULT ''",'due':"TEXT NOT NULL DEFAULT ''"}}.items():
            existing={r[1] for r in c.execute(f'PRAGMA table_info({table})')}
            for col,definition in columns.items():
                if col not in existing: c.execute(f'ALTER TABLE {table} ADD COLUMN {col} {definition}')
        c.execute('CREATE TABLE IF NOT EXISTS academy(id INTEGER PRIMARY KEY CHECK(id=1),name TEXT NOT NULL,address TEXT NOT NULL,logo TEXT NOT NULL,provider TEXT NOT NULL)')
        c.execute("INSERT OR IGNORE INTO academy VALUES(1,'Jiu-Jitsu UFSCar','São Carlos, SP','','Simulador local')")
        c.execute('CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY,invoice_id INTEGER NOT NULL UNIQUE REFERENCES invoices(id),method TEXT NOT NULL,paid_date TEXT NOT NULL,actor INTEGER NOT NULL REFERENCES users(id),source TEXT NOT NULL,created TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL REFERENCES students(id),class_id INTEGER NOT NULL REFERENCES classes(id),status TEXT NOT NULL,created TEXT NOT NULL,decided_by INTEGER REFERENCES users(id))')
        c.execute('CREATE TABLE IF NOT EXISTS payment_attempts(id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL REFERENCES invoices(id), attempt INTEGER NOT NULL, method TEXT NOT NULL, outcome TEXT NOT NULL, created TEXT NOT NULL, UNIQUE(invoice_id,attempt))')
        today=now().date(); previous=today.replace(day=1)-timedelta(days=1)
        for f in rows(c,"SELECT * FROM invoices WHERE competence='' ORDER BY id"):
            m=previous if f['status'] in ('Paga','Em atraso') else today
            due=m.replace(day=min(10,calendar.monthrange(m.year,m.month)[1]))
            c.execute('UPDATE invoices SET competence=?,due=? WHERE id=?',(m.strftime('%Y-%m'),str(due),f['id']))
        # An additional current open invoice for Ana, only on first upgrade.
        if not one(c,"SELECT 1 FROM audit WHERE action='mvp.v2.seed'"):
            sid=one(c,"SELECT id FROM users WHERE username='ana'")
            if sid:
                due=today.replace(day=min(28,calendar.monthrange(today.year,today.month)[1]))
                if not one(c,'SELECT 1 FROM invoices WHERE student_id=? AND competence=?',(sid['id'],today.strftime('%Y-%m'))):
                    c.execute("INSERT INTO invoices(student_id,status,amount_cents,competence,due) VALUES(?,'Pendente',9000,?,?)",(sid['id'],today.strftime('%Y-%m'),str(due)))
            audit(c,None,'mvp.v2.seed','Dados complementares')

class Academy(BaseModel):
    name:str; address:str; logo:str=''; provider:str='Simulador local'

class Person(BaseModel):
    name:str; username:str; email:str; cpf:str; password:str=''; phone:str=''; birth:date; hired:date|None=None; salary_cents:int=Field(default=0,ge=0); belt:str='Branca'; degree:int=Field(default=0,ge=0,le=4); monthly_cents:int=Field(default=9000,ge=0); due_day:int=Field(default=10,ge=1,le=28); guardian_name:str=''; guardian_phone:str=''
def person_values(d,role,creating):
    cpf=re.sub(r'\D','',d.cpf); today=now().date()
    if not all(x.strip() for x in (d.name,d.username,d.email)) or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',d.email.strip()) or len(cpf)!=11 or d.birth>=today or d.belt not in BELTS: fail('Confira nome, usuário, CPF, e-mail, nascimento e faixa.')
    if (creating or d.password) and len(d.password)<8: fail('A senha precisa ter pelo menos 8 caracteres.')
    if role=='PROFESSOR' and (not d.phone.strip() or not d.hired or d.hired<d.birth or d.hired>today): fail('Informe telefone e data de admissão válida.')
    age=today.year-d.birth.year-((today.month,today.day)<(d.birth.month,d.birth.day))
    if role=='ALUNO' and age<18 and not (d.guardian_name.strip() and d.guardian_phone.strip()): fail('Menor de idade precisa de nome e telefone do responsável.')
    return (d.name.strip(),d.username.strip(),d.email.strip().lower(),cpf,d.phone.strip(),str(d.birth),str(d.hired or ''),d.salary_cents,d.belt)

def role_for(kind):
    if kind not in ('students','professors'): fail('Cadastro não encontrado.',404)
    return 'ALUNO' if kind=='students' else 'PROFESSOR'

class Schedule(BaseModel):
    weekday:int=Field(ge=0,le=6); start:time; duration:int=Field(gt=0,le=360)
class ClassData(BaseModel):
    name:str; level:Literal['Iniciante','Intermediário','Avançado']; age_group:Literal['Infantil','Juvenil','Adulto']; capacity:int=Field(gt=0,le=1000); professor_id:int; schedules:list[Schedule]=Field(min_length=1)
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
class LessonData(BaseModel):
    class_id:int; day:date; start:time; duration:int=Field(gt=0,le=360); kind:Literal['Regular','Extra']='Regular'

def invoice_list(c,sid=None):
    return rows(c,'SELECT f.*,u.name student,p.method,p.paid_date,p.source,(SELECT method FROM payment_attempts WHERE invoice_id=f.id ORDER BY attempt DESC LIMIT 1) attempt_method,(SELECT COUNT(*) FROM payment_attempts a WHERE a.invoice_id=f.id) attempts FROM invoices f JOIN users u ON f.student_id=u.id LEFT JOIN payments p ON p.invoice_id=f.id'+(' WHERE f.student_id=?' if sid else '')+' ORDER BY f.due DESC,f.id DESC',(sid,) if sid else ())
class Payment(BaseModel):
    method:Literal['PIX','Boleto','Cartão','Dinheiro']; paid_date:date|None=None; outcome:Literal['success','failure']='success'

def pay(c,id,u,d,manual):
    f=one(c,'SELECT * FROM invoices WHERE id=?',(id,))
    if not f or (not manual and f['student_id']!=u['id']): fail('Fatura não encontrada.',404)
    if f['status']=='Paga': fail('Fatura indisponível para pagamento.',409)
    if not manual and d.method=='Dinheiro': fail('Escolha PIX, boleto ou cartão.')
    if manual and (not d.paid_date or d.paid_date>now().date()): fail('Informe uma data de pagamento válida.')
    if not manual:
        last=one(c,'SELECT * FROM payment_attempts WHERE invoice_id=? ORDER BY attempt DESC LIMIT 1',(id,))
        attempt=last['attempt']+1 if last else 1
        if f['status']=='Em confirmação' and (not last or attempt>3): fail('Aguardando regularização manual.',409)
        method=last['method'] if last else d.method
        if method!=d.method: fail('Mantenha a forma de pagamento original.')
        c.execute('INSERT INTO payment_attempts(invoice_id,attempt,method,outcome,created) VALUES(?,?,?,?,?)',(id,attempt,method,d.outcome,now().isoformat()))
        if d.outcome=='failure':
            c.execute("UPDATE invoices SET status='Em confirmação' WHERE id=?",(id,))
            audit(c,u['id'],'pagamento.simulado.falha',f'{id}/{attempt}')
            if attempt==3: audit(c,u['id'],'pagamento.simulado.aviso',id)
            return {'ok':True,'status':'Em confirmação','attempt':attempt}
    c.execute('INSERT INTO payments(invoice_id,method,paid_date,actor,source,created) VALUES(?,?,?,?,?,?)',(id,d.method,str(d.paid_date if manual else now().date()),u['id'],'Manual' if manual else 'Simulado',now().isoformat())); c.execute("UPDATE invoices SET status='Paga' WHERE id=?",(id,)); audit(c,u['id'],'pagamento.manual' if manual else 'pagamento.simulado',id); return {'ok':True,'status':'Paga'}
class RequestData(BaseModel): class_id:int

def check_enroll(c,sid,tid):
    t=one(c,'SELECT * FROM classes WHERE id=? AND active=1',(tid,))
    if not t or not one(c,'SELECT 1 FROM students s JOIN users u ON u.id=s.id WHERE s.id=? AND u.active=1',(sid,)): fail('Aluno ou turma inativo/inexistente.')
    if one(c,'SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND active=1',(sid,tid)): fail('Aluno já matriculado.',409)
    if one(c,'SELECT COUNT(*) n FROM enrollments WHERE class_id=? AND active=1',(tid,))['n']>=t['capacity']: fail('Turma sem vagas.',409)
class Decision(BaseModel): approve:bool


class AcademiaService:
    @staticmethod
    def consultar(c):
        return one(c, 'SELECT name,address,logo FROM academy WHERE id=1')

    @staticmethod
    def atualizar(c,d,u):
        if not d.name.strip() or not d.address.strip():
            fail('Informe nome e endereço.')
        if len(d.logo) > 12:
            fail('Use até 12 caracteres para o símbolo da academia.')
        c.execute('UPDATE academy SET name=?,address=?,logo=?,provider=? WHERE id=1', (d.name.strip(), d.address.strip(), d.logo.strip(), 'Simulador local'))
        audit(c, u['id'], 'academia.editar', 1)
        return {'ok': True}

class CadastroPessoaService:
    @staticmethod
    def listar(c,kind,q):
        role = role_for(kind)
        data = rows(c, 'SELECT id,name,username,email,cpf,phone,birth,hired,salary_cents,belt,active FROM users WHERE role=? AND (name LIKE ? OR username LIKE ?) ORDER BY name', (role, '%' + q + '%', '%' + q + '%'))
        if role == 'ALUNO':
            for p in data:
                p.update(one(c, 'SELECT belt,degree,monthly_cents,due_day,guardian_name,guardian_phone FROM students WHERE id=?', (p['id'],)))
        return data

    @staticmethod
    def criar(c,kind,d,u):
        role = role_for(kind)
        vals = person_values(d, role, True)
        cur = c.execute('INSERT INTO users(name,username,email,cpf,phone,birth,hired,salary_cents,belt,password,role) VALUES(?,?,?,?,?,?,?,?,?,?,?)', (*vals, password_hash(d.password), role))
        sid = cur.lastrowid
        if role == 'ALUNO':
            c.execute('INSERT INTO students(id,belt,degree,started,monthly_cents,due_day,guardian_name,guardian_phone) VALUES(?,?,?,?,?,?,?,?)', (sid, d.belt, d.degree, now().isoformat(), d.monthly_cents, d.due_day, d.guardian_name.strip(), d.guardian_phone.strip()))
            today = now().date()
            due = today.replace(day=d.due_day)
            c.execute('INSERT INTO invoices(student_id,status,amount_cents,competence,due) VALUES(?,?,?,?,?)', (sid, 'Em atraso' if due < today else 'Pendente', d.monthly_cents, today.strftime('%Y-%m'), str(due)))
        audit(c, u['id'], kind + '.criar', sid)
        return {'id': sid}

    @staticmethod
    def atualizar(c,kind,sid,d,u):
        role = role_for(kind)
        old = one(c, 'SELECT * FROM users WHERE id=? AND role=?', (sid, role))
        if not old:
            fail('Cadastro não encontrado.', 404)
        vals = person_values(d, role, False)
        if role == 'PROFESSOR' and old['salary_cents'] != d.salary_cents:
            c.execute('INSERT INTO salary_history(professor_id,old_cents,new_cents,actor,created) VALUES(?,?,?,?,?)',(sid,old['salary_cents'],d.salary_cents,u['id'],now().isoformat()))
        c.execute('UPDATE users SET name=?,username=?,email=?,cpf=?,phone=?,birth=?,hired=?,salary_cents=?,belt=? WHERE id=?', (*vals, sid))
        if role == 'ALUNO':
            c.execute('UPDATE students SET monthly_cents=?,due_day=?,guardian_name=?,guardian_phone=? WHERE id=?', (d.monthly_cents, d.due_day, d.guardian_name.strip(), d.guardian_phone.strip(), sid))
        if d.password:
            c.execute('UPDATE users SET password=? WHERE id=?', (password_hash(d.password), sid))
            c.execute('DELETE FROM sessions WHERE user_id=?', (sid,))
        audit(c, u['id'], kind + '.editar', sid)
        return {'ok': True}

    @staticmethod
    def inativar(c,kind,sid,u):
        role = role_for(kind)
        if role == 'PROFESSOR' and one(c, 'SELECT 1 FROM classes WHERE professor_id=? AND active=1', (sid,)):
            fail('Professor responsável por turma ativa.', 409)
        if not c.execute('UPDATE users SET active=0 WHERE id=? AND role=?', (sid, role)).rowcount:
            fail('Cadastro não encontrado.', 404)
        if role == 'ALUNO':
            c.execute('UPDATE enrollments SET active=0 WHERE student_id=?', (sid,))
        c.execute('DELETE FROM sessions WHERE user_id=?', (sid,))
        audit(c, u['id'], kind + '.inativar', sid)
        return {'ok': True}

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

class AgendamentoService:
    @staticmethod
    def listar_turmas(c,u):
        return class_list(c, u['id'])

    @staticmethod
    def agendar(c,d,u):
        t = one(c, 'SELECT * FROM classes WHERE id=? AND active=1 AND professor_id=?', (d.class_id, u['id']))
        if not t:
            fail('Turma não autorizada.', 403)
        dt = datetime.combine(d.day, d.start, TZ)
        end = dt + timedelta(minutes=d.duration)
        if dt <= now():
            fail('Escolha um horário futuro.')
        if d.kind == 'Regular' and (not one(c, 'SELECT 1 FROM schedules WHERE class_id=? AND weekday=? AND start=?', (d.class_id, d.day.weekday(), d.start.strftime('%H:%M')))):
            fail('Aula regular deve coincidir com a grade da turma.')
        for l in rows(c, "SELECT starts,duration FROM lessons WHERE professor_id=? AND status<>'Cancelada'", (u['id'],)):
            other = datetime.fromisoformat(l['starts'])
            if dt < other + timedelta(minutes=l['duration']) and other < end:
                fail('Conflito de horário com outra aula.', 409)
        if d.kind == 'Regular' and one(c, "SELECT 1 FROM lessons WHERE class_id=? AND starts=? AND kind='Regular'", (d.class_id, dt.isoformat())):
            fail('Aula regular já cadastrada.', 409)
        id = c.execute("INSERT INTO lessons(class_id,professor_id,starts,duration,status,kind) VALUES(?,?,?,?,'Agendada',?)", (d.class_id, u['id'], dt.isoformat(), d.duration, d.kind)).lastrowid
        audit(c, u['id'], 'aula.agendar', id)
        return {'id': id}

class PortalAlunoService:
    @staticmethod
    def consultar(c,u):
        sid = u['id']
        p = progress(c, sid)
        classes = [t for t in class_list(c) if t['active'] and one(c, 'SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND active=1', (sid, t['id']))]
        return {'progress': {k: p[k] for k in ('belt', 'degree', 'count', 'required', 'overdue', 'eligible', 'next')}, 'classes': classes, 'available_classes': [t for t in class_list(c) if t['active'] and t['enrolled'] < t['capacity'] and (t['id'] not in {a['id'] for a in classes})], 'invoices': invoice_list(c, sid), 'history': rows(c, 'SELECT g.new_belt,g.new_degree,g.kind,g.created,u.name professor FROM graduations g JOIN users u ON g.professor_id=u.id WHERE student_id=? ORDER BY g.id DESC', (sid,)), 'attendance': rows(c, 'SELECT l.starts,t.name class_name,a.present FROM attendance a JOIN lessons l ON l.id=a.lesson_id JOIN classes t ON l.class_id=t.id WHERE a.student_id=? ORDER BY l.starts DESC LIMIT 10', (sid,)), 'lessons': rows(c, 'SELECT l.starts,l.status,t.name class_name FROM lessons l JOIN classes t ON t.id=l.class_id JOIN enrollments e ON e.class_id=t.id WHERE e.student_id=? AND e.active=1 AND t.active=1 AND l.starts>=? ORDER BY l.starts LIMIT 12', (sid, now().isoformat())), 'requests': rows(c, 'SELECT r.id,r.status,r.created,t.name class_name FROM requests r JOIN classes t ON t.id=r.class_id WHERE student_id=? ORDER BY r.id DESC', (sid,))}

class PagamentoService:
    @staticmethod
    def listar_faturas(c):
        return invoice_list(c)

    @staticmethod
    def simular(c,id,d,u):
        return pay(c, id, u, d, False)

    @staticmethod
    def registrar_manual(c,id,d,u):
        return pay(c, id, u, d, True)

class SolicitacaoService:
    @staticmethod
    def solicitar(c,d,u):
        check_enroll(c, u['id'], d.class_id)
        if one(c, "SELECT 1 FROM requests WHERE student_id=? AND class_id=? AND status='Pendente'", (u['id'], d.class_id)):
            fail('Solicitação já pendente.', 409)
        c.execute("INSERT INTO requests(student_id,class_id,status,created) VALUES(?,?,'Pendente',?)", (u['id'], d.class_id, now().isoformat()))
        return {'ok': True}

    @staticmethod
    def listar(c):
        return rows(c, 'SELECT r.*,u.name student,t.name class_name FROM requests r JOIN users u ON r.student_id=u.id JOIN classes t ON r.class_id=t.id ORDER BY r.id DESC')

    @staticmethod
    def decidir(c,id,d,u):
        r = one(c, 'SELECT * FROM requests WHERE id=?', (id,))
        if not r or r['status'] != 'Pendente':
            fail('Solicitação não está pendente.', 409)
        if d.approve:
            check_enroll(c, r['student_id'], r['class_id'])
            c.execute('INSERT INTO enrollments(student_id,class_id) VALUES(?,?) ON CONFLICT(student_id,class_id) DO UPDATE SET active=1', (r['student_id'], r['class_id']))
        c.execute('UPDATE requests SET status=?,decided_by=? WHERE id=?', ('Aprovada' if d.approve else 'Recusada', u['id'], id))
        audit(c, u['id'], 'solicitacao.decidir', id)
        return {'ok': True}

class EncerramentoMatriculaService:
    @staticmethod
    def encerrar(c,id,u):
        if not c.execute('UPDATE enrollments SET active=0 WHERE id=? AND active=1', (id,)).rowcount:
            fail('Matrícula não encontrada.', 404)
        audit(c, u['id'], 'matricula.encerrar', id)
        return {'ok': True}

class AcademiaController:
    @staticmethod
    @app.get('/api/academy')
    def consultar():
        with tx() as c:
            return AcademiaService.consultar(c)

    @staticmethod
    @app.put('/api/academy')
    def atualizar(d: Academy, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return AcademiaService.atualizar(c, d, u)

class CadastroPessoaController:
    @staticmethod
    @app.get('/api/people/{kind}')
    def listar(kind: str, request: Request, q: str=''):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return CadastroPessoaService.listar(c, kind, q)

    @staticmethod
    @app.post('/api/people/{kind}', status_code=201)
    def criar(kind: str, d: Person, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return CadastroPessoaService.criar(c, kind, d, u)

    @staticmethod
    @app.put('/api/people/{kind}/{sid}')
    def atualizar(kind: str, sid: int, d: Person, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return CadastroPessoaService.atualizar(c, kind, sid, d, u)

    @staticmethod
    @app.delete('/api/people/{kind}/{sid}')
    def inativar(kind: str, sid: int, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return CadastroPessoaService.inativar(c, kind, sid, u)

class GestaoTurmaController:
    @staticmethod
    @app.get('/api/manage/classes')
    def listar(request: Request):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return GestaoTurmaService.listar(c)

    @staticmethod
    @app.post('/api/manage/classes', status_code=201)
    def criar(d: ClassData, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return GestaoTurmaService.criar(c, d, u)

    @staticmethod
    @app.put('/api/manage/classes/{id}')
    def atualizar(id: int, d: ClassData, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return GestaoTurmaService.atualizar(c, id, d, u)

    @staticmethod
    @app.delete('/api/manage/classes/{id}')
    def inativar(id: int, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return GestaoTurmaService.inativar(c, id, u)

class AgendamentoController:
    @staticmethod
    @app.get('/api/professor/classes')
    def listar_turmas(request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return AgendamentoService.listar_turmas(c, u)

    @staticmethod
    @app.post('/api/lessons', status_code=201)
    def agendar(d: LessonData, request: Request):
        with tx(True) as c:
            u = user(c, request, 'PROFESSOR')
            return AgendamentoService.agendar(c, d, u)

class PortalAlunoController:
    @staticmethod
    @app.get('/api/student/portal')
    def consultar(request: Request):
        with tx() as c:
            u = user(c, request, 'ALUNO')
            return PortalAlunoService.consultar(c, u)

class PagamentoController:
    @staticmethod
    @app.get('/api/finance')
    def listar_faturas(request: Request):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return PagamentoService.listar_faturas(c)

    @staticmethod
    @app.post('/api/student/invoices/{id}/pay')
    def simular(id: int, d: Payment, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ALUNO')
            return PagamentoService.simular(c, id, d, u)

    @staticmethod
    @app.post('/api/finance/{id}/pay')
    def registrar_manual(id: int, d: Payment, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return PagamentoService.registrar_manual(c, id, d, u)

class SolicitacaoController:
    @staticmethod
    @app.post('/api/student/requests', status_code=201)
    def solicitar(d: RequestData, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ALUNO')
            return SolicitacaoService.solicitar(c, d, u)

    @staticmethod
    @app.get('/api/requests')
    def listar(request: Request):
        with tx() as c:
            user(c, request, *MANAGEMENT)
            return SolicitacaoService.listar(c)

    @staticmethod
    @app.post('/api/requests/{id}/decision')
    def decidir(id: int, d: Decision, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return SolicitacaoService.decidir(c, id, d, u)

class EncerramentoMatriculaController:
    @staticmethod
    @app.delete('/api/enrollments/{id}')
    def encerrar(id: int, request: Request):
        with tx(True) as c:
            u = user(c, request, *MANAGEMENT)
            return EncerramentoMatriculaService.encerrar(c, id, u)
