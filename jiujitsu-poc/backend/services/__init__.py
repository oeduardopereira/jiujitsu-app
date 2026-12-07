"""Serviços por domínio; reexportações para compatibilidade com scripts e testes existentes."""

from backend.models.publicos import (
    ResumoAulaDTO,
    ResumoTurmaDTO,
)
from backend.repositories.agenda import (
    AulaDAO,
    MatriculaDAO,
    TurmaDAO,
    HorarioTurmaDAO,
)
from backend.services.agenda import (
    AgendaService,
    TurmaService,
)
from backend.services.aulas import (
    lesson,
    roster,
    lesson_phase,
    available,
    lesson_summary,
    ChamadaService,
)
from backend.services.auth import (
    AuthService,
)
from backend.services.erros import (
    RegistroErroService,
)
from backend.services.gerentes import (
    manager_values,
    GerenteService,
)
from backend.services.graduacao import (
    next_rank,
    progress,
    professor_student,
    RegraGraduacaoService,
    GraduacaoService,
)
from backend.services.matriculas import (
    MatriculaService,
)

__all__ = [
    'manager_values',
    'next_rank',
    'lesson',
    'roster',
    'lesson_phase',
    'available',
    'lesson_summary',
    'progress',
    'professor_student',
    'GerenteService',
    'MatriculaService',
    'RegraGraduacaoService',
    'ChamadaService',
    'GraduacaoService',
    'AulaDAO',
    'MatriculaDAO',
    'RegistroErroService',
    'TurmaDAO',
    'HorarioTurmaDAO',
    'ResumoAulaDTO',
    'ResumoTurmaDTO',
    'AgendaService',
    'TurmaService',
    'AuthService',
]
