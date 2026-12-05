from contextlib import asynccontextmanager, contextmanager
from datetime import date, timedelta, datetime
from pathlib import Path
import re, secrets, sqlite3, os, asyncio
from fastapi import FastAPI, Request, HTTPException, Response
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .db import init, now, password_hash, password_ok, audit, BELTS
from .core import tx, rows, one, fail, user, safe_origin
from .services import (GerenteService, MatriculaService, RegraGraduacaoService, ChamadaService, GraduacaoService, AgendaService, TurmaService, AuthService, RegistroErroService, progress, professor_student)

@asynccontextmanager
async def lifespan(app):
    init(); upgrade(); upgrade_final(); configure_demo()
    task=asyncio.create_task(maintenance_loop()) if os.getenv("TATAME_MAINTENANCE")=="1" else None
    try: yield
    finally:
        if task:
            task.cancel()
            try: await task
            except asyncio.CancelledError: pass
app=FastAPI(title='Tatame | POC acadêmica',lifespan=lifespan)
@app.middleware('http')
async def guard(request,call_next):
    if request.method not in ('GET','HEAD','OPTIONS'):
        try: safe_origin(request)
        except HTTPException as e: return JSONResponse({'detail':e.detail},status_code=e.status_code)
    response=await call_next(request); response.headers['X-Content-Type-Options']='nosniff'; response.headers['Cache-Control']='no-store'; return response
@app.exception_handler(sqlite3.IntegrityError)
async def integrity(request,e):
    RegistroErroService.registrar(request.method+' '+request.url.path,409)
    return JSONResponse({'detail':'Registro duplicado ou dados incompatíveis.'},status_code=409)
@app.exception_handler(HTTPException)
async def domain_error(request,e):
    RegistroErroService.registrar(request.method+' '+request.url.path,e.status_code)
    return JSONResponse({'detail':e.detail},status_code=e.status_code,headers=e.headers)
@app.exception_handler(Exception)
async def unexpected(request,e):
    RegistroErroService.registrar(request.method+' '+request.url.path,500)
    return JSONResponse({'detail':'Não foi possível completar a operação. Tente novamente.'},status_code=500)
class Login(BaseModel): username:str; password:str
@app.get('/api/me')
def me(request:Request):
    with tx() as c: return user(c,request)
@app.post('/api/logout')
def logout(request:Request,response:Response):
    with tx(True) as c: c.execute('DELETE FROM sessions WHERE token=?',(request.cookies.get('tatame_session',''),))
    response.delete_cookie('tatame_session'); return {'ok':True}
class Manager(BaseModel):
    name:str; username:str; email:str; cpf:str; password:str=''; phone:str; birth:date; hired:date; salary_cents:int=Field(ge=0); shift:str

class Enrollment(BaseModel): student_id:int; class_id:int
class Rule(BaseModel): belt:str; degree:int; min_sessions:int=Field(gt=0)
class Attendance(BaseModel): present_ids:list[int]
class Graduation(BaseModel): student_id:int; exceptional:bool=False; target:str='next'; reason:str=''; expected_belt:str; expected_degree:int
@app.get('/api/health')
def health(): return {'status':'ok'}
class AuthController:
    @staticmethod
    @app.post('/api/login')
    def login(data:Login,response:Response):
        with tx(True) as c:
            token, payload=AuthService.autenticar(c,data.username,data.password)
            response.set_cookie('tatame_session',token,httponly=True,samesite='strict',secure=os.getenv('TATAME_REMOTE')=='1',max_age=28800)
            return payload

class AgendaController:
    @staticmethod
    @app.get('/api/public/agenda')
    def consultar_agenda(class_id:int|None=None,weekday:int|None=None,week:date|None=None):
        with tx() as c: return AgendaService.consultar_agenda(c,class_id,weekday,week)

class TurmaController:
    @staticmethod
    @app.get('/api/public/classes')
    def listar_turmas():
        with tx() as c: return TurmaService.listar_turmas_ativas(c)


class GerenteController:
    @staticmethod
    @app.get('/api/managers')
    def listar(request: Request, q: str=''):
        with tx() as c:
            user(c, request, 'ADMIN')
            return GerenteService.listar(c, q)

    @staticmethod
    @app.post('/api/managers', status_code=201)
    def criar(d: Manager, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.criar(c, d, u)

    @staticmethod
    @app.put('/api/managers/{id}')
    def atualizar(id: int, d: Manager, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.atualizar(c, id, d, u)

    @staticmethod
    @app.delete('/api/managers/{id}')
    def inativar(id: int, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return GerenteService.inativar(c, id, u)

class MatriculaController:
    @staticmethod
    @app.get('/api/enrollments')
    def listar(request: Request):
        with tx() as c:
            user(c, request, 'ADMIN', 'GERENTE')
            return MatriculaService.listar(c)

    @staticmethod
    @app.post('/api/enrollments', status_code=201)
    def matricular(d: Enrollment, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN', 'GERENTE')
            return MatriculaService.matricular(c, d, u)

class RegraGraduacaoController:
    @staticmethod
    @app.get('/api/rules')
    def listar(request: Request):
        with tx() as c:
            user(c, request, 'ADMIN', 'GERENTE')
            return RegraGraduacaoService.listar(c)

    @staticmethod
    @app.put('/api/rules')
    def salvar(d: Rule, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN', 'GERENTE')
            return RegraGraduacaoService.salvar(c, d, u)

class ChamadaController:
    @staticmethod
    @app.get('/api/lessons')
    def listar_aulas(request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return ChamadaService.listar_aulas(c, u)

    @staticmethod
    @app.get('/api/lessons/{id}/attendance')
    def abrir(id: int, request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return ChamadaService.abrir(c, id, u)

    @staticmethod
    @app.put('/api/lessons/{id}/attendance')
    def confirmar(id: int, d: Attendance, request: Request):
        with tx(True) as c:
            u = user(c, request, 'PROFESSOR')
            return ChamadaService.confirmar(c, id, d, u)

class GraduacaoController:
    @staticmethod
    @app.get('/api/graduations')
    def listar(request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return GraduacaoService.listar(c, u)

    @staticmethod
    @app.post('/api/graduations', status_code=201)
    def conceder(d: Graduation, request: Request):
        with tx(True) as c:
            u = user(c, request, 'PROFESSOR')
            return GraduacaoService.conceder(c, d, u)

from .extra import upgrade
from .final_features import upgrade_final
from .seed_extra import configure_demo
from .maintenance import maintenance_loop
ROOT=Path(__file__).resolve().parent.parent/'frontend'
app.mount('/static',StaticFiles(directory=ROOT),name='static')
@app.get('/')
def index(): return FileResponse(ROOT/'index.html')
