"""Small persistent, single-process POC scheduler. No actual payment provider."""
import asyncio, logging, os
from datetime import datetime,timedelta
from .core import tx,rows,one
from .db import now,audit

def maintain():
    with tx(True) as c:
        today=now().date(); month=today.strftime('%Y-%m')
        for s in rows(c,'SELECT s.* FROM students s JOIN users u ON u.id=s.id WHERE u.active=1'):
            if not one(c,'SELECT 1 FROM invoices WHERE student_id=? AND competence=?',(s['id'],month)):
                due=today.replace(day=s['due_day']); c.execute('INSERT INTO invoices(student_id,status,amount_cents,competence,due) VALUES(?,?,?,?,?)',(s['id'],'Em atraso' if due<today else 'Pendente',s['monthly_cents'],month,str(due)))
        c.execute("UPDATE invoices SET status='Em atraso' WHERE status='Pendente' AND due<>'' AND due<?",(str(today),))
        # A deliberately failing simulation uses the same result on automatic retries.
        # The UI can accelerate the next attempt or choose a successful simulation.
        for f in rows(c,"SELECT f.id FROM invoices f WHERE status='Em confirmação'"):
            last=one(c,'SELECT * FROM payment_attempts WHERE invoice_id=? ORDER BY attempt DESC LIMIT 1',(f['id'],))
            if not last or last['attempt']>=3 or last['outcome']!='failure': continue
            delay=timedelta(minutes=2) if last['attempt']==1 else timedelta(days=1)
            if now()<datetime.fromisoformat(last['created'])+delay: continue
            n=last['attempt']+1
            c.execute('INSERT INTO payment_attempts(invoice_id,attempt,method,outcome,created) VALUES(?,?,?,?,?)',(f['id'],n,last['method'],'failure',now().isoformat())); audit(c,None,'pagamento.simulado.falha',f"{f['id']}/{n}")
            if n==3: audit(c,None,'pagamento.simulado.aviso',f['id'])

async def maintenance_loop():
    while True:
        try: await asyncio.to_thread(maintain)
        except Exception: logging.exception('Falha na manutenção de faturas')
        await asyncio.sleep(60)
