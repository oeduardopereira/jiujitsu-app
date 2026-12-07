"""Endpoints e autorização HTTP: agenda."""

from fastapi import APIRouter
from backend.core import tx
from backend.services.agenda import AgendaService
from datetime import date


router = APIRouter()


class AgendaController:
    @staticmethod
    @router.get('/api/public/agenda', name='consultar_agenda')
    def consultarAgenda(class_id:int|None=None,weekday:int|None=None,week:date|None=None):
        with tx() as c: return AgendaService.obterAgenda(c,class_id,weekday,week)
