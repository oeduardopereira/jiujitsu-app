"""Persistência de regras, faturas e histórico de graduação."""
from backend.core import one, rows
from backend.models.graduacao import RegraGraduacao


class RegraGraduacaoDAO:
    @staticmethod
    def listarRegras(c):
        return rows(c, 'SELECT * FROM rules ORDER BY rowid')

    @staticmethod
    def buscarPorFaixaEGrau(c, faixa, grau):
        return one(c, 'SELECT min_sessions FROM rules WHERE belt=? AND degree=?', (faixa, grau))

    @staticmethod
    def buscarRegra(c, faixa, grau):
        r = RegraGraduacaoDAO.buscarPorFaixaEGrau(c, faixa, grau)
        return RegraGraduacao(faixa, grau, r['min_sessions']) if r else None

    @staticmethod
    def salvar(c, regra):
        c.execute('INSERT INTO rules VALUES(?,?,?) ON CONFLICT(belt,degree) DO UPDATE SET min_sessions=excluded.min_sessions', (regra.faixaOrigem, regra.grauOrigem, regra.minimoTreinos))


class FaturaDAO:
    @staticmethod
    def existeEmAtraso(c, alunoId):
        return bool(one(c, "SELECT 1 FROM invoices WHERE student_id=? AND status='Em atraso'", (alunoId,)))


class GraduacaoDAO:
    @staticmethod
    def buscarUltima(c, alunoId):
        return one(c, 'SELECT created FROM graduations WHERE student_id=? ORDER BY id DESC LIMIT 1', (alunoId,))

    @staticmethod
    def listarHistorico(c, professorId):
        return rows(c, 'SELECT g.*,u.name student FROM graduations g JOIN users u ON u.id=g.student_id WHERE g.professor_id=? ORDER BY g.id DESC', (professorId,))

    @staticmethod
    def salvar(c, graduacao):
        return c.execute('INSERT INTO graduations(student_id,professor_id,old_belt,old_degree,new_belt,new_degree,kind,reason,created) VALUES(?,?,?,?,?,?,?,?,?)', graduacao.valores()).lastrowid

    @staticmethod
    def vincularPresencas(c, graduacaoId, aulaIds, alunoId):
        c.executemany('INSERT INTO graduation_attendance VALUES(?,?,?)', [(graduacaoId, lid, alunoId) for lid in aulaIds])
