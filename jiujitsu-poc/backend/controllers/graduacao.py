"""Endpoints e autorização HTTP: graduacao."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.graduacao import Graduation
from backend.services.graduacao import GraduacaoService
from fastapi import Request


router = APIRouter()


class GraduacaoController:
    @staticmethod
    @router.get('/api/graduations')
    def listar(request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return GraduacaoService.listar(c, u)

    @staticmethod
    @router.post('/api/graduations', status_code=201)
    def conceder(d: Graduation, request: Request):
        with tx(True) as c:
            u = user(c, request, 'PROFESSOR')
            return GraduacaoService.conceder(c, d, u)
