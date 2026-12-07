"""Regras de negócio: acompanhamento."""

from backend.core import fail, rows
from backend.db import now
from backend.services.graduacao import professor_student, progress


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
