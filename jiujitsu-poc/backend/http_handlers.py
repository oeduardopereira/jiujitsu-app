"""Middleware HTTP e tradução de exceções, registrados no app."""

import sqlite3
from backend.core import safe_origin
from backend.services.erros import RegistroErroService
from fastapi import HTTPException
from fastapi.responses import JSONResponse


async def guard(request,call_next):
    if request.method not in ('GET','HEAD','OPTIONS'):
        try: safe_origin(request)
        except HTTPException as e: return JSONResponse({'detail':e.detail},status_code=e.status_code)
    response=await call_next(request); response.headers['X-Content-Type-Options']='nosniff'; response.headers['Cache-Control']='no-store'; return response


async def integrity(request,e):
    RegistroErroService.registrarErro(request.method+' '+request.url.path,409)
    return JSONResponse({'detail':'Registro duplicado ou dados incompatíveis.'},status_code=409)


async def domain_error(request,e):
    RegistroErroService.registrarErro(request.method+' '+request.url.path,e.status_code)
    return JSONResponse({'detail':e.detail},status_code=e.status_code,headers=e.headers)


async def unexpected(request,e):
    RegistroErroService.registrarErro(request.method+' '+request.url.path,500)
    return JSONResponse({'detail':'Não foi possível completar a operação. Tente novamente.'},status_code=500)


def configure_http(app):
    app.middleware('http')(guard)
    app.add_exception_handler(sqlite3.IntegrityError, integrity)
    app.add_exception_handler(HTTPException, domain_error)
    app.add_exception_handler(Exception, unexpected)
