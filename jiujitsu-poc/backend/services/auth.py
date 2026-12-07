"""Regras de negócio: auth."""

import hashlib, os, re, secrets, smtplib, ssl
from backend.core import fail, one
from backend.db import audit, now, password_hash, password_ok
from datetime import timedelta
from email.message import EmailMessage


class AuthService:
    @staticmethod
    def autenticar(c, username, password):
        u=one(c,'SELECT * FROM users WHERE username=?',(username.strip(),))
        if not u or not password_ok(password,u['password']) or not u['active']: fail('Usuário ou senha inválidos.',401)
        token=secrets.token_urlsafe(32)
        c.execute('DELETE FROM sessions WHERE expires<=?',(now().isoformat(),))
        c.execute('INSERT INTO sessions VALUES(?,?,?)',(token,u['id'],(now()+timedelta(hours=8)).isoformat()))
        return token,{k:u[k] for k in ('id','name','username','role')}


class PerfilService:
    @staticmethod
    def consultar(c,u): return one(c,'SELECT name,email,username,role FROM users WHERE id=?',(u['id'],))
    @staticmethod
    def atualizar(c,u,d):
        import re
        if not d.name.strip() or not re.fullmatch(r'[^@\s]+@[^@\s]+\.[^@\s]+',d.email.strip()): fail('Informe nome e e-mail válidos.')
        if d.new_password:
            old=one(c,'SELECT password FROM users WHERE id=?',(u['id'],))
            if not password_ok(d.current_password,old['password']): fail('Senha atual incorreta.')
            if not 8<=len(d.new_password)<=128: fail('A nova senha deve ter de 8 a 128 caracteres.')
            c.execute('UPDATE users SET password=? WHERE id=?',(password_hash(d.new_password),u['id']))
            c.execute('DELETE FROM sessions WHERE user_id=?',(u['id'],))
        c.execute('UPDATE users SET name=?,email=? WHERE id=?',(d.name.strip(),d.email.strip().lower(),u['id']))
        audit(c,u['id'],'perfil.editar','Dados de perfil'); return {'ok':True,'reauth':bool(d.new_password)}


class RecuperacaoService:
    @staticmethod
    def solicitar(c,d):
        u=one(c,'SELECT id,email FROM users WHERE email=? AND active=1',(d.email.strip().lower(),))
        if not u: return
        # Limit delivery per account; generic response for all addresses.
        if one(c,'SELECT 1 FROM password_resets WHERE user_id=? AND expires>? AND used=0',(u['id'],now().isoformat())): return
        code=secrets.token_urlsafe(24)
        c.execute('INSERT INTO password_resets(user_id,digest,expires) VALUES(?,?,?)',(u['id'],hashlib.sha256(code.encode()).hexdigest(),(now()+timedelta(minutes=20)).isoformat()))
        if os.getenv('SMTP_HOST'):
            msg=EmailMessage(); msg['From']=os.environ['SMTP_FROM']; msg['To']=u['email']; msg['Subject']='Tatame — recuperação de senha'; msg.set_content('Código de recuperação (20 minutos): '+code)
            with smtplib.SMTP(os.environ['SMTP_HOST'],int(os.getenv('SMTP_PORT','587')),timeout=8) as smtp:
                smtp.starttls(context=ssl.create_default_context())
                if os.getenv('SMTP_USER'): smtp.login(os.environ['SMTP_USER'],os.environ['SMTP_PASSWORD'])
                smtp.send_message(msg)
        elif os.getenv('TATAME_REMOTE')!='1':
            c.execute('INSERT INTO demo_mail(user_id,code,created) VALUES(?,?,?)',(u['id'],code,now().isoformat()))
        else:
            # Remote demos use operator-only mailbox, never expose the token to the requester.
            c.execute('INSERT INTO demo_mail(user_id,code,created) VALUES(?,?,?)',(u['id'],code,now().isoformat()))
    @staticmethod
    def redefinir(c,d):
        r=one(c,'SELECT r.id,r.user_id FROM password_resets r JOIN users u ON u.id=r.user_id WHERE u.email=? AND u.active=1 AND r.digest=? AND r.used=0 AND r.expires>?',(d.email.strip().lower(),hashlib.sha256(d.code.encode()).hexdigest(),now().isoformat()))
        if not r: fail('Código inválido ou expirado.')
        c.execute('UPDATE users SET password=? WHERE id=?',(password_hash(d.password),r['user_id']))
        c.execute('UPDATE password_resets SET used=1 WHERE user_id=?',(r['user_id'],)); c.execute('DELETE FROM demo_mail WHERE user_id=?',(r['user_id'],)); c.execute('DELETE FROM sessions WHERE user_id=?',(r['user_id'],))
        audit(c,r['user_id'],'senha.recuperada','Senha redefinida'); return {'ok':True}
