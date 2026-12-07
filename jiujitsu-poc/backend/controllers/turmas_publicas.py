"""Endpoints e autorização HTTP: turmas_publicas."""

from fastapi import APIRouter
from backend.core import tx
from backend.services.agenda import TurmaService


router = APIRouter()


class TurmaController:
    @staticmethod
    @router.get('/api/public/classes')
    def listar_turmas():
        with tx() as c: return TurmaService.listar_turmas_ativas(c)
