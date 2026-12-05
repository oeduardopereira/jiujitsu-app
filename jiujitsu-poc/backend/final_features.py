"""Final academic use cases. Controllers authorize, services enforce domain rules."""
import os, hashlib, secrets, smtplib, ssl, logging
from email.message import EmailMessage
from datetime import date, datetime, timedelta
from typing import Literal
from fastapi import Request, Response
from pydantic import BaseModel, Field
from .main import app
from .core import tx, user, rows, one, fail
from .db import now, password_hash, password_ok, audit, TZ, BELTS
from .services import progress, professor_student
from .extra import MANAGEMENT, LessonData, invoice_list


def upgrade_final():
    with tx(True) as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS stock(id INTEGER PRIMARY KEY,size TEXT NOT NULL,color TEXT NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>=0),UNIQUE(size,color));
        CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,item_id INTEGER REFERENCES stock(id),student_id INTEGER REFERENCES students(id),quantity INTEGER CHECK(quantity>0),actor INTEGER REFERENCES users(id),created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS salary_history(id INTEGER PRIMARY KEY,professor_id INTEGER REFERENCES users(id),old_cents INTEGER,new_cents INTEGER,actor INTEGER REFERENCES users(id),created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY,student_id INTEGER REFERENCES students(id),professor_id INTEGER REFERENCES users(id),body TEXT NOT NULL,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS password_resets(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),digest TEXT UNIQUE NOT NULL,expires TEXT NOT NULL,used INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS demo_mail(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),code TEXT NOT NULL,created TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_attendance_student ON attendance(student_id,lesson_id);
        CREATE INDEX IF NOT EXISTS idx_invoices_student ON invoices(student_id,status);
        CREATE INDEX IF NOT EXISTS idx_enroll_class ON enrollments(class_id,active);
        CREATE INDEX IF NOT EXISTS idx_lessons_prof ON lessons(professor_id,starts);''')
        if 'cancel_reason' not in {r[1] for r in c.execute('PRAGMA table_info(lessons)')}:
            c.execute("ALTER TABLE lessons ADD COLUMN cancel_reason TEXT NOT NULL DEFAULT ''")
        if not one(c,"SELECT 1 FROM audit WHERE action='mvp.v3.seed'"):
            c.executemany('INSERT OR IGNORE INTO stock(size,color,quantity) VALUES(?,?,?)',[('A1','Branco',8),('A2','Azul',12),('A3','Preto',4),('M2','Branco',6)])
            audit(c,None,'mvp.v3.seed','Estoque de demonstração')

class ProfileData(BaseModel):
    name:str=Field(min_length=1,max_length=150)
    email:str=Field(min_length=3,max_length=200)
    current_password:str=''
    new_password:str=''
class ResetRequest(BaseModel): email:str=Field(max_length=200)
class ResetData(BaseModel): email:str; code:str; password:str=Field(min_length=8,max_length=128)
class StockData(BaseModel): size:str=Field(min_length=1,max_length=30); color:str=Field(min_length=1,max_length=40); quantity:int=Field(ge=0,le=10000)
class SaleData(BaseModel): item_id:int; student_id:int; quantity:int=Field(gt=0,le=1000)
class SalaryData(BaseModel): salary_cents:int=Field(ge=0,le=100000000)
class ObservationData(BaseModel): student_id:int; body:str=Field(min_length=1,max_length=2000)
class CancelData(BaseModel): reason:str=Field(min_length=1,max_length=500)
class MoveData(BaseModel): day:date; start:str; duration:int=Field(gt=0,le=360)
class EndData(BaseModel): confirm:Literal[True]

class PerfilService:
    @staticmethod
    def consultar(c,u): return one(c,'SELECT name,email,username,role FROM users WHERE id=?',(u['id'],))
    @staticmethod
    def atualizar(c,u,d):
        import re
        if not d.name.strip() or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',d.email.strip()): fail('Informe nome e e-mail válidos.')
        if d.new_password:
            old=one(c,'SELECT password FROM users WHERE id=?',(u['id'],))
            if not password_ok(d.current_password,old['password']): fail('Senha atual incorreta.')
            if not 8<=len(d.new_password)<=128: fail('A nova senha deve ter de 8 a 128 caracteres.')
            c.execute('UPDATE users SET password=? WHERE id=?',(password_hash(d.new_password),u['id']))
            c.execute('DELETE FROM sessions WHERE user_id=?',(u['id'],))
        c.execute('UPDATE users SET name=?,email=? WHERE id=?',(d.name.strip(),d.email.strip().lower(),u['id']))
        audit(c,u['id'],'perfil.editar','Dados de perfil'); return {'ok':True,'reauth':bool(d.new_password)}

class RecuperacaoService:
    @staticmethod
    def solicitar(c,d):
        u=one(c,'SELECT id,email FROM users WHERE email=? AND active=1',(d.email.strip().lower(),))
        if not u: return
        # Limit delivery per account; generic response for all addresses.
        if one(c,'SELECT 1 FROM password_resets WHERE user_id=? AND expires>? AND used=0',(u['id'],now().isoformat())): return
        code=secrets.token_urlsafe(24)
        c.execute('INSERT INTO password_resets(user_id,digest,expires) VALUES(?,?,?)',(u['id'],hashlib.sha256(code.encode()).hexdigest(),(now()+timedelta(minutes=20)).isoformat()))
        if os.getenv('SMTP_HOST'):
            msg=EmailMessage(); msg['From']=os.environ['SMTP_FROM']; msg['To']=u['email']; msg['Subject']='Tatame — recuperação de senha'; msg.set_content('Código de recuperação (20 minutos): '+code)
            with smtplib.SMTP(os.environ['SMTP_HOST'],int(os.getenv('SMTP_PORT','587')),timeout=8) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                if os.getenv('SMTP_USER'): smtp.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
                smtp.send_message(msg)
        elif os.getenv('TATAME_REMOTE')!='1':
            c.execute('INSERT INTO demo_mail(user_id,code,created) VALUES(?,?,?)',(u['id'],code,now().isoformat()))
        else:
            # Remote demos use operator-only mailbox, never expose the token to the requester.
            c.execute('INSERT INTO demo_mail(user_id,code,created) VALUES(?,?,?)',(u['id'],code,now().isoformat()))
    @staticmethod
    def redefinir(c,d):
        r=one(c,'SELECT r.id,r.user_id FROM password_resets r JOIN users u ON u.id=r.user_id WHERE u.email=? AND u.active=1 AND r.digest=? AND r.used=0 AND r.expires>?',(d.email.strip().lower(),hashlib.sha256(d.code.encode()).hexdigest(),now().isoformat()))
        if not r: fail('Código inválido ou expirado.')
        c.execute('UPDATE users SET password=? WHERE id=?',(password_hash(d.password),r['user_id']))
        c.execute('UPDATE password_resets SET used=1 WHERE user_id=?',(r['user_id'],)); c.execute('DELETE FROM demo_mail WHERE user_id=?',(r['user_id'],)); c.execute('DELETE FROM sessions WHERE user_id=?',(r['user_id'],))
        audit(c,r['user_id'],'senha.recuperada','Senha redefinida'); return {'ok':True}

class RelatorioService:
    @staticmethod
    def inadimplencia(c):
        data=rows(c,"SELECT f.id,f.student_id,u.name student,f.amount_cents,f.due FROM invoices f JOIN users u ON u.id=f.student_id WHERE f.status='Em atraso' ORDER BY f.due")
        for f in data: f['days_late']=max(0,(now().date()-date.fromisoformat(f['due'])).days) if f['due'] else 0
        return data
    @staticmethod
    def geral(c):
        def count(sql,args=()): return c.execute(sql,args).fetchone()[0]
        month=now().strftime('%Y-%m')
        return {'students':count("SELECT COUNT(*) FROM users WHERE role='ALUNO' AND active=1"),'professors':count("SELECT COUNT(*) FROM users WHERE role='PROFESSOR' AND active=1"),'classes':count('SELECT COUNT(*) FROM classes WHERE active=1'),'overdue':count("SELECT COUNT(DISTINCT student_id) FROM invoices WHERE status='Em atraso'"),'revenue_cents':count("SELECT COALESCE(SUM(amount_cents),0) FROM invoices WHERE status='Paga' AND competence=?",(month,)),'month':month}

class EstoqueService:
    @staticmethod
    def consultar(c): return {'items':rows(c,'SELECT * FROM stock ORDER BY size,color'),'students':rows(c,"SELECT id,name FROM users WHERE role='ALUNO' AND active=1 ORDER BY name"),'sales':rows(c,'SELECT s.*,u.name student,t.size,t.color FROM sales s JOIN users u ON u.id=s.student_id JOIN stock t ON t.id=s.item_id ORDER BY s.id DESC')}
    @staticmethod
    def salvar(c,d,u,id=None):
        if not d.size.strip() or not d.color.strip(): fail('Informe tamanho e cor.')
        if id:
            if not c.execute('UPDATE stock SET size=?,color=?,quantity=? WHERE id=?',(d.size.strip(),d.color.strip(),d.quantity,id)).rowcount: fail('Item não encontrado.',404)
        else: id=c.execute('INSERT INTO stock(size,color,quantity) VALUES(?,?,?)',(d.size.strip(),d.color.strip(),d.quantity)).lastrowid
        audit(c,u['id'],'estoque.salvar',id); return {'id':id}
    @staticmethod
    def vender(c,d,u):
        if not one(c,"SELECT 1 FROM users WHERE id=? AND role='ALUNO' AND active=1",(d.student_id,)): fail('Aluno não encontrado.')
        if not c.execute('UPDATE stock SET quantity=quantity-? WHERE id=? AND quantity>=?',(d.quantity,d.item_id,d.quantity)).rowcount: fail('Estoque insuficiente ou item inexistente.',409)
        c.execute('INSERT INTO sales(item_id,student_id,quantity,actor,created) VALUES(?,?,?,?,?)',(d.item_id,d.student_id,d.quantity,u['id'],now().isoformat())); audit(c,u['id'],'estoque.venda',d.item_id); return {'ok':True}

class SalarioService:
    @staticmethod
    def listar(c): return {'professors':rows(c,"SELECT id,name,salary_cents,active FROM users WHERE role='PROFESSOR' ORDER BY name"),'history':rows(c,'SELECT s.*,p.name professor,u.name actor_name FROM salary_history s JOIN users p ON p.id=s.professor_id JOIN users u ON u.id=s.actor ORDER BY s.id DESC')}
    @staticmethod
    def alterar(c,id,d,u):
        p=one(c,"SELECT salary_cents FROM users WHERE id=? AND role='PROFESSOR'",(id,))
        if not p: fail('Professor não encontrado.',404)
        if p['salary_cents']!=d.salary_cents:
            c.execute('INSERT INTO salary_history(professor_id,old_cents,new_cents,actor,created) VALUES(?,?,?,?,?)',(id,p['salary_cents'],d.salary_cents,u['id'],now().isoformat())); c.execute('UPDATE users SET salary_cents=? WHERE id=?',(d.salary_cents,id)); audit(c,u['id'],'salario.alterar',id)
        return {'ok':True}

class AcompanhamentoService:
    @staticmethod
    def listar(c,u):
        students=rows(c,"SELECT DISTINCT e.student_id id FROM enrollments e JOIN classes t ON t.id=e.class_id JOIN users u ON u.id=e.student_id WHERE e.active=1 AND t.active=1 AND u.active=1 AND t.professor_id=?",(u['id'],))
        return [{k:v for k,v in progress(c,s['id']).items() if k in ('id','name','belt','degree','count','required','overdue','eligible')} for s in students]
    @staticmethod
    def observacoes(c,u):
        q='SELECT o.*,s.name student,p.name professor FROM observations o JOIN users s ON s.id=o.student_id JOIN users p ON p.id=o.professor_id'
        return rows(c,q+(' WHERE o.professor_id=?' if u['role']=='PROFESSOR' else '')+' ORDER BY o.id DESC',(u['id'],) if u['role']=='PROFESSOR' else ())
    @staticmethod
    def registrar(c,d,u):
        professor_student(c,d.student_id,u['id'])
        if not d.body.strip(): fail('Informe uma observação.')
        c.execute('INSERT INTO observations(student_id,professor_id,body,created) VALUES(?,?,?,?)',(d.student_id,u['id'],d.body.strip(),now().isoformat())); return {'ok':True}

class AlteracaoAulaService:
    @staticmethod
    def validar(c,id,u):
        l=one(c,'SELECT l.* FROM lessons l JOIN classes t ON t.id=l.class_id WHERE l.id=? AND l.professor_id=? AND t.professor_id=? AND t.active=1',(id,u['id'],u['id']))
        if not l: fail('Aula não autorizada.',403)
        if datetime.fromisoformat(l['starts'])<=now() or l['status']=='Cancelada' or l['confirmed'] or one(c,'SELECT 1 FROM attendance WHERE lesson_id=?',(id,)): fail('Aula iniciada, cancelada ou com presença registrada.',409)
        return l
    @staticmethod
    def cancelar(c,id,d,u):
        AlteracaoAulaService.validar(c,id,u)
        if not d.reason.strip(): fail('Informe o motivo do cancelamento.')
        c.execute("UPDATE lessons SET status='Cancelada',cancel_reason=? WHERE id=?",(d.reason.strip(),id)); audit(c,u['id'],'aula.cancelar',id); return {'ok':True}
    @staticmethod
    def remarcar(c,id,d,u):
        l=AlteracaoAulaService.validar(c,id,u)
        try: dt=datetime.combine(d.day,datetime.strptime(d.start,'%H:%M').time(),TZ)
        except ValueError: fail('Horário inválido.')
        if dt<=now(): fail('Escolha um horário futuro.')
        for x in rows(c,"SELECT starts,duration FROM lessons WHERE professor_id=? AND id<>? AND status<>'Cancelada'",(u['id'],id)):
            other=datetime.fromisoformat(x['starts'])
            if dt<other+timedelta(minutes=x['duration']) and other<dt+timedelta(minutes=d.duration): fail('Conflito de horário.',409)
        c.execute("UPDATE lessons SET starts=?,duration=?,status='Remarcada' WHERE id=?",(dt.isoformat(),d.duration,id)); audit(c,u['id'],'aula.remarcar',id); return {'ok':True}

class CancelamentoVinculoService:
    @staticmethod
    def cancelar(c,u):
        sid=u['id']; c.execute('UPDATE enrollments SET active=0 WHERE student_id=?',(sid,)); c.execute("UPDATE requests SET status='Recusada' WHERE student_id=? AND status='Pendente'",(sid,)); c.execute('UPDATE users SET active=0 WHERE id=?',(sid,)); c.execute('DELETE FROM sessions WHERE user_id=?',(sid,)); audit(c,sid,'aluno.cancelar_vinculo','Histórico preservado'); return {'ok':True}

class PerfilController:
    @staticmethod
    @app.get('/api/profile')
    def consultar(request:Request):
        with tx() as c: return PerfilService.consultar(c,user(c,request))
    @staticmethod
    @app.put('/api/profile')
    def atualizar(d:ProfileData,request:Request):
        with tx(True) as c: return PerfilService.atualizar(c,user(c,request),d)
class RecuperacaoController:
    @staticmethod
    @app.post('/api/password/request')
    def solicitar(d:ResetRequest):
        try:
            with tx(True) as c: RecuperacaoService.solicitar(c,d)
        except (OSError,smtplib.SMTPException): logging.exception('Falha no envio de recuperação')
        return {'ok':True,'message':'Se o endereço estiver cadastrado, enviaremos as instruções.'}
    @staticmethod
    @app.post('/api/password/reset')
    def redefinir(d:ResetData):
        with tx(True) as c: return RecuperacaoService.redefinir(c,d)
class RelatorioController:
    @staticmethod
    @app.get('/api/reports/overview')
    def geral(request:Request):
        with tx() as c: user(c,request,'ADMIN'); return RelatorioService.geral(c)
    @staticmethod
    @app.get('/api/reports/overdue')
    def inadimplencia(request:Request):
        with tx() as c: user(c,request,*MANAGEMENT); return RelatorioService.inadimplencia(c)
class EstoqueController:
    @staticmethod
    @app.get('/api/stock')
    def consultar(request:Request):
        with tx() as c: user(c,request,*MANAGEMENT); return EstoqueService.consultar(c)
    @staticmethod
    @app.post('/api/stock')
    def criar(d:StockData,request:Request):
        with tx(True) as c: return EstoqueService.salvar(c,d,user(c,request,*MANAGEMENT))
    @staticmethod
    @app.put('/api/stock/{id}')
    def atualizar(id:int,d:StockData,request:Request):
        with tx(True) as c: return EstoqueService.salvar(c,d,user(c,request,*MANAGEMENT),id)
    @staticmethod
    @app.post('/api/stock/sales')
    def vender(d:SaleData,request:Request):
        with tx(True) as c: return EstoqueService.vender(c,d,user(c,request,*MANAGEMENT))
class SalarioController:
    @staticmethod
    @app.get('/api/salaries')
    def listar(request:Request):
        with tx() as c: user(c,request,*MANAGEMENT); return SalarioService.listar(c)
    @staticmethod
    @app.put('/api/salaries/{id}')
    def alterar(id:int,d:SalaryData,request:Request):
        with tx(True) as c: return SalarioService.alterar(c,id,d,user(c,request,*MANAGEMENT))
class AcompanhamentoController:
    @staticmethod
    @app.get('/api/professor/students')
    def listar(request:Request):
        with tx() as c: return AcompanhamentoService.listar(c,user(c,request,'PROFESSOR'))
    @staticmethod
    @app.get('/api/observations')
    def observacoes(request:Request):
        with tx() as c: return AcompanhamentoService.observacoes(c,user(c,request,'PROFESSOR',*MANAGEMENT))
    @staticmethod
    @app.post('/api/observations')
    def registrar(d:ObservationData,request:Request):
        with tx(True) as c: return AcompanhamentoService.registrar(c,d,user(c,request,'PROFESSOR'))
class AlteracaoAulaController:
    @staticmethod
    @app.post('/api/lessons/{id}/cancel')
    def cancelar(id:int,d:CancelData,request:Request):
        with tx(True) as c: return AlteracaoAulaService.cancelar(c,id,d,user(c,request,'PROFESSOR'))
    @staticmethod
    @app.post('/api/lessons/{id}/move')
    def remarcar(id:int,d:MoveData,request:Request):
        with tx(True) as c: return AlteracaoAulaService.remarcar(c,id,d,user(c,request,'PROFESSOR'))
class CancelamentoVinculoController:
    @staticmethod
    @app.post('/api/student/cancel')
    def cancelar(d:EndData,request:Request):
        with tx(True) as c: return CancelamentoVinculoService.cancelar(c,user(c,request,'ALUNO'))
