"""Regras de negócio: pagamentos."""

from backend.core import fail, one, rows
from backend.db import audit, now


def invoice_list(c,sid=None):
    return rows(c,'SELECT f.*,u.name student,p.method,p.paid_date,p.source,(SELECT method FROM payment_attempts WHERE invoice_id=f.id ORDER BY attempt DESC LIMIT 1) attempt_method,(SELECT COUNT(*) FROM payment_attempts a WHERE a.invoice_id=f.id) attempts FROM invoices f JOIN users u ON f.student_id=u.id LEFT JOIN payments p ON p.invoice_id=f.id'+(' WHERE f.student_id=?' if sid else '')+' ORDER BY f.due DESC,f.id DESC',(sid,) if sid else ())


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
