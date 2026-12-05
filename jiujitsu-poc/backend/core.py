"""Connection, transactions, and request authentication shared by controllers."""
from contextlib import contextmanager
from fastapi import HTTPException
from .db import connect, now

@contextmanager
def tx(write=False):
    c = connect()
    try:
        if write:
            c.execute('BEGIN IMMEDIATE')
        yield c
        c.commit()
    except:
        c.rollback()
        raise
    finally:
        c.close()

def fail(message, status=400):
    raise HTTPException(status, message)

def rows(c, q, args=()):
    return [dict(r) for r in c.execute(q, args)]

def one(c, q, args=()):
    r = c.execute(q, args).fetchone()
    return dict(r) if r else None

def user(c, request, *roles):
    token = request.cookies.get('tatame_session', '')
    u = one(c, 'SELECT u.id,u.name,u.username,u.role,u.active FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.token=? AND s.expires>?', (token, now().isoformat()))
    if not u or not u['active']:
        fail('Faça login para continuar.', 401)
    if roles and u['role'] not in roles:
        fail('Você não possui permissão para esta operação.', 403)
    return u

def safe_origin(request):
    origin = request.headers.get('origin')
    if origin and origin != f"{request.url.scheme}://{request.headers.get('host')}":
        fail('Origem não autorizada.', 403)
