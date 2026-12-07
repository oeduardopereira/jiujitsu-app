"""Endpoints e autorização HTTP: chamada."""

from fastapi import APIRouter
from backend.core import tx, user
from backend.models.aulas import Attendance
from backend.services.aulas import ChamadaService
from fastapi import Request


router = APIRouter()


class ChamadaController:
    @staticmethod
    @router.get('/api/lessons')
    def listar_aulas(request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return ChamadaService.listar_aulas(c, u)

    @staticmethod
    @router.get('/api/lessons/{id}/attendance')
    def abrir(id: int, request: Request):
        with tx() as c:
            u = user(c, request, 'PROFESSOR')
            return ChamadaService.abrir(c, id, u)

    @staticmethod
    @router.put('/api/lessons/{id}/attendance')
    def confirmar(id: int, d: Attendance, request: Request):
        with tx(True) as c:
            u = user(c, request, 'PROFESSOR')
            return ChamadaService.confirmar(c, id, d, u)
