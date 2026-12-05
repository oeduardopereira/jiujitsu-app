"""Opt-in, repeatable expansion of fictional demo records; preserves the v2 examples."""
import os, calendar
from datetime import datetime, timedelta, time
from .core import tx, one
from .db import now, TZ, password_hash, audit, BELTS

def configure_demo():
    remote=os.getenv('TATAME_REMOTE')=='1'
    secret=os.getenv('DEMO_PASSWORD','Demo123!')
    if remote and (len(secret)<16 or secret=='Demo123!'):
        raise RuntimeError('Configure DEMO_PASSWORD exclusiva, com pelo menos 16 caracteres.')
    with tx(True) as c:
        if remote and not one(c,"SELECT 1 FROM audit WHERE action='remote.credentials' "):
            # Remote deployment is a dedicated fictional dataset, not a real account migration.
            c.execute('UPDATE users SET password=?',(password_hash(secret),)); c.execute('DELETE FROM sessions'); audit(c,None,'remote.credentials','Credenciais de demonstração alteradas')
        if os.getenv('TATAME_SEED_MORE')!='1' or one(c,"SELECT 1 FROM audit WHERE action='mvp.v3.expanded'"): return
        hashed=password_hash(secret)
        def add(name,login,role,cpf):
            return c.execute('INSERT INTO users(name,username,email,cpf,password,role,phone,birth,hired,salary_cents,shift,belt) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)',(name,login,login+'@example.test',cpf,hashed,role,'00000000000','1998-01-01','2024-01-01',180000 if role=='PROFESSOR' else 0,'Noite','Preta' if role=='PROFESSOR' else 'Branca')).lastrowid
        profs=[add(n,'sensei'+str(i),'PROFESSOR',f'900000000{i:02}') for i,n in enumerate(['Helena Duarte','Rafael Mendes','Joana Prado'],1)]
        names=['Lara','Mateus','Sofia','Lucas','Beatriz','Pedro','Clara','Miguel','Isabel','Gustavo','Luiza','Felipe','Alice','André','Mariana','Vitor','Paula','Henrique','Nina','Caio','Lívia','Arthur','Manuela','Rui','Laura','João','Júlia','Samuel','Bárbara','Davi','Cecília','Tiago','Renata','Daniel','Marta','Leo']
        surnames=['Azevedo','Nogueira','Ferreira','Moraes','Almeida','Pires']
        students=[]; today=now().date(); monday=today-timedelta(days=today.weekday())
        for i,n in enumerate(names,1):
            sid=add(n+' '+surnames[i%6],f'aluno{i:02}','ALUNO',f'800000000{i:02}'); students.append(sid)
            c.execute('INSERT INTO students(id,belt,degree,started,monthly_cents,due_day) VALUES(?,?,?,?,?,?)',(sid,BELTS[(i//7)%4],i%4,(now()-timedelta(days=150)).isoformat(),8000+(i%4)*1500,10))
            for off in (1,0):
                m=today.replace(day=1); m=(m-timedelta(days=1)).replace(day=1) if off else m
                status=('Em atraso' if i%5==0 else 'Paga') if off else ('Paga' if i%3==0 else ('Em atraso' if today.day>10 else 'Pendente'))
                fid=c.execute('INSERT INTO invoices(student_id,status,amount_cents,competence,due) VALUES(?,?,?,?,?)',(sid,status,8000+(i%4)*1500,m.strftime('%Y-%m'),str(m.replace(day=10)))).lastrowid
                if status=='Paga': c.execute('INSERT INTO payments(invoice_id,method,paid_date,actor,source,created) VALUES(?,?,?,?,?,?)',(fid,'PIX',str(m.replace(day=min(5,today.day))),sid,'Simulado',now().isoformat()))
        specs=[('Fundamentos manhã','Iniciante','Adulto',profs[0],0,'07:00'),('Técnica intermediária','Intermediário','Adulto',profs[1],1,'18:00'),('Competição','Avançado','Adulto',profs[2],2,'19:00'),('Treino livre','Intermediário','Adulto',profs[0],3,'12:00'),('Iniciação juvenil','Iniciante','Juvenil',profs[1],4,'16:00'),('Fundamentos sábado','Iniciante','Adulto',profs[2],5,'09:00')]
        for j,(n,level,age,p,wd,start) in enumerate(specs):
            tid=c.execute('INSERT INTO classes(name,level,age_group,capacity,professor_id) VALUES(?,?,?,?,?)',(n,level,age,12,p)).lastrowid
            c.execute('INSERT INTO schedules(class_id,weekday,start,duration) VALUES(?,?,?,?)',(tid,wd,start,60))
            group=students[j*6:(j+1)*6]; c.executemany('INSERT INTO enrollments(student_id,class_id) VALUES(?,?)',[(s,tid) for s in group]);
            if age=='Juvenil':
                for sid in group: c.execute("UPDATE users SET birth='2012-05-01' WHERE id=?",(sid,)); c.execute("UPDATE students SET guardian_name='Responsável fictício',guardian_phone='00000000000' WHERE id=?",(sid,))
            for w in range(-6,3):
                dt=datetime.combine(monday+timedelta(weeks=w,days=wd),time.fromisoformat(start),TZ); done=dt+timedelta(hours=1)<now()
                lid=c.execute("INSERT INTO lessons(class_id,professor_id,starts,duration,status,kind,confirmed) VALUES(?,?,?,60,'Agendada','Regular',?)",(tid,p,dt.isoformat(),(dt+timedelta(hours=1)).isoformat() if done else None)).lastrowid
                if done: c.executemany('INSERT INTO attendance VALUES(?,?,?)',[(lid,s,int((s+w)%4!=0)) for s in group])
            sid=group[0]; c.execute('INSERT INTO observations(student_id,professor_id,body,created) VALUES(?,?,?,?)',(sid,p,'Exemplo fictício: boa evolução técnica e participação.',now().isoformat()))
        # Historical, explicitly exceptional promotions before the seeded training window.
        for sid in students[7:10]:
            st=one(c,'SELECT belt,degree FROM students WHERE id=?',(sid,)); p=one(c,'SELECT t.professor_id FROM enrollments e JOIN classes t ON t.id=e.class_id WHERE e.student_id=?',(sid,))['professor_id']
            if st['degree']>0: old_belt,old_degree=st['belt'],st['degree']-1
            elif BELTS.index(st['belt'])>0: old_belt,old_degree=BELTS[BELTS.index(st['belt'])-1],4
            else: continue
            c.execute('INSERT INTO graduations(student_id,professor_id,old_belt,old_degree,new_belt,new_degree,kind,reason,created) VALUES(?,?,?,?,?,?,?,?,?)',(sid,p,old_belt,old_degree,st['belt'],st['degree'],'Excepcional','Exemplo fictício de reconhecimento técnico',(now()-timedelta(days=60)).isoformat()))
        for i,st in enumerate(c.execute('SELECT id FROM stock ORDER BY id LIMIT 3').fetchall()):
            c.execute('UPDATE stock SET quantity=quantity-1 WHERE id=? AND quantity>0',(st['id'],)); c.execute('INSERT INTO sales(item_id,student_id,quantity,actor,created) VALUES(?,?,?,?,?)',(st['id'],students[i],1,2,(now()-timedelta(days=i+1)).isoformat()))
        audit(c,None,'mvp.v3.expanded','36 alunos, 3 professores, 6 turmas e 54 aulas complementares')
