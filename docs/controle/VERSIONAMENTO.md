# Controle documental — banco-de-dados

Versão inicial: **1.0.0**, em 11/11/2026. Código auditado: `388ff5f952d55b4511a186667b9f4f745076e013`.

| ID | Arquivo | Versão | Motivo |
|---|---|---|---|
| DB-ESTUDO-PROJ | [Projeto](../projeto/ESPECIFICACAO.md) | 2.0.2 | Reuso de uma instância em memória fechada |
| DB-ESTUDO-UML | [Arquitetura/UML](../uml/README.md) | 1.0.0 | Componentes, dados, fluxos |
| DB-ESTUDO-TST | [Plano de testes](../testes/PLANO_DE_TESTES.md) | 1.3.0 | Caso DB-T20 para operações após fechamento |

### Revisão de 20/12/2026

Uma instância em memória fechada recusa novas operações com `sqlite3.ProgrammingError`. DB-T20 confirma que repetir `fechar()` é seguro e que a instância não abre um banco vazio ao ser reutilizada.

Na revisão do [commit integrado](https://github.com/DanieldeAlmeida2024/banco-de-dados/commit/22094a42b7f918a5ad08a26e3b5b175425403535), os 15 testes passaram localmente e no [CI da main](https://github.com/DanieldeAlmeida2024/banco-de-dados/actions/runs/50685438906). A verificação local também executou cadastro, consulta, exclusão e listagem em processos separados com SQLite temporário.

A revisão identificou o aviso de Node.js 20 no workflow. Checkout 7.0.1 e setup-python 6.3.0 usam Node.js 24, com a suíte em Python 3.12.

### Revisão de 11/12/2026

A CLI fecha seu repositório em `finally`. O caso DB-T19 verifica a conexão real em memória após um comando concluído e após um erro do `argparse`.

### Revisão de 24/11/2026

O contrato de IDs passou a explicitar a faixa suportada pelo SQLite e a rejeição de valores fora dela, com código 2 no CLI. O plano recebeu três casos de regressão. Na revisão de código `b78ac934bdeda24e07106fabaf4a08608e85c6cb`, Python 3.11.9 executou `python -m unittest discover -s tests -v` com 13 testes aprovados e `python -m compileall -q principal.py aplicacao tests` sem erros.

### Regras
Versão **MAJOR** quando o contrato mudar; **MINOR** para casos/fluxos novos; **PATCH** para correções editoriais. Cada PR que alterar comportamento deve atualizar os documentos afetados e registrar o SHA testado e evidências, nunca substituir execução por proposta.
