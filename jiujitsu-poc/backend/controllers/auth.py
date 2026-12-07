"""Endpoints e autorização HTTP: auth."""

from fastapi import APIRouter
import os
from backend.core import tx, user
from backend.models.auth import Login
from backend.services.auth import AuthService
from fastapi import Request, Response


router = APIRouter()


@router.get('/api/me')
def me(request:Request):
    with tx() as c: return user(c,request)


@router.post('/api/logout')
def logout(request:Request,response:Response):
    with tx(True) as c: c.execute('DELETE FROM sessions WHERE token=?',(request.cookies.get('tatame_session',''),))
    response.delete_cookie('tatame_session'); return {'ok':True}


@router.get('/api/health')
def health(): return {'status':'ok'}


class AuthController:
    @staticmethod
    @router.post('/api/login')
    def login(data:Login,response:Response):
        with tx(True) as c:
            token, payload=AuthService.autenticar(c,data.username,data.password)
            response.set_cookie('tatame_session',token,httponly=True,samesite='strict',secure=os.getenv('TATAME_REMOTE')=='1',max_age=28800)
            return payload
