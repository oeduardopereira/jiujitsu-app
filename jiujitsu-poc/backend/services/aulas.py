"""Regras de negócio: aulas."""

from backend.core import fail, one, rows
from backend.db import TZ, audit, now
from backend.services.graduacao import GraduacaoService
from backend.repositories.agenda import AulaDAO, MatriculaDAO
from backend.repositories.presencas import PresencaDAO
from backend.models.aulas import ItemChamadaDTO, Aula, Presenca
from backend.services.turmas import class_list
from datetime import datetime, timedelta


def lesson(c, id, prof):
    l = AulaDAO.buscarPorId(c, id, prof)
    if not l:
        fail('Aula não encontrada ou não autorizada.', 404)
    return Aula(l)


def roster(c, l):
    if l['confirmed']:
        return [ItemChamadaDTO(**x) for x in PresencaDAO.buscarPorAula(c, l['id'])]
    return [ItemChamadaDTO(**x) for x in MatriculaDAO.buscarAtivasPorTurma(c, l['class_id'])]


def lesson_phase(l, at=None):
    return Aula(l).fase(at or now())


def available(l):
    return Aula(l).podeRegistrarChamada(now())


def lesson_summary(l, at=None):
    phase = lesson_phase(l, at)
    return {**l, 'phase': phase, 'available': phase == 'live'}


class ChamadaService:
    @staticmethod
    def listar_aulas(c,u):
        data = rows(c, 'SELECT l.*,t.name class_name FROM lessons l JOIN classes t ON t.id=l.class_id WHERE l.professor_id=? AND t.professor_id=? ORDER BY l.starts DESC', (u['id'], u['id']))
        at = now()
        return [lesson_summary(l, at) for l in data]

    @staticmethod
    def obterAlunosParaChamada(c,id,u):
        l = lesson(c, id, u['id'])
        summary = lesson_summary(l)
        return {'lesson': summary, 'students': roster(c, l) if summary['available'] or l['confirmed'] else [], 'available': summary['available']}

    @staticmethod
    def salvarPresencasEmLote(c,id,d,u):
        l = lesson(c, id, u['id'])
        if not available(l):
            fail('Só é possível finalizar a chamada de uma aula em andamento.', 409)
        students = roster(c, l)
        ids = {x['id'] for x in students}
        present = set(d.present_ids)
        if not ids or not present <= ids or len(present) != len(d.present_ids):
            fail('Lista de alunos inválida.')
        presencas = [Presenca(id, sid, sid in present) for sid in ids]
        PresencaDAO.salvarLote(c, presencas)
        AulaDAO.finalizar(c, id, now().isoformat())
        audit(c, u['id'], 'aula.finalizar', id)
        return {'present': len(present), 'absent': len(ids - present), 'eligible': GraduacaoService.identificarAptos(c, students)}


class AgendamentoService:
    @staticmethod
    def listar_turmas(c,u):
        return class_list(c, u['id'])

    @staticmethod
    def agendar(c,d,u):
        t = one(c, 'SELECT * FROM classes WHERE id=? AND active=1 AND professor_id=?', (d.class_id, u['id']))
        if not t:
            fail('Turma não autorizada.', 403)
        dt = datetime.combine(d.day, d.start, TZ)
        end = dt + timedelta(minutes=d.duration)
        if dt <= now():
            fail('Escolha um horário futuro.')
        if d.kind == 'Regular' and (not one(c, 'SELECT 1 FROM schedules WHERE class_id=? AND weekday=? AND start=?', (d.class_id, d.day.weekday(), d.start.strftime('%H:%M')))):
            fail('Aula regular deve coincidir com a grade da turma.')
        for l in rows(c, "SELECT starts,duration FROM lessons WHERE professor_id=? AND status<>'Cancelada'", (u['id'],)):
            other = datetime.fromisoformat(l['starts'])
            if dt < other + timedelta(minutes=l['duration']) and other < end:
                fail('Conflito de horário com outra aula.', 409)
        if d.kind == 'Regular' and one(c, "SELECT 1 FROM lessons WHERE class_id=? AND starts=? AND kind='Regular'", (d.class_id, dt.isoformat())):
            fail('Aula regular já cadastrada.', 409)
        id = c.execute("INSERT INTO lessons(class_id,professor_id,starts,duration,status,kind) VALUES(?,?,?,?,'Agendada',?)", (d.class_id, u['id'], dt.isoformat(), d.duration, d.kind)).lastrowid
        audit(c, u['id'], 'aula.agendar', id)
        return {'id': id}


class AlteracaoAulaService:
    @staticmethod
    def validar(c,id,u):
        l=one(c,'SELECT l.* FROM lessons l JOIN classes t ON t.id=l.class_id WHERE l.id=? AND l.professor_id=? AND t.professor_id=? AND t.active=1',(id,u['id'],u['id']))
        if not l: fail('Aula não autorizada.',403)
        if datetime.fromisoformat(l['starts'])<=now() or l['status']=='Cancelada' or l['confirmed'] or one(c,'SELECT 1 FROM attendance WHERE lesson_id=?',(id,)): fail('Aula iniciada, cancelada ou com presença registrada.',409)
        return l
    @staticmethod
    def cancelar(c,id,d,u):
        AlteracaoAulaService.validar(c,id,u)
        if not d.reason.strip(): fail('Informe o motivo do cancelamento.')
        c.execute("UPDATE lessons SET status='Cancelada',cancel_reason=? WHERE id=?",(d.reason.strip(),id)); audit(c,u['id'],'aula.cancelar',id); return {'ok':True}
    @staticmethod
    def remarcar(c,id,d,u):
        l=AlteracaoAulaService.validar(c,id,u)
        try: dt=datetime.combine(d.day,datetime.strptime(d.start,'%H:%M').time(),TZ)
        except ValueError: fail('Horário inválido.')
        if dt<=now(): fail('Escolha um horário futuro.')
        for x in rows(c,"SELECT starts,duration FROM lessons WHERE professor_id=? AND id<>? AND status<>'Cancelada'",(u['id'],id)):
            other=datetime.fromisoformat(x['starts'])
            if dt<other+timedelta(minutes=x['duration']) and other<dt+timedelta(minutes=d.duration): fail('Conflito de horário.',409)
        c.execute("UPDATE lessons SET starts=?,duration=?,status='Remarcada' WHERE id=?",(dt.isoformat(),d.duration,id)); audit(c,u['id'],'aula.remarcar',id); return {'ok':True}
