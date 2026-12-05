import pytest
from fastapi.testclient import TestClient
from backend import db
from backend.main import app
@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(db,'DB',tmp_path/'test.sqlite3')
    with TestClient(app) as c: yield c

def login(c,u):
    r=c.post('/api/login',json={'username':u,'password':'Demo123!'}); assert r.status_code==200,r.text

def test_public_and_login(client):
    c=client
    assert len(c.get('/api/public/classes').json())==2
    a=c.get('/api/public/agenda').json(); assert a['lessons']; assert all('email' not in l and 'cpf' not in l for l in a['lessons'])
    assert all(l['class_id']==1 for l in c.get('/api/public/agenda?class_id=1').json()['lessons'])
    assert c.get('/api/managers').status_code==401
    assert c.post('/api/login',json={'username':'admin','password':'wrong'}).status_code==401
    login(c,'ana'); assert c.get('/api/managers').status_code==403
    assert c.post('/api/logout').status_code==200; assert c.get('/api/me').status_code==401

def test_managers(client):
    c=client; login(c,'admin')
    data=dict(name='Teste',username='teste',email='teste@example.test',cpf='12345678900',password='Demo123!',phone='11999999999',birth='1995-01-01',hired='2025-01-01',salary_cents=100000,shift='Noite')
    r=c.post('/api/managers',json=data); assert r.status_code==201,r.text; i=r.json()['id']
    assert c.post('/api/managers',json=data).status_code==409
    assert c.put(f'/api/managers/{i}',json={**data,'name':'Editado','password':''}).status_code==200
    assert c.get('/api/managers?q=Editado').json()[0]['id']==i
    assert c.delete(f'/api/managers/{i}').status_code==200
    assert c.post('/api/login',json={'username':'teste','password':'Demo123!'}).status_code==401

def test_enrollment_and_rules(client):
    c=client; login(c,'gerente')
    assert c.post('/api/enrollments',json={'student_id':8,'class_id':1}).status_code==201
    assert c.post('/api/enrollments',json={'student_id':8,'class_id':1}).status_code==409
    assert c.post('/api/enrollments',json={'student_id':8,'class_id':2}).status_code==201
    assert c.post('/api/enrollments',json={'student_id':8,'class_id':3}).status_code==400
    assert c.put('/api/rules',json={'belt':'Branca','degree':0,'min_sessions':0}).status_code==422
    assert c.put('/api/rules',json={'belt':'Branca','degree':0,'min_sessions':3}).status_code==200

def test_attendance_and_graduation(client):
    c=client; login(c,'professor')
    l=next(x for x in c.get('/api/lessons').json() if x['id']==9)
    path=f"/api/lessons/{l['id']}/attendance"
    assert c.put(path,json={'present_ids':[999]}).status_code==400
    assert c.put('/api/lessons/3/attendance',json={'present_ids':[4]}).status_code==409
    assert l['phase']=='live' and l['available']
    assert c.put(path,json={'present_ids':[4,5,6]}).status_code==200
    assert c.put(path,json={'present_ids':[4,5,6]}).status_code==409
    saved=c.get(path).json(); assert not saved['available'] and saved['lesson']['phase']=='past'
    assert sum(x['present'] for x in saved['students'])==3
    data=c.get('/api/graduations').json()['students']; ana=next(x for x in data if x['id']==4); assert ana['eligible'] and ana['count']==3
    g={'student_id':4,'expected_belt':'Branca','expected_degree':0}
    assert c.post('/api/graduations',json=g).status_code==201
    assert c.post('/api/graduations',json=g).status_code==409
    assert c.put(path,json={'present_ids':[5,6]}).status_code==409
    ana=next(x for x in c.get('/api/graduations').json()['students'] if x['id']==4); assert ana['count']==0 and ana['degree']==1
    bruno={**g,'student_id':5,'exceptional':True}
    assert c.post('/api/graduations',json=bruno).status_code==400
    assert c.post('/api/graduations',json={**bruno,'reason':'Desempenho em campeonato'}).status_code==201

def test_student_finance_and_portal(client):
    c=client; login(c,'bruno'); p=c.get('/api/student/portal').json()
    assert p['progress']['overdue'] and p['classes'][0]['name']=='Fundamentos'
    f=p['invoices'][0]; assert f['status']=='Em atraso'
    assert c.post('/api/student/invoices/1/pay',json={'method':'PIX'}).status_code==404
    assert c.post('/api/student/invoices/'+str(f['id'])+'/pay',json={'method':'PIX'}).status_code==200
    assert c.post('/api/student/invoices/'+str(f['id'])+'/pay',json={'method':'PIX'}).status_code==409
    p=c.get('/api/student/portal').json(); assert not p['progress']['overdue'] and p['invoices'][0]['status']=='Paga'
    assert c.get('/api/finance').status_code==403
    login(c,'gerente'); f=next(x for x in c.get('/api/finance').json() if x['status']=='Em confirmação')
    assert c.post(f"/api/finance/{f['id']}/pay",json={'method':'Dinheiro','paid_date':str(db.now().date())}).status_code==200

def test_requests(client):
    c=client; login(c,'ana'); assert c.post('/api/student/requests',json={'class_id':2}).status_code==201
    assert c.post('/api/student/requests',json={'class_id':2}).status_code==409
    assert c.get('/api/requests').status_code==403
    login(c,'gerente'); r=c.get('/api/requests').json()[0]
    assert c.post(f"/api/requests/{r['id']}/decision",json={'approve':True}).status_code==200
    assert c.post(f"/api/requests/{r['id']}/decision",json={'approve':True}).status_code==409
    login(c,'ana'); assert {t['id'] for t in c.get('/api/student/portal').json()['classes']}=={1,2}

def test_people_and_scheduling(client):
    from datetime import timedelta
    c=client; login(c,'gerente')
    p={'name':'Novo aluno','username':'novo','email':'novo@example.test','cpf':'12345678901','password':'Demo123!','birth':'2015-01-01','belt':'Branca','degree':0,'monthly_cents':9000,'due_day':10}
    assert c.post('/api/people/students',json=p).status_code==400
    p.update(guardian_name='Responsável Demo',guardian_phone='11999999999')
    r=c.post('/api/people/students',json=p); assert r.status_code==201,r.text
    sid=r.json()['id']; assert c.put(f'/api/people/students/{sid}',json={**p,'belt':'Azul','degree':4,'password':''}).status_code==200
    assert next(x for x in c.get('/api/people/students').json() if x['id']==sid)['belt']=='Branca'
    professor={**p,'name':'Novo professor','username':'novo_prof','email':'prof@example.test','cpf':'12345678902','birth':'1990-01-01','hired':'2025-01-01','phone':'11999999999','belt':'Preta'}
    r=c.post('/api/people/professors',json=professor); assert r.status_code==201,r.text
    pid=r.json()['id']; weekday=(db.now().date()+timedelta(days=7)).weekday()
    cl={'name':'Turma teste','level':'Iniciante','age_group':'Adulto','capacity':8,'professor_id':pid,'schedules':[{'weekday':weekday,'start':'14:00','duration':60}]}
    r=c.post('/api/manage/classes',json=cl); assert r.status_code==201,r.text; tid=r.json()['id']
    assert c.delete(f'/api/people/professors/{pid}').status_code==409
    login(c,'novo_prof'); a={'class_id':tid,'day':str(db.now().date()+timedelta(days=7)),'start':'14:00','duration':60,'kind':'Regular'}
    assert c.post('/api/lessons',json={**a,'start':'15:00'}).status_code==400
    assert c.post('/api/lessons',json=a).status_code==201
    assert c.post('/api/lessons',json=a).status_code==409
    assert c.post('/api/lessons',json={**a,'kind':'Extra','start':'14:30'}).status_code==409

def test_academy(client):
    c=client; login(c,'gerente'); assert c.put('/api/academy',json={'name':'Tatame','address':'UFSCar'}).status_code==403
    login(c,'admin'); assert c.put('/api/academy',json={'name':'Academia Demo','address':'São Carlos','logo':'AD'}).status_code==200
    assert c.get('/api/academy').json()['name']=='Academia Demo'

def test_payment_confirmation_failure(client):
    c=client; login(c,'ana'); f=next(x for x in c.get('/api/student/portal').json()['invoices'] if x['status']=='Pendente')
    path=f"/api/student/invoices/{f['id']}/pay"
    for n in range(1,4):
        r=c.post(path,json={'method':'PIX','outcome':'failure'}); assert r.status_code==200,r.text; assert r.json()['attempt']==n
    assert c.post(path,json={'method':'PIX'}).status_code==409
    login(c,'gerente'); assert c.post(f"/api/finance/{f['id']}/pay",json={'method':'Dinheiro','paid_date':str(db.now().date())}).status_code==200
