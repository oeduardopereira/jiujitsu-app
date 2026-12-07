"""Modelos de entrada e saída (Pydantic) / esquema: migrations."""

import calendar
from backend.core import one, rows, tx
from backend.db import audit, now
from datetime import timedelta


def upgrade():
    with tx(True) as c:
        for table,columns in {'users':{'belt':"TEXT NOT NULL DEFAULT 'Preta'"},'students':{'monthly_cents':'INTEGER NOT NULL DEFAULT 9000','due_day':'INTEGER NOT NULL DEFAULT 10','guardian_name':"TEXT NOT NULL DEFAULT ''",'guardian_phone':"TEXT NOT NULL DEFAULT ''"},'invoices':{'amount_cents':'INTEGER NOT NULL DEFAULT 9000','competence':"TEXT NOT NULL DEFAULT ''",'due':"TEXT NOT NULL DEFAULT ''"}}.items():
            existing={r[1] for r in c.execute(f'PRAGMA table_info({table})')}
            for col,definition in columns.items():
                if col not in existing: c.execute(f'ALTER TABLE {table} ADD COLUMN {col} {definition}')
        c.execute('CREATE TABLE IF NOT EXISTS academy(id INTEGER PRIMARY KEY CHECK(id=1),name TEXT NOT NULL,address TEXT NOT NULL,logo TEXT NOT NULL,provider TEXT NOT NULL)')
        c.execute("INSERT OR IGNORE INTO academy VALUES(1,'Jiu-Jitsu UFSCar','São Carlos, SP','','Simulador local')")
        c.execute('CREATE TABLE IF NOT EXISTS payments(id INTEGER PRIMARY KEY,invoice_id INTEGER NOT NULL UNIQUE REFERENCES invoices(id),method TEXT NOT NULL,paid_date TEXT NOT NULL,actor INTEGER NOT NULL REFERENCES users(id),source TEXT NOT NULL,created TEXT NOT NULL)')
        c.execute('CREATE TABLE IF NOT EXISTS requests(id INTEGER PRIMARY KEY,student_id INTEGER NOT NULL REFERENCES students(id),class_id INTEGER NOT NULL REFERENCES classes(id),status TEXT NOT NULL,created TEXT NOT NULL,decided_by INTEGER REFERENCES users(id))')
        c.execute('CREATE TABLE IF NOT EXISTS payment_attempts(id INTEGER PRIMARY KEY, invoice_id INTEGER NOT NULL REFERENCES invoices(id), attempt INTEGER NOT NULL, method TEXT NOT NULL, outcome TEXT NOT NULL, created TEXT NOT NULL, UNIQUE(invoice_id,attempt))')
        today=now().date(); previous=today.replace(day=1)-timedelta(days=1)
        for f in rows(c,"SELECT * FROM invoices WHERE competence='' ORDER BY id"):
            m=previous if f['status'] in ('Paga','Em atraso') else today
            due=m.replace(day=min(10,calendar.monthrange(m.year,m.month)[1]))
            c.execute('UPDATE invoices SET competence=?,due=? WHERE id=?',(m.strftime('%Y-%m'),str(due),f['id']))
        # An additional current open invoice for Ana, only on first upgrade.
        if not one(c,"SELECT 1 FROM audit WHERE action='mvp.v2.seed'"):
            sid=one(c,"SELECT id FROM users WHERE username='ana'")
            if sid:
                due=today.replace(day=min(28,calendar.monthrange(today.year,today.month)[1]))
                if not one(c,'SELECT 1 FROM invoices WHERE student_id=? AND competence=?',(sid['id'],today.strftime('%Y-%m'))):
                    c.execute("INSERT INTO invoices(student_id,status,amount_cents,competence,due) VALUES(?,'Pendente',9000,?,?)",(sid['id'],today.strftime('%Y-%m'),str(due)))
            audit(c,None,'mvp.v2.seed','Dados complementares')


def upgrade_final():
    with tx(True) as c:
        c.executescript('''CREATE TABLE IF NOT EXISTS stock(id INTEGER PRIMARY KEY,size TEXT NOT NULL,color TEXT NOT NULL,quantity INTEGER NOT NULL CHECK(quantity>=0),UNIQUE(size,color));
        CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,item_id INTEGER REFERENCES stock(id),student_id INTEGER REFERENCES students(id),quantity INTEGER CHECK(quantity>0),actor INTEGER REFERENCES users(id),created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS salary_history(id INTEGER PRIMARY KEY,professor_id INTEGER REFERENCES users(id),old_cents INTEGER,new_cents INTEGER,actor INTEGER REFERENCES users(id),created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS observations(id INTEGER PRIMARY KEY,student_id INTEGER REFERENCES students(id),professor_id INTEGER REFERENCES users(id),body TEXT NOT NULL,created TEXT NOT NULL);
        CREATE TABLE IF NOT EXISTS password_resets(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),digest TEXT UNIQUE NOT NULL,expires TEXT NOT NULL,used INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS demo_mail(id INTEGER PRIMARY KEY,user_id INTEGER REFERENCES users(id),code TEXT NOT NULL,created TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS idx_attendance_student ON attendance(student_id,lesson_id);
        CREATE INDEX IF NOT EXISTS idx_invoices_student ON invoices(student_id,status);
        CREATE INDEX IF NOT EXISTS idx_enroll_class ON enrollments(class_id,active);
        CREATE INDEX IF NOT EXISTS idx_lessons_prof ON lessons(professor_id,starts);''')
        if 'cancel_reason' not in {r[1] for r in c.execute('PRAGMA table_info(lessons)')}:
            c.execute("ALTER TABLE lessons ADD COLUMN cancel_reason TEXT NOT NULL DEFAULT ''")
        if not one(c,"SELECT 1 FROM audit WHERE action='mvp.v3.seed'"):
            c.executemany('INSERT OR IGNORE INTO stock(size,color,quantity) VALUES(?,?,?)',[('A1','Branco',8),('A2','Azul',12),('A3','Preto',4),('M2','Branco',6)])
            audit(c,None,'mvp.v3.seed','Estoque de demonstração')
