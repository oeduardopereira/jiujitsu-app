"""Regras de negócio: matriculas."""

from backend.core import fail, one, rows
from backend.db import audit, now
from backend.repositories.agenda import MatriculaDAO, TurmaDAO
from backend.repositories.alunos import AlunoDAO
from backend.models.matriculas import OpcoesMatricula, Matricula


class MatriculaService:
    @staticmethod
    def montarOpcoes(c):
        return OpcoesMatricula(students=AlunoDAO.buscarAtivos(c), classes=TurmaDAO.buscarAtivasComVagas(c), enrollments=MatriculaDAO.listarAtivas(c))

    @staticmethod
    def matricular(c,d,u):
        t = TurmaDAO.buscarPorId(c, d.class_id)
        a = AlunoDAO.buscarPorId(c, d.student_id) if t else None
        if not t or not a or not a['active']:
            fail('Aluno ou turma inexistente/inativo.')
        if MatriculaDAO.existeAtiva(c, d.student_id, d.class_id):
            fail('Aluno já matriculado nesta turma.', 409)
        if MatriculaDAO.contarAtivasPorTurma(c, d.class_id) >= t['capacity']:
            fail('Turma sem vagas.', 409)
        matricula = Matricula(d.student_id, d.class_id)
        MatriculaDAO.salvar(c, matricula)
        audit(c, u['id'], 'matricula.criar', f'{d.student_id}/{d.class_id}')
        return {'ok': True}


def check_enroll(c,sid,tid):
    t=one(c,'SELECT * FROM classes WHERE id=? AND active=1',(tid,))
    if not t or not one(c,'SELECT 1 FROM students s JOIN users u ON u.id=s.id WHERE s.id=? AND u.active=1',(sid,)): fail('Aluno ou turma inativo/inexistente.')
    if one(c,'SELECT 1 FROM enrollments WHERE student_id=? AND class_id=? AND active=1',(sid,tid)): fail('Aluno já matriculado.',409)
    if one(c,'SELECT COUNT(*) n FROM enrollments WHERE class_id=? AND active=1',(tid,))['n']>=t['capacity']: fail('Turma sem vagas.',409)


class SolicitacaoService:
    @staticmethod
    def solicitar(c,d,u):
        check_enroll(c, u['id'], d.class_id)
        if one(c, "SELECT 1 FROM requests WHERE student_id=? AND class_id=? AND status='Pendente'", (u['id'], d.class_id)):
            fail('Solicitação já pendente.', 409)
        c.execute("INSERT INTO requests(student_id,class_id,status,created) VALUES(?,?,'Pendente',?)", (u['id'], d.class_id, now().isoformat()))
        return {'ok': True}

    @staticmethod
    def listar(c):
        return rows(c, 'SELECT r.*,u.name student,t.name class_name FROM requests r JOIN users u ON r.student_id=u.id JOIN classes t ON r.class_id=t.id ORDER BY r.id DESC')

    @staticmethod
    def decidir(c,id,d,u):
        r = one(c, 'SELECT * FROM requests WHERE id=?', (id,))
        if not r or r['status'] != 'Pendente':
            fail('Solicitação não está pendente.', 409)
        if d.approve:
            check_enroll(c, r['student_id'], r['class_id'])
            c.execute('INSERT INTO enrollments(student_id,class_id) VALUES(?,?) ON CONFLICT(student_id,class_id) DO UPDATE SET active=1', (r['student_id'], r['class_id']))
        c.execute('UPDATE requests SET status=?,decided_by=? WHERE id=?', ('Aprovada' if d.approve else 'Recusada', u['id'], id))
        audit(c, u['id'], 'solicitacao.decidir', id)
        return {'ok': True}


class EncerramentoMatriculaService:
    @staticmethod
    def encerrar(c,id,u):
        if not c.execute('UPDATE enrollments SET active=0 WHERE id=? AND active=1', (id,)).rowcount:
            fail('Matrícula não encontrada.', 404)
        audit(c, u['id'], 'matricula.encerrar', id)
        return {'ok': True}


class CancelamentoVinculoService:
    @staticmethod
    def cancelar(c,u):
        sid=u['id']; c.execute('UPDATE enrollments SET active=0 WHERE student_id=?',(sid,)); c.execute("UPDATE requests SET status='Recusada' WHERE student_id=? AND status='Pendente'",(sid,)); c.execute('UPDATE users SET active=0 WHERE id=?',(sid,)); c.execute('DELETE FROM sessions WHERE user_id=?',(sid,)); audit(c,sid,'aluno.cancelar_vinculo','Histórico preservado'); return {'ok':True}
