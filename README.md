# Banco de dados — laboratório de CRUD com SQLite

Projeto didático de persistência relacional em **Python 3.10+**, com operações de cadastro de pessoas e banco SQLite local. A implementação não requer serviços externos.

## Funcionalidades

- Criar tabela `pessoas` automaticamente.
- Cadastrar, consultar, listar, atualizar e excluir pessoas.
- Validar nome/e-mail; e-mail único; parâmetros SQL em todas as consultas.
- Banco em `dados/estudos.sqlite3` (não versionado).

## Executar

```powershell
python principal.py cadastrar --nome "Ana Silva" --email "ana@exemplo.com"
python principal.py listar
python principal.py consultar 1
python principal.py atualizar 1 --nome "Ana Souza" --email "ana@exemplo.com"
python principal.py excluir 1
```

Use `--banco caminho/arquivo.sqlite3` **antes** do subcomando para selecionar outro arquivo.

## Testar

```powershell
python -m unittest discover -s tests -v
```

## Estrutura

- `principal.py`: CLI.
- `aplicacao/servico.py`: validação e regras.
- `aplicacao/repositorio.py`: acesso SQLite com SQL parametrizado.
- `tests/test_pessoas.py`: testes funcionais.
- `docs/REQUISITOS.md`, `docs/ARQUITETURA.md`, `docs/UML.puml`, `docs/PLANO_TESTES.md`: especificações.
- `AGENTS.md`: regras para assistentes de código.

**Estado:** laboratório de uso local. Não oferece autenticação, criptografia do arquivo, API HTTP nem controle de acesso multiusuário.

## Especificações e documentação

- [Especificação de projeto](docs/projeto/ESPECIFICACAO.md)
- [Diagramas UML específicos](docs/uml/README.md)
- [Plano de testes](docs/testes/PLANO_DE_TESTES.md)
- [Controle de versões](docs/controle/VERSIONAMENTO.md)

## Validação de e-mails

O serviço rejeita formatos malformados como dois arrobas, espaços, domínio sem ponto, labels de domínio inválidos e sequência `..`. A normalização para minúsculas e a restrição de unicidade SQLite permanecem. O laboratório valida **formato básico**, não a existência de caixa postal nem entregabilidade. Rode `python -m unittest discover -s tests -v`; o workflow de PR executa a mesma suíte.

## Contratos de integridade de IDs e conexões

Os comandos `consultar`, `atualizar` e `excluir` aceitam IDs inteiros de 1 a 9223372036854775807, o limite positivo do SQLite. O serviço rejeita `bool` e valores fora da faixa com `ErroValidacao`. No CLI, um ID fora da faixa exibe uma mensagem de uso e retorna código 2.

Tipos não textuais de nome/e-mail geram `ErroValidacao`. Em SQLite de arquivo cada transação fecha a conexão mesmo sob exceção; no modo `:memory:` a mesma instância preserva a conexão, liberável por `fechar()`. Testes em `tests/test_db_safety.py`, sem banco externo.

Depois de `fechar()`, operações na instância em memória geram `sqlite3.ProgrammingError`. Para começar outro banco em memória, crie uma instância de `RepositorioPessoas`.

Ao terminar um comando, a CLI libera o repositório que abriu, inclusive quando recebe um erro de validação. Isso também encerra a conexão de `:memory:` quando `executar()` é chamado dentro de outro programa Python.
