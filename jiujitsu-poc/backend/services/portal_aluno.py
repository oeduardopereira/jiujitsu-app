"""Regras de negócio: portal_aluno."""

from backend.core import one, rows
from backend.db import now
from backend.services.graduacao import progress
from backend.services.pagamentos import invoice_list
from backend.services.turmas import class_list


class PortalAlunoService:
    @staticmethod
    def consultar(c,u):
        sid = u['id']
        p = progress(c, sid)
        classes = [t for t in class_list(c) if t['active'] and one(c, 'SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND active=1', (sid, t['id']))]
        return {'progress': {k: p[k] for k in ('belt', 'degree', 'count', 'required', 'overdue', 'eligible', 'next')}, 'classes': classes, 'available_classes': [t for t in class_list(c) if t['active'] and t['enrolled'] < t['capacity'] and (t['id'] not in {a['id'] for a in classes})], 'invoices': invoice_list(c, sid), 'history': rows(c, 'SELECT g.new_belt,g.new_degree,g.kind,g.created,u.name professor FROM graduations g JOIN users u ON g.professor_id=u.id WHERE student_id=? ORDER BY g.id DESC', (sid,)), 'attendance': rows(c, 'SELECT l.starts,t.name class_name,a.present FROM attendance a JOIN lessons l ON l.id=a.lesson_id JOIN classes t ON l.class_id=t.id WHERE a.student_id=? ORDER BY l.starts DESC LIMIT 10', (sid,)), 'lessons': rows(c, 'SELECT l.starts,l.status,t.name class_name FROM lessons l JOIN classes t ON t.id=l.class_id JOIN enrollments e ON e.class_id=t.id WHERE e.student_id=? AND e.active=1 AND t.active=1 AND l.starts>=? ORDER BY l.starts LIMIT 12', (sid, now().isoformat())), 'requests': rows(c, 'SELECT r.id,r.status,r.created,t.name class_name FROM requests r JOIN classes t ON t.id=r.class_id WHERE student_id=? ORDER BY r.id DESC', (sid,))}
