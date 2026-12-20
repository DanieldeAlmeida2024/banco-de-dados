import sqlite3
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
from pathlib import Path
from unittest.mock import patch
from aplicacao.repositorio import RepositorioPessoas
from aplicacao.servico import ErroValidacao, ServicoPessoas
from principal import executar

class PersistenciaSegura(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.repo = RepositorioPessoas(str(Path(self.tmp.name) / 'teste.db'))
        self.servico = ServicoPessoas(self.repo)
    def tearDown(self):
        self.tmp.cleanup()

    def test_booleano_nao_e_identificador_um(self):
        pk = self.servico.cadastrar('Pessoa Teste', 'pessoa@example.com')
        self.assertEqual(1, pk)
        for value in (True, False, 0, -1, '1', 1.0, None):
            with self.subTest(value=value):
                for func in (lambda: self.servico.consultar(value),
                             lambda: self.servico.excluir(value),
                             lambda: self.servico.atualizar(value, 'Novo nome', 'novo@example.com')):
                    with self.assertRaises(ErroValidacao):
                        func()
        self.assertIsNotNone(self.servico.consultar(pk))

    def test_identificador_acima_do_limite_do_sqlite(self):
        identificador = 9223372036854775808
        operacoes = (
            (self.servico.consultar, (identificador,)),
            (self.servico.atualizar, (identificador, 'Novo nome', 'novo@example.com')),
            (self.servico.excluir, (identificador,)),
        )
        for operacao, argumentos in operacoes:
            with self.subTest(operacao=operacao.__name__):
                with self.assertRaises(ErroValidacao):
                    operacao(*argumentos)

    def test_maior_identificador_sqlite_pode_ser_consultado_atualizado_e_excluido(self):
        identificador = 9223372036854775807
        with self.repo._sessao() as conexao:
            conexao.execute(
                'INSERT INTO pessoas (id, nome, email) VALUES (?, ?, ?)',
                (identificador, 'Pessoa Limite', 'limite@example.com'),
            )

        self.assertEqual('Pessoa Limite', self.servico.consultar(identificador)['nome'])
        self.assertTrue(self.servico.atualizar(identificador, 'Nome Novo', 'novo@example.com'))
        self.assertEqual('Nome Novo', self.servico.consultar(identificador)['nome'])
        self.assertTrue(self.servico.excluir(identificador))
        self.assertIsNone(self.servico.consultar(identificador))

    def test_cli_retorna_erro_de_uso_para_identificador_acima_do_limite(self):
        cli = Path(__file__).resolve().parents[1] / 'principal.py'
        comandos = (
            ('consultar', ()),
            ('atualizar', ('--nome', 'Nome Novo', '--email', 'novo@example.com')),
            ('excluir', ()),
        )
        for comando, opcoes in comandos:
            with self.subTest(comando=comando):
                resultado = subprocess.run(
                    [sys.executable, '-X', 'utf8', str(cli), '--banco', ':memory:',
                     comando, '9223372036854775808', *opcoes],
                    capture_output=True, encoding='utf-8', timeout=10,
                )
                self.assertEqual(2, resultado.returncode, resultado.stderr)
                self.assertIn('9223372036854775807', resultado.stderr)
                self.assertNotIn('Traceback', resultado.stderr)

    def test_tipos_invalidos_produzem_erro_de_dominio(self):
        for nome, email in ((None, 'pessoa@example.com'),
                            ('Pessoa Teste', None),
                            (23, 'pessoa@example.com')):
            with self.assertRaises(ErroValidacao):
                self.servico.cadastrar(nome, email)

    def test_memoria_e_reutilizada_durante_vida_da_instancia(self):
        repo = RepositorioPessoas(':memory:')
        try:
            s = ServicoPessoas(repo)
            pk = s.cadastrar('Pessoa Memoria', 'memoria@example.com')
            self.assertEqual('Pessoa Memoria', s.consultar(pk)['nome'])
            self.assertEqual(1, len(s.listar()))
        finally:
            repo.fechar()

    def test_repositorio_em_memoria_fechado_nao_abre_banco_novo(self):
        repo = RepositorioPessoas(':memory:')
        self.addCleanup(repo.fechar)
        servico = ServicoPessoas(repo)
        servico.cadastrar('Pessoa Memoria', 'memoria@example.com')
        repo.fechar()
        repo.fechar()

        with patch.object(repo, '_conectar') as conectar:
            for operacao in (repo.preparar, servico.listar):
                with self.subTest(operacao=operacao.__name__):
                    with self.assertRaisesRegex(sqlite3.ProgrammingError, 'fechado'):
                        operacao()
            conectar.assert_not_called()

    def test_conexao_arquivo_fecha_apos_sucesso_e_erro(self):
        with self.repo._sessao() as conn:
            self.assertEqual(1, conn.execute('SELECT 1').fetchone()[0])
        with self.assertRaises(sqlite3.ProgrammingError):
            conn.execute('SELECT 1')
        with self.assertRaises(RuntimeError):
            with self.repo._sessao() as failed:
                failed.execute('INSERT INTO pessoas(nome,email) VALUES (?,?)',
                               ('Rollback', 'rollback@example.com'))
                raise RuntimeError('excecao sintética')
        with self.assertRaises(sqlite3.ProgrammingError):
            failed.execute('SELECT 1')
        self.assertEqual([], self.servico.listar())

    def test_cli_fecha_conexao_em_memoria_apos_sucesso_e_erro(self):
        for argumentos, codigo in ((['listar'], 0), (['consultar', '0'], 2)):
            with self.subTest(argumentos=argumentos):
                repo = RepositorioPessoas(':memory:')
                with repo._sessao() as conexao:
                    pass
                try:
                    with patch('principal.RepositorioPessoas', return_value=repo), \
                            redirect_stdout(StringIO()), redirect_stderr(StringIO()):
                        if codigo == 0:
                            self.assertEqual(0, executar(['--banco', ':memory:', *argumentos]))
                        else:
                            with self.assertRaises(SystemExit) as saida:
                                executar(['--banco', ':memory:', *argumentos])
                            self.assertEqual(codigo, saida.exception.code)
                    with self.assertRaises(sqlite3.ProgrammingError):
                        conexao.execute('SELECT 1')
                finally:
                    repo.fechar()
