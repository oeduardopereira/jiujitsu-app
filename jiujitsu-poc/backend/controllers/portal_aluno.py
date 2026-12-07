"""Endpoints e autorização HTTP: portal_aluno."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.services.portal_aluno import PortalAlunoService
from fastapi import Request


router = APIRouter()


class PortalAlunoController:
    @staticmethod
    @router.get('/api/student/portal')
    def consultar(request: Request):
        with tx() as c:
            u = user(c, request, 'ALUNO')
            return PortalAlunoService.consultar(c, u)
