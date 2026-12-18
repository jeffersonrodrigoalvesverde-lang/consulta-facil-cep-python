"""Testes sem internet: respostas e falhas controladas com unittest.mock."""

import io
import json
import unittest
from contextlib import redirect_stdout
from http.client import IncompleteRead
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from main import (
    CepNaoEncontrado,
    ErroConsulta,
    consultar_cep,
    exibir_endereco,
    formatar_campo,
    main,
    normalizar_cep,
    validar_cep,
)


# Dados fictícios, usados somente nos testes.
ENDERECO = {
    "cep": "01001-000",
    "logradouro": "Logradouro Exemplo",
    "bairro": "",
    "localidade": "Município Exemplo",
    "uf": "SP",
    "ibge": "3550308",
}


def resposta_json(dados):
    return io.BytesIO(json.dumps(dados, ensure_ascii=False).encode("utf-8"))


class TesteValidacao(unittest.TestCase):
    def test_formatos_validos(self):
        for cep in ("01001000", "01001-000", " 01001-000 "):
            with self.subTest(cep=cep):
                self.assertTrue(validar_cep(cep))
                self.assertEqual(normalizar_cep(cep), "01001000")

    def test_formatos_invalidos(self):
        for cep in ("", "123", "01001--000", "010010000", "01.001000",
                    "01001 000", "ABCDEFGH", "０１００１０００", None, 1001000):
            with self.subTest(cep=cep):
                self.assertFalse(validar_cep(cep))
                with self.assertRaises(ValueError):
                    normalizar_cep(cep)


class TesteConsulta(unittest.TestCase):
    @patch("main.urlopen")
    def test_sucesso_e_url(self, abrir):
        abrir.return_value = resposta_json(ENDERECO)
        self.assertEqual(consultar_cep("01001-000"), ENDERECO)
        requisicao = abrir.call_args.args[0]
        self.assertEqual(requisicao.full_url, "https://viacep.com.br/ws/01001000/json/")
        self.assertEqual(abrir.call_args.kwargs["timeout"], 10)

    @patch("main.urlopen")
    def test_entrada_invalida_nao_consulta(self, abrir):
        with self.assertRaises(ValueError):
            consultar_cep("123")
        abrir.assert_not_called()

    @patch("main.urlopen")
    def test_cep_inexistente_string_e_booleano(self, abrir):
        for erro in ("true", True):
            with self.subTest(erro=erro):
                abrir.return_value = resposta_json({"erro": erro})
                with self.assertRaises(CepNaoEncontrado):
                    consultar_cep("99999999")

    @patch("main.urlopen")
    def test_erro_http(self, abrir):
        for codigo in (400, 404, 429, 503):
            with self.subTest(codigo=codigo):
                abrir.side_effect = HTTPError("https://viacep.com.br", codigo, "teste", {}, None)
                with self.assertRaises(ErroConsulta):
                    consultar_cep("01001000")

    @patch("main.urlopen", side_effect=URLError("sem conexão"))
    def test_falha_de_conexao(self, abrir):
        with self.assertRaisesRegex(ErroConsulta, "conectar"):
            consultar_cep("01001000")

    @patch("main.urlopen")
    def test_timeout_direto_e_encapsulado(self, abrir):
        for erro in (TimeoutError(), URLError(TimeoutError())):
            with self.subTest(erro=erro):
                abrir.side_effect = erro
                with self.assertRaisesRegex(ErroConsulta, "Tempo de espera"):
                    consultar_cep("01001000")

    @patch("main.urlopen")
    def test_json_invalido(self, abrir):
        abrir.return_value = io.BytesIO(b"<html>Erro</html>")
        with self.assertRaisesRegex(ErroConsulta, "resposta inválida"):
            consultar_cep("01001000")

    @patch("main.urlopen")
    def test_resposta_incompleta_ou_divergente(self, abrir):
        for dados in ([], {}, {**ENDERECO, "cep": "99999-999"},
                      {**ENDERECO, "uf": None}, {**ENDERECO, "localidade": ""}):
            with self.subTest(dados=dados):
                abrir.return_value = resposta_json(dados)
                with self.assertRaises(ErroConsulta):
                    consultar_cep("01001000")

    @patch("main.urlopen", side_effect=IncompleteRead(b""))
    def test_leitura_interrompida(self, abrir):
        with self.assertRaisesRegex(ErroConsulta, "receber"):
            consultar_cep("01001000")


class TesteSaida(unittest.TestCase):
    def test_campos_ausentes_e_controle(self):
        for valor in ("", " ", None, []):
            self.assertEqual(formatar_campo(valor), "Não informado")
        self.assertEqual(formatar_campo("Rua\x1b Exemplo"), "Rua Exemplo")

    def test_exibicao_dos_dados(self):
        saida = io.StringIO()
        with redirect_stdout(saida):
            exibir_endereco(ENDERECO)
        self.assertIn("Município Exemplo", saida.getvalue())
        self.assertIn("Não informado", saida.getvalue())
        self.assertIn("Fonte: ViaCEP", saida.getvalue())


class TesteMenu(unittest.TestCase):
    @patch("main.consultar_cep", return_value=ENDERECO)
    @patch("builtins.input", side_effect=["9", "1", "123", "1", "01001000", "1", "01001-000", "0"])
    def test_validacao_consultas_repetidas_e_saida(self, entrada, consultar):
        saida = io.StringIO()
        with redirect_stdout(saida):
            main()
        self.assertEqual(consultar.call_count, 2)
        self.assertIn("Opção inválida", saida.getvalue())
        self.assertIn("CEP inválido", saida.getvalue())
        self.assertIn("Programa encerrado", saida.getvalue())
        self.assertEqual(saida.getvalue().count("ENDEREÇO ENCONTRADO"), 2)

    @patch("main.consultar_cep", side_effect=[CepNaoEncontrado("CEP não encontrado"), ENDERECO])
    @patch("builtins.input", side_effect=["1", "99999999", "1", "01001000", "0"])
    def test_continua_depois_de_falha(self, entrada, consultar):
        saida = io.StringIO()
        with redirect_stdout(saida):
            main()
        self.assertIn("CEP não encontrado", saida.getvalue())
        self.assertIn("ENDEREÇO ENCONTRADO", saida.getvalue())

    def test_encerramento_controlado(self):
        for erro in (KeyboardInterrupt(), EOFError()):
            with self.subTest(erro=erro), patch("builtins.input", side_effect=erro):
                saida = io.StringIO()
                with redirect_stdout(saida):
                    main()
                self.assertIn("Programa encerrado pelo usuário", saida.getvalue())


if __name__ == "__main__":
    unittest.main()
