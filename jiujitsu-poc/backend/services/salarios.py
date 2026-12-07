"""Regras de negócio: salarios."""

from backend.core import fail, one, rows
from backend.db import audit, now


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
