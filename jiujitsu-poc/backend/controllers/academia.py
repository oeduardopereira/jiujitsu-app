"""Endpoints e autorização HTTP: academia."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.academia import Academy
from backend.services.academia import AcademiaService
from fastapi import Request


router = APIRouter()


class AcademiaController:
    @staticmethod
    @router.get('/api/academy')
    def consultar():
        with tx() as c:
            return AcademiaService.consultar(c)

    @staticmethod
    @router.put('/api/academy')
    def atualizar(d: Academy, request: Request):
        with tx(True) as c:
            u = user(c, request, 'ADMIN')
            return AcademiaService.atualizar(c, d, u)
