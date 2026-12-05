# Matriz de rastreabilidade — Sprint 4 / Tatame v3

Referência: documento final de 65 páginas, US p. 3–14, prioridades p. 15–16, UC p. 19–30. G.11 não consta da tabela de prioridades, mas existe no texto. A coluna de cobertura significa protótipo demonstrável, não cumprimento integral de todos os requisitos de produção.

| US | UC relacionado | Controller | Service | Cobertura / limitação |
|---|---|---|---|---|
| V.01 | UC.01 | AgendaController | AgendaService | Agenda pública e filtros |
| V.02 | — | TurmaController | TurmaService | Turmas ativas |
| U.01 | UC.02 | AuthController | AuthService | Login e sessão |
| U.02 | — | PerfilController | PerfilService | Nome, e-mail, senha |
| U.03 | UC.02 FA-4 | RecuperacaoController | RecuperacaoService | Código expirável, SMTP opcional / caixa simulada |
| AD.01 | — | AcademiaController | AcademiaService | Nome/endereço; símbolo textual e provedor simulado |
| AD.02 | — | GerenteController | GerenteService | Cadastro, edição, busca, inativação |
| AD.03 | — | RelatorioController | RelatorioService | Indicadores e faturamento |
| G.01 | — | CadastroPessoaController | CadastroPessoaService | Professor, bloqueio de inativação se turma ativa |
| G.02 | UC.04 | CadastroPessoaController | CadastroPessoaService | Aluno, plano, responsável, inativação |
| G.03 | — | EstoqueController | EstoqueService | Cadastro/edição e baixa na venda |
| G.04 | — | SalarioController | SalarioService | Salário e histórico (também no editor de professor) |
| G.05 | UC.03 | GestaoTurmaController | GestaoTurmaService | Turmas e horários; inativação e restrição de troca de professor com aulas |
| G.06 | UC.04 | MatriculaController | MatriculaService | Vagas, duplicidade, múltiplas turmas |
| G.07 | — | EncerramentoMatriculaController | EncerramentoMatriculaService | Preserva histórico |
| G.08 | — | RelatorioController | RelatorioService | Faturas atrasadas, dias e valor |
| G.09 | UC.06 | PagamentoController | PagamentoService | Pagamento manual irrepetível |
| G.10 | UC.05 | RegraGraduacaoController | RegraGraduacaoService | Regras por transição |
| G.11 | — | SolicitacaoController | SolicitacaoService | Aprovar/recusar com revalidação |
| P.01 | UC.08 | ChamadaController | ChamadaService | Chamada em lote durante a aula; finalização atômica e bloqueio posterior (regra revisada na v3.1) |
| P.02 | UC.09/UC.10 | GraduacaoController | GraduacaoService | Normal/excepcional, ciclo lógico |
| P.03 | — | AcompanhamentoController | AcompanhamentoService | Progresso de alunos das próprias turmas |
| P.04 | — | AcompanhamentoController | AcompanhamentoService | Observações restritas |
| P.05 | UC.07 | AlteracaoAulaController | AlteracaoAulaService | Cancelar com motivo/remarcar aulas futuras |
| P.06 | UC.07 | AgendamentoController | AgendamentoService | Aula extra |
| P.07 | UC.07 | AgendamentoController | AgendamentoService | Aula regular e grade |
| AL.01 | UC.11 | PortalAlunoController | PortalAlunoService | Progresso e elegibilidade |
| AL.02 | UC.12 | PagamentoController, PortalAlunoController | PagamentoService, PortalAlunoService | Pagamentos e confirmação simulados, manutenção periódica |
| AL.03 | UC.11 | PortalAlunoController | PortalAlunoService | Turmas e agenda |
| AL.04 | — | SolicitacaoController | SolicitacaoService | Solicitação de matrícula |
| AL.05 | UC.11 | PortalAlunoController | PortalAlunoService | Histórico |
| AL.06 | — | CancelamentoVinculoController | CancelamentoVinculoService | Inativação, fim de matrículas e novas faturas |

**32 US** contando G.11, **12 UC**. Todas têm rotas e telas de demonstração; algumas são simulações e outras possuem simplificações. Os casos UC.01 a UC.12 estão representados, mas não foram auditados linha a linha contra cada fluxo alternativo, nem todos foram testados em navegador. Diagramas editáveis em `DIAGRAMAS.md` são um ponto de partida para a revisão em equipe; não foram substituídos no GDocs original.
