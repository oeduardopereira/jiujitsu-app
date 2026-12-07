"""Regras de negócio: gerentes."""

import re
from backend.core import fail, rows
from backend.db import audit, now, password_hash


def manager_values(d, creating):
    cpf = re.sub('\\D', '', d.cpf)
    if not all((x.strip() for x in (d.name, d.username, d.email, d.phone, d.shift))) or len(cpf) != 11 or '@' not in d.email or (d.birth >= now().date()) or (d.hired < d.birth):
        fail('Confira os campos obrigatórios, CPF, e-mail e datas.')
    if (creating or d.password) and len(d.password) < 8:
        fail('A senha precisa ter pelo menos 8 caracteres.')
    return (d.name.strip(), d.username.strip(), d.email.strip().lower(), cpf, d.phone.strip(), str(d.birth), str(d.hired), d.salary_cents, d.shift.strip())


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
