"""Acesso a dados (DAOs): agenda."""

from backend.core import rows, one
from datetime import datetime


class AulaDAO:
    @staticmethod
    def buscarDaSemana(c, start, end, turmaId=None, dia=None):
        aulas = rows(c, """SELECT l.id,l.class_id,c.name class_name,u.name professor,l.starts,l.duration,l.status,l.kind FROM lessons l JOIN classes c ON c.id=l.class_id JOIN users u ON u.id=l.professor_id WHERE c.active=1 AND substr(l.starts,1,10)>=? AND substr(l.starts,1,10)<? ORDER BY l.starts""", (str(start),str(end)))
        return [a for a in aulas if (turmaId is None or a['class_id']==turmaId) and (dia is None or datetime.fromisoformat(a['starts']).weekday()==dia)]


    @staticmethod
    def buscarPorId(c, id, professor_id):
        return one(c, 'SELECT l.*,t.name class_name FROM lessons l JOIN classes t ON t.id=l.class_id WHERE l.id=? AND l.professor_id=? AND t.professor_id=?', (id, professor_id, professor_id))

    @staticmethod
    def finalizar(c, id, confirmed):
        c.execute('UPDATE lessons SET confirmed=COALESCE(confirmed,?) WHERE id=?', (confirmed, id))


class MatriculaDAO:
    @staticmethod
    def contarAtivasPorTurmas(c, ids=None):
        return {r['class_id']: r['total'] for r in rows(c, "SELECT e.class_id,COUNT(*) total FROM enrollments e JOIN users u ON u.id=e.student_id WHERE e.active=1 AND u.active=1 GROUP BY e.class_id") if ids is None or r['class_id'] in ids}


    @staticmethod
    def existeAtiva(c, alunoId, turmaId):
        return one(c, 'SELECT id FROM enrollments WHERE student_id=? AND class_id=? AND active=1', (alunoId, turmaId)) is not None

    @staticmethod
    def contarAtivasPorTurma(c, turmaId):
        return c.execute('SELECT COUNT(*) FROM enrollments WHERE class_id=? AND active=1', (turmaId,)).fetchone()[0]

    @staticmethod
    def salvar(c, matricula):
        c.execute('INSERT INTO enrollments(student_id,class_id) VALUES(?,?) ON CONFLICT(student_id,class_id) DO UPDATE SET active=1', (matricula.alunoId, matricula.turmaId))

    @staticmethod
    def listarAtivas(c):
        return rows(c, 'SELECT e.id,u.name student,t.name class_name FROM enrollments e JOIN users u ON u.id=e.student_id JOIN classes t ON t.id=e.class_id WHERE e.active=1 ORDER BY t.name,u.name')

    @staticmethod
    def buscarAtivasPorTurma(c, turmaId):
        return rows(c, 'SELECT u.id,u.name,0 present FROM enrollments e JOIN users u ON u.id=e.student_id WHERE e.class_id=? AND e.active=1 AND u.active=1 ORDER BY u.name', (turmaId,))

    @staticmethod
    def buscarAtivasPorProfessor(c, professorId):
        return rows(c, 'SELECT DISTINCT e.student_id FROM enrollments e JOIN classes t ON t.id=e.class_id JOIN users u ON u.id=e.student_id WHERE e.active=1 AND t.active=1 AND t.professor_id=? AND u.active=1', (professorId,))

    @staticmethod
    def buscarAtivaPorAlunoEProfessor(c, alunoId, professorId):
        return one(c, 'SELECT 1 FROM enrollments e JOIN classes t ON t.id=e.class_id JOIN users u ON u.id=e.student_id WHERE e.student_id=? AND e.active=1 AND t.active=1 AND t.professor_id=? AND u.active=1', (alunoId, professorId))


class TurmaDAO:
    @staticmethod
    def buscarAtivas(c):
        return rows(c,'SELECT c.id,c.name,c.level,c.age_group,u.name professor FROM classes c JOIN users u ON u.id=c.professor_id WHERE c.active=1 ORDER BY c.name')


    @staticmethod
    def buscarPorId(c, id):
        return one(c, 'SELECT * FROM classes WHERE id=? AND active=1', (id,))

    @staticmethod
    def buscarAtivasComVagas(c):
        return rows(c, 'SELECT c.id,c.name,c.capacity,(SELECT COUNT(*) FROM enrollments e WHERE e.class_id=c.id AND e.active=1) enrolled FROM classes c WHERE c.active=1 ORDER BY name')


class HorarioTurmaDAO:
    @staticmethod
    def listar(c, turma_id):
        return rows(c,'SELECT weekday,start,duration FROM schedules WHERE class_id=? ORDER BY weekday,start',(turma_id,))
