# Tatame — direção visual v3 (SKILL.md)

Modo **Extension / Preserve**: manter o código, rotas, cores e layout da POC existente. Público: alunos em celular, gestão/professores em notebook e projeção em aula. Visual-language: painel operacional sóbrio e esportivo, hierarquia clara e pouco ornamento. Cinco dials: variação 3/10 (padrões consistentes), movimento 1/10 (feedback curto), densidade 6/10 (tabelas para operações), dependência de assets 1/10 (não requer fotografia ou logo de terceiros), fidelidade à identidade existente 9/10. Não se trata de material oficial da UFSCar.

Narrativa: dados e tarefas primeiro, indicadores de situação e ações claras; distância de uso 10 cm–1 m, títulos legíveis em demonstração; temperatura calma e funcional; capacidade: grids adaptáveis, tabelas roláveis e formulários agrupados. Paleta preservada: verde floresta #162e25, fundo #f2f5f0, acento #d0e1a5, bordas #dce5dc. Tipografia do sistema preservada, corpo 16px; espaçamento de 8/16/24 px; cantos existentes, sombras discretas, transição 150ms, respeita reduced-motion. Alvos de toque 44px, foco visível, mensagens de estado textuais, rótulos, confirmação de ações sensíveis. Novos indicadores com números tabulares e layout responsivo. Dados são fictícios e explicitamente rotulados.

A extensão evita reformular o sistema no fim da entrega. Não houve checkpoint de aprovação de um redesign amplo, pois foi feita extensão conservadora, sem variantes visuais independentes. Arquivos de referência mencionados no SKILL.md não foram anexados, portanto não foram consultados. Inspeção de sintaxe JS, caminhos e estados, sem QA executável de navegador para a v3; auditoria WCAG completa permanece pendente. O skill é aplicado à interface, não substitui requisitos de backend/infraestrutura.


## v3.1 — Redesign Preserve

Mantidos os tokens de verde/floresta e fundo neutro. A navegação migra para sidebar agrupada, com ícones e texto, controle Menu com aria-expanded, foco visível, tecla Escape e gaveta mobile. A tela de aula privilegia o momento atual com três filtros de período e contagens, estados explícitos e ação de finalizar na própria chamada. Valores monetários usam tamanho responsivo ao card e quebra de texto de segurança. Referências US/UC removidas das telas, preservadas nesta documentação. Não foi feita auditoria WCAG completa.
