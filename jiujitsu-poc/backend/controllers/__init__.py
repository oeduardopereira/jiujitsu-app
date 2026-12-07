"""Registro dos endpoints do Tatame, na ordem original."""

from backend.controllers.auth import router as auth_router
from backend.controllers.agenda import router as agenda_router
from backend.controllers.turmas_publicas import router as turmas_publicas_router
from backend.controllers.gerentes import router as gerentes_router
from backend.controllers.matriculas import router as matriculas_router
from backend.controllers.regras_graduacao import router as regras_graduacao_router
from backend.controllers.chamada import router as chamada_router
from backend.controllers.graduacao import router as graduacao_router
from backend.controllers.academia import router as academia_router
from backend.controllers.pessoas import router as pessoas_router
from backend.controllers.gestao_turmas import router as gestao_turmas_router
from backend.controllers.agendamento import router as agendamento_router
from backend.controllers.portal_aluno import router as portal_aluno_router
from backend.controllers.pagamentos import router as pagamentos_router
from backend.controllers.solicitacoes import router as solicitacoes_router
from backend.controllers.encerramento_matricula import router as encerramento_matricula_router
from backend.controllers.perfil import router as perfil_router
from backend.controllers.recuperacao import router as recuperacao_router
from backend.controllers.relatorios import router as relatorios_router
from backend.controllers.estoque import router as estoque_router
from backend.controllers.salarios import router as salarios_router
from backend.controllers.acompanhamento import router as acompanhamento_router
from backend.controllers.alteracao_aula import router as alteracao_aula_router
from backend.controllers.cancelamento_vinculo import router as cancelamento_vinculo_router


def register_controllers(app):
    app.include_router(auth_router)
    app.include_router(agenda_router)
    app.include_router(turmas_publicas_router)
    app.include_router(gerentes_router)
    app.include_router(matriculas_router)
    app.include_router(regras_graduacao_router)
    app.include_router(chamada_router)
    app.include_router(graduacao_router)
    app.include_router(academia_router)
    app.include_router(pessoas_router)
    app.include_router(gestao_turmas_router)
    app.include_router(agendamento_router)
    app.include_router(portal_aluno_router)
    app.include_router(pagamentos_router)
    app.include_router(solicitacoes_router)
    app.include_router(encerramento_matricula_router)
    app.include_router(perfil_router)
    app.include_router(recuperacao_router)
    app.include_router(relatorios_router)
    app.include_router(estoque_router)
    app.include_router(salarios_router)
    app.include_router(acompanhamento_router)
    app.include_router(alteracao_aula_router)
    app.include_router(cancelamento_vinculo_router)
