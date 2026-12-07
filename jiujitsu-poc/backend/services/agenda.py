"""Regras de negócio: agenda."""

from backend.db import now
from backend.models.publicos import ResumoAula, ResumoTurmaDTO
from backend.repositories.agenda import AulaDAO, HorarioTurmaDAO, MatriculaDAO, TurmaDAO
from datetime import timedelta


class AgendaService:
    @staticmethod
    def obterAgenda(c, class_id=None, weekday=None, week=None):
        start=week or now().date(); start-=timedelta(days=start.weekday()); end=start+timedelta(days=7)
        data=AulaDAO.buscarDaSemana(c,start,end,class_id,weekday)
        counts=MatriculaDAO.contarAtivasPorTurmas(c,{a['class_id'] for a in data}) if data else {}
        for a in data: a['enrolled']=counts.get(a['class_id'],0)
        return {'week':str(start),'lessons':[ResumoAula(**x) for x in data]}


class TurmaService:
    @staticmethod
    def listar_turmas_ativas(c):
        data=TurmaDAO.buscarAtivas(c)
        return [ResumoTurmaDTO(**t,schedules=HorarioTurmaDAO.listar(c,t['id'])) for t in data]
