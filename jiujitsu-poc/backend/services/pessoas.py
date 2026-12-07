"""Regras de negócio: pessoas."""

import re
from backend.core import fail, one, rows
from backend.db import BELTS, audit, now, password_hash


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
