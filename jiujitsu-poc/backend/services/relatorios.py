"""Regras de negócio: relatorios."""

from backend.core import rows
from backend.db import now
from datetime import date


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
