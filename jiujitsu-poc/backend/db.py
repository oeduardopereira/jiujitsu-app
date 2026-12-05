import os, sqlite3
from pathlib import Path
from datetime import datetime, timedelta, date, time
from zoneinfo import ZoneInfo
import hashlib, secrets
TZ=ZoneInfo('America/Sao_Paulo')
DB=Path(os.environ.get('JIUJITSU_DB', Path(__file__).resolve().parent.parent/'data'/'demo.sqlite3'))
def now(): return datetime.now(TZ).replace(microsecond=0)
def password_hash(p):
    salt=secrets.token_hex(16)
    return salt+'$'+hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex()
def password_ok(p, encoded):
    try:
        salt, expected=encoded.split('$'); return secrets.compare_digest(expected,hashlib.pbkdf2_hmac('sha256',p.encode(),bytes.fromhex(salt),600000).hex())
    except (ValueError,TypeError): return False
def connect():
    DB.parent.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row; c.execute('PRAGMA foreign_keys=ON'); return c
SCHEMA='''
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT NOT NULL, username TEXT UNIQUE COLLATE NOCASE NOT NULL, email TEXT UNIQUE COLLATE NOCASE NOT NULL, cpf TEXT UNIQUE NOT NULL, password TEXT NOT NULL, role TEXT NOT NULL CHECK(role IN ('ADMIN','GERENTE','PROFESSOR','ALUNO')), active INTEGER NOT NULL DEFAULT 1, phone TEXT DEFAULT '', birth TEXT DEFAULT '', hired TEXT DEFAULT '', salary_cents INTEGER DEFAULT 0, shift TEXT DEFAULT '');
CREATE TABLE IF NOT EXISTS students(id INTEGER PRIMARY KEY REFERENCES users(id), belt TEXT NOT NULL, degree INTEGER NOT NULL, started TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS classes(id INTEGER PRIMARY KEY,name TEXT UNIQUE NOT NULL,level TEXT NOT NULL,age_group TEXT NOT NULL,capacity INTEGER NOT NULL CHECK(capacity>0),professor_id INTEGER NOT NULL REFERENCES users(id),active INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS schedules(id INTEGER PRIMARY KEY,class_id INTEGER NOT NULL REFERENCES classes(id),weekday INTEGER NOT NULL,start TEXT NOT NULL,duration INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS enrollments(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL REFERENCES students(id),class_id INTEGER NOT NULL REFERENCES classes(id),active INTEGER NOT NULL DEFAULT 1,UNIQUE(student_id,class_id));
CREATE TABLE IF NOT EXISTS lessons(id INTEGER PRIMARY KEY,class_id INTEGER NOT NULL REFERENCES classes(id),professor_id INTEGER NOT NULL REFERENCES users(id),starts TEXT NOT NULL,duration INTEGER NOT NULL,status TEXT NOT NULL,kind TEXT NOT NULL DEFAULT 'Regular',confirmed TEXT);
CREATE TABLE IF NOT EXISTS attendance(lesson_id INTEGER REFERENCES lessons(id),student_id INTEGER REFERENCES students(id),present INTEGER NOT NULL CHECK(present IN (0,1)),PRIMARY KEY(lesson_id,student_id));
CREATE TABLE IF NOT EXISTS rules(belt TEXT,degree INTEGER,min_sessions INTEGER NOT NULL CHECK(min_sessions>0),PRIMARY KEY(belt,degree));
CREATE TABLE IF NOT EXISTS invoices(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL REFERENCES students(id),status TEXT NOT NULL CHECK(status IN ('Pendente','Em confirmação','Paga','Em atraso')));
CREATE TABLE IF NOT EXISTS graduations(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL REFERENCES students(id),professor_id INTEGER NOT NULL REFERENCES users(id),old_belt TEXT,old_degree INTEGER,new_belt TEXT,new_degree INTEGER,kind TEXT,reason TEXT,created TEXT);
CREATE TABLE IF NOT EXISTS graduation_attendance(graduation_id INTEGER REFERENCES graduations(id),lesson_id INTEGER,student_id INTEGER,PRIMARY KEY(graduation_id,lesson_id,student_id),FOREIGN KEY(lesson_id,student_id) REFERENCES attendance(lesson_id,student_id));
CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY,user_id INTEGER REFERENCES users(id),expires TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit(id INTEGER PRIMARY KEY,actor INTEGER,action TEXT,detail TEXT,created TEXT);
'''
BELTS=['Branca','Azul','Roxa','Marrom','Preta']
def init():
    with connect() as c:
        c.executescript(SCHEMA)
        if c.execute('SELECT 1 FROM users LIMIT 1').fetchone(): return
        pw=password_hash('Demo123!')
        names=[('Administrador','admin','ADMIN'),('Marina Souza','gerente','GERENTE'),('Carlos Silva','professor','PROFESSOR'),('Ana Ribeiro','ana','ALUNO'),('Bruno Santos','bruno','ALUNO'),('Camila Lima','camila','ALUNO'),('Diego Costa','diego','ALUNO'),('Elisa Rocha','elisa','ALUNO')]
        for i,(name,login,role) in enumerate(names,1):
            c.execute('INSERT INTO users(id,name,username,email,cpf,password,role,phone,birth,hired,salary_cents,shift) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(i,name,login,login+'@example.test',f'{i:011}',pw,role,'11900000000','1995-01-01','2024-01-01',150000,'Noite'))
        c.executemany('INSERT INTO students VALUES(?,?,?,?)',[(i,'Branca' if i!=7 else 'Azul',0,(now()-timedelta(days=90)).isoformat()) for i in range(4,9)])
        c.executemany('INSERT INTO classes VALUES(?,?,?,?,?,?,?)',[(1,'Fundamentos','Iniciante','Adulto',12,3,1),(2,'Treino avançado','Avançado','Adulto',8,3,1),(3,'Turma experimental','Intermediário','Juvenil',5,3,0)])
        c.executemany('INSERT INTO schedules(class_id,weekday,start,duration) VALUES(?,?,?,?)',[(1,0,'18:00',60),(1,2,'18:00',60),(1,4,'18:00',60),(2,1,'19:30',90),(2,3,'19:30',90),(3,5,'10:00',60)])
        c.executemany('INSERT INTO enrollments(student_id,class_id) VALUES(?,?)',[(4,1),(5,1),(6,1),(7,2)])
        monday=now().date()-timedelta(days=now().weekday()); lesson_id=1
        for d,cl,h,m,status,kind in [(0,1,18,0,'Agendada','Regular'),(1,2,19,30,'Agendada','Regular'),(2,1,18,0,'Cancelada','Regular'),(3,2,20,0,'Remarcada','Regular'),(4,1,18,0,'Agendada','Regular'),(5,1,10,0,'Agendada','Extra')]:
            dt=datetime.combine(monday+timedelta(days=d),time(h,m),TZ)
            c.execute('INSERT INTO lessons(id,class_id,professor_id,starts,duration,status,kind) VALUES(?,?,?,?,?,?,?)',(lesson_id,cl,3,dt.isoformat(),60,status,kind)); lesson_id+=1
        for delta in [8,4,0]:
            dt=now()-timedelta(days=delta,hours=2) if delta else now()-timedelta(minutes=5)
            c.execute('INSERT INTO lessons(id,class_id,professor_id,starts,duration,status,kind,confirmed) VALUES(?,?,?,?,?,?,?,?)',(lesson_id,1,3,dt.isoformat(),60,'Agendada','Extra',dt.isoformat() if delta else None))
            if delta: c.executemany('INSERT INTO attendance VALUES(?,?,?)',[(lesson_id,4,1),(lesson_id,5,int(delta==8)),(lesson_id,6,0)])
            lesson_id+=1
        c.executemany('INSERT INTO rules VALUES(?,?,?)',[(b,d,3 if b=='Branca' and d==0 else 10) for b in BELTS[:-1] for d in range(5)])
        c.executemany('INSERT INTO invoices(student_id,status) VALUES(?,?)',[(4,'Paga'),(5,'Em atraso'),(6,'Em confirmação'),(7,'Paga'),(8,'Pendente')])
def audit(c,actor,action,detail): c.execute('INSERT INTO audit(actor,action,detail,created) VALUES(?,?,?,?)',(actor,action,str(detail),now().isoformat()))
