"""Acesso a dados (DAOs): agenda."""

from backend.core import rows


class AulaDAO:
    @staticmethod
    def consultar_semana(c, start, end):
        return rows(c, """SELECT l.id,l.class_id,c.name class_name,u.name professor,l.starts,l.duration,l.status,l.kind FROM lessons l JOIN classes c ON c.id=l.class_id JOIN users u ON u.id=l.professor_id WHERE c.active=1 AND substr(l.starts,1,10)>=? AND substr(l.starts,1,10)<? ORDER BY l.starts""", (str(start),str(end)))


class MatriculaDAO:
    @staticmethod
    def contar_inscritos_por_turma(c):
        return {r['class_id']: r['total'] for r in rows(c, "SELECT e.class_id,COUNT(*) total FROM enrollments e JOIN users u ON u.id=e.student_id WHERE e.active=1 AND u.active=1 GROUP BY e.class_id")}


class TurmaDAO:
    @staticmethod
    def listar_ativas(c):
        return rows(c,'SELECT c.id,c.name,c.level,c.age_group,u.name professor FROM classes c JOIN users u ON u.id=c.professor_id WHERE c.active=1 ORDER BY c.name')


class HorarioTurmaDAO:
    @staticmethod
    def listar(c, turma_id):
        return rows(c,'SELECT weekday,start,duration FROM schedules WHERE class_id=? ORDER BY weekday,start',(turma_id,))
