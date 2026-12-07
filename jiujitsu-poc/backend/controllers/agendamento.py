"""Endpoints e autorização HTTP: agendamento."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.aulas import LessonData
from backend.services.aulas import AgendamentoService
from fastapi import Request


router = APIRouter()


class AgendamentoController:
    @staticmethod
    @router.get('/api/professor/classes')
    def listar_turmas(request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return AgendamentoService.listar_turmas(c, u)

    @staticmethod
    @router.post('/api/lessons', status_code=201)
    def agendar(d: LessonData, request: Request):
        with tx(True) as c:
            u = user(c, request, 'PROFESSOR')
            return AgendamentoService.agendar(c, d, u)
