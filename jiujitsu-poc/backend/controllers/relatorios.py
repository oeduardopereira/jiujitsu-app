"""Endpoints e autorização HTTP: relatorios."""

from fastapi import APIRouter
from backend.constants import MANAGEMENT
from backend.core import tx, user
from backend.services.relatorios import RelatorioService
from fastapi import Request


router = APIRouter()


class RelatorioController:
    @staticmethod
    @router.get('/api/reports/overview')
    def geral(request:Request):
        with tx() as c: user(c,request,'ADMIN'); return RelatorioService.geral(c)
    @staticmethod
    @router.get('/api/reports/overdue')
    def inadimplencia(request:Request):
        with tx() as c: user(c,request,*MANAGEMENT); return RelatorioService.inadimplencia(c)
