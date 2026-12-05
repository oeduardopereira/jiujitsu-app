from datetime import timedelta
from test_api import client, login
from backend import db
from backend.core import tx, one

def test_reports_stock_salary(client):
    c=client; login(c,'admin'); assert c.get('/api/reports/overview').json()['students']==5
    assert c.get('/api/reports/overdue').json()[0]['student']=='Bruno Santos'
    data=c.get('/api/stock').json(); item=data['items'][0]
    assert c.post('/api/stock/sales',json={'item_id':item['id'],'student_id':4,'quantity':item['quantity']+1}).status_code==409
    assert c.post('/api/stock/sales',json={'item_id':item['id'],'student_id':4,'quantity':1}).status_code==200
    assert c.get('/api/stock').json()['items'][0]['quantity']==item['quantity']-1
    assert c.put('/api/salaries/3',json={'salary_cents':190000}).status_code==200
    assert c.get('/api/salaries').json()['history'][0]['actor_name']=='Administrador'
    login(c,'ana'); assert c.get('/api/salaries').status_code==403

def test_profile_reset(client):
    c=client; login(c,'ana'); assert c.put('/api/profile',json={'name':'Ana Nova','email':'ana@example.test','current_password':'bad','new_password':'SenhaNova123'}).status_code==400
    assert c.put('/api/profile',json={'name':'Ana Nova','email':'ana@example.test'}).status_code==200
    c.post('/api/logout'); assert c.post('/api/password/request',json={'email':'ana@example.test'}).json()==c.post('/api/password/request',json={'email':'unknown@example.test'}).json()
    with tx() as con: code=one(con,'SELECT code FROM demo_mail WHERE user_id=4')['code']
    data={'email':'ana@example.test','code':code,'password':'SenhaNova123'}
    assert c.post('/api/password/reset',json=data).status_code==200
    assert c.post('/api/password/reset',json=data).status_code==400
    assert c.post('/api/login',json={'username':'ana','password':'SenhaNova123'}).status_code==200

def test_professor_and_cancel(client):
    c=client; login(c,'professor'); assert any(x['id']==4 for x in c.get('/api/professor/students').json())
    assert c.post('/api/observations',json={'student_id':8,'body':'Não autorizado'}).status_code==403
    assert c.post('/api/observations',json={'student_id':4,'body':'Boa evolução'}).status_code==200
    day=db.now().date()+timedelta(days=14)
    r=c.post('/api/lessons',json={'class_id':1,'day':str(day),'start':'12:00','duration':60,'kind':'Extra'}); assert r.status_code==201,r.text
    lid=r.json()['id']; assert c.post(f'/api/lessons/{lid}/move',json={'day':str(day),'start':'13:00','duration':60}).status_code==200
    assert c.post(f'/api/lessons/{lid}/cancel',json={'reason':'Feriado'}).status_code==200
    assert c.post(f'/api/lessons/{lid}/cancel',json={'reason':'Repetido'}).status_code==409
    login(c,'ana'); assert c.get('/api/observations').status_code==403
    assert c.post('/api/student/cancel',json={'confirm':True}).status_code==200
    assert c.get('/api/me').status_code==401
    with tx() as con:
        assert one(con,'SELECT active FROM users WHERE id=4')['active']==0
        assert one(con,'SELECT COUNT(*) n FROM attendance WHERE student_id=4')['n']>0
        assert one(con,'SELECT COUNT(*) n FROM invoices WHERE student_id=4')['n']>0

def test_expanded_seed(client,monkeypatch):
    from backend.seed_extra import configure_demo
    monkeypatch.setenv('TATAME_SEED_MORE','1'); configure_demo(); configure_demo()
    with tx() as c:
        assert one(c,"SELECT COUNT(*) n FROM users WHERE role='ALUNO'")['n']==41
        assert one(c,'SELECT COUNT(*) n FROM classes')['n']==9
        assert one(c,'SELECT COUNT(*) n FROM lessons')['n']==63
        assert not c.execute('PRAGMA foreign_key_check').fetchall()

def test_maintenance(client):
    from backend.maintenance import maintain
    c=client; login(c,'ana')
    open_invoice=next(f for f in c.get('/api/student/portal').json()['invoices'] if f['status']=='Pendente')
    assert c.post(f"/api/student/invoices/{open_invoice['id']}/pay",json={'method':'PIX','outcome':'failure'}).status_code==200
    with tx(True) as con: con.execute('UPDATE payment_attempts SET created=? WHERE invoice_id=?',((db.now()-timedelta(minutes=3)).isoformat(),open_invoice['id']))
    maintain(); maintain()
    with tx() as con: assert one(con,'SELECT COUNT(*) n FROM payment_attempts WHERE invoice_id=?',(open_invoice['id'],))['n']==2
    c.post('/api/student/cancel',json={'confirm':True})
    with tx(True) as con: con.execute('DELETE FROM invoices WHERE student_id=4 AND competence=? AND id<>?',(db.now().strftime('%Y-%m'),open_invoice['id']))
    maintain()
