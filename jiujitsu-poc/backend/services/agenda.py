"""Regras de negócio: agenda."""

from backend.db import now
from backend.models.publicos import ResumoAulaDTO, ResumoTurmaDTO
from backend.repositories.agenda import AulaDAO, HorarioTurmaDAO, MatriculaDAO, TurmaDAO
from datetime import datetime, timedelta


class AgendaService:
    @staticmethod
    def consultar_agenda(c, class_id=None, weekday=None, week=None):
        start=week or now().date(); start-=timedelta(days=start.weekday()); end=start+timedelta(days=7)
        data=AulaDAO.consultar_semana(c,start,end)
        counts=MatriculaDAO.contar_inscritos_por_turma(c)
        for a in data: a['enrolled']=counts.get(a['class_id'],0)
        return {'week':str(start),'lessons':[ResumoAulaDTO(**x) for x in data if (class_id is None or x['class_id']==class_id) and (weekday is None or datetime.fromisoformat(x['starts']).weekday()==weekday)]}


class TurmaService:
    @staticmethod
    def listar_turmas_ativas(c):
        data=TurmaDAO.listar_ativas(c)
        return [ResumoTurmaDTO(**t,schedules=HorarioTurmaDAO.listar(c,t['id'])) for t in data]
