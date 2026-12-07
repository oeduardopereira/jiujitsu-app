"""Regras de negócio: graduacao."""

from backend.core import fail
from backend.db import BELTS, audit, now
from backend.repositories.agenda import MatriculaDAO
from backend.repositories.alunos import AlunoDAO
from backend.repositories.graduacao import RegraGraduacaoDAO, FaturaDAO, GraduacaoDAO
from backend.repositories.presencas import PresencaDAO
from backend.models.graduacao import DetalheGraduacaoDTO, ItemGraduacaoDTO, InformacaoRegraGraduacao, RegraGraduacao, Graduacao


def next_rank(b, d):
    if b not in BELTS or not 0 <= d <= 4 or b == 'Preta':
        return None
    return (b, d + 1) if d < 4 else (BELTS[BELTS.index(b) + 1], 0)


def progress(c, sid):
    s = AlunoDAO.buscarPorId(c, sid)
    if not s:
        fail('Aluno não encontrado.', 404)
    last = GraduacaoDAO.buscarUltima(c, sid)
    since = last['created'] if last else s['started']
    attendance = PresencaDAO.buscarNoCiclo(c, sid, since)
    overdue = FaturaDAO.existeEmAtraso(c, sid)
    rule = RegraGraduacaoDAO.buscarPorFaixaEGrau(c, s['belt'], s['degree'])
    nxt = next_rank(s['belt'], s['degree'])
    n = rule['min_sessions'] if rule else None
    return DetalheGraduacaoDTO(**s, count=len(attendance), required=n, overdue=overdue, eligible=bool(s['active'] and nxt and n and (len(attendance) >= n) and (not overdue)), next=nxt, lesson_ids=[a['lesson_id'] for a in attendance])


def professor_student(c, sid, prof):
    if not MatriculaDAO.buscarAtivaPorAlunoEProfessor(c, sid, prof):
        fail('Aluno não pertence às suas turmas ativas.', 403)


class RegraGraduacaoService:
    @staticmethod
    def listarRegras(c):
        return [RegraGraduacaoService.montarInformacao(r) for r in RegraGraduacaoDAO.listarRegras(c)]

    @staticmethod
    def montarInformacao(regra):
        return InformacaoRegraGraduacao(**regra)

    @staticmethod
    def validarMinimoTreinos(minimo):
        # A validação HTTP de N > 0 continua no Pydantic (422).
        if minimo <= 0:
            fail('Número mínimo de treinos inválido.')

    @staticmethod
    def atualizarMinimoTreinos(c,d,u):
        RegraGraduacaoService.validarMinimoTreinos(d.min_sessions)
        if not next_rank(d.belt, d.degree):
            fail('Transição inválida.')
        regra = RegraGraduacaoDAO.buscarRegra(c, d.belt, d.degree)
        if regra is None:
            regra = RegraGraduacao(d.belt, d.degree)
        regra.setMinimoTreinos(d.min_sessions)
        RegraGraduacaoDAO.salvar(c, regra)
        audit(c, u['id'], 'regra.editar', d.model_dump())
        return {'ok': True}


class GraduacaoService:
    @staticmethod
    def listarAlunosDoProfessor(c,u):
        students = MatriculaDAO.buscarAtivasPorProfessor(c, u['id'])
        data = [ItemGraduacaoDTO(**GraduacaoService.avaliarElegibilidade(c, u['id'], s['student_id'])) for s in students]
        return {'students': data, 'history': GraduacaoDAO.listarHistorico(c, u['id'])}

    @staticmethod
    def avaliarElegibilidade(c, professorId, alunoId):
        professor_student(c, alunoId, professorId)
        return progress(c, alunoId)

    @staticmethod
    def identificarAptos(c, alunos):
        return [x['name'] for x in alunos if progress(c, x['id'])['eligible']]

    @staticmethod
    def graduar(c,d,u):
        p = GraduacaoService.avaliarElegibilidade(c, u['id'], d.student_id)
        if (p['belt'], p['degree']) != (d.expected_belt, d.expected_degree):
            fail('Graduação mudou. Atualize a lista.', 409)
        if not p['next']:
            fail('Aluno já está na faixa máxima.')
        if d.exceptional:
            if not d.reason.strip():
                fail('Justificativa obrigatória.')
            if d.target not in ('next', 'belt'):
                fail('Tipo inválido.')
            nxt = (BELTS[BELTS.index(p['belt']) + 1], 0) if d.target == 'belt' else tuple(p['next'])
        else:
            if not p['eligible']:
                fail('Aluno não atende aos critérios regulares.', 409)
            nxt = tuple(p['next'])
        graduacao = Graduacao(d.student_id, u['id'], p['belt'], p['degree'], *nxt, 'Excepcional' if d.exceptional else 'Normal', d.reason.strip() if d.exceptional else '', now().isoformat())
        id = GraduacaoDAO.salvar(c, graduacao)
        if not d.exceptional:
            GraduacaoDAO.vincularPresencas(c, id, p['lesson_ids'], d.student_id)
        AlunoDAO.atualizar(c, d.student_id, *nxt)
        audit(c, u['id'], 'graduacao.conceder', id)
        return {'belt': nxt[0], 'degree': nxt[1]}
