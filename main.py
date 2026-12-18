"""Consulta Fácil CEP — versão 1.0. Apenas bibliotecas padrão do Python."""

import json
import re
from http.client import HTTPException
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


# 1. Configurações
API = "https://viacep.com.br/ws/"
TIMEOUT = 10  # segundos de espera de uma operação de rede


# 2. Exceções próprias: permitem tratar cada falha separadamente.
class ErroConsulta(Exception):
    """A consulta não pôde ser concluída."""


class CepNaoEncontrado(ErroConsulta):
    """O serviço não encontrou o CEP informado."""


# 3. Validação e normalização
def validar_cep(cep):
    """Aceita exatamente oito algarismos ASCII, com ou sem um hífen."""
    return isinstance(cep, str) and bool(
        re.fullmatch(r"[0-9]{5}-?[0-9]{3}", cep.strip())
    )


def normalizar_cep(cep):
    """Retorna o CEP sem hífen, preservando zeros à esquerda."""
    if not validar_cep(cep):
        raise ValueError("Informe um CEP com 8 dígitos (ex.: 01001-000).")
    return cep.strip().replace("-", "")


# 4. Integração com a API; não depende do menu nem do terminal.
def consultar_cep(cep):
    """Consulta a ViaCEP e devolve um dicionário com os dados do endereço."""
    cep = normalizar_cep(cep)
    url = f"{API}{cep}/json/"
    requisicao = Request(url, headers={"Accept": "application/json"})

    try:
        with urlopen(requisicao, timeout=TIMEOUT) as resposta:
            dados = json.load(resposta)

    except HTTPError as erro:
        if erro.code == 400:
            mensagem = "A API rejeitou o formato do CEP."
        elif erro.code == 429:
            mensagem = "Limite de consultas atingido. Aguarde e tente novamente."
        else:
            mensagem = f"ViaCEP indisponível ou com erro (HTTP {erro.code})."
        raise ErroConsulta(mensagem) from erro

    except TimeoutError as erro:
        raise ErroConsulta("Tempo de espera excedido. Tente novamente.") from erro

    except URLError as erro:
        # Alguns timeouts chegam dentro de URLError.
        if isinstance(erro.reason, TimeoutError):
            raise ErroConsulta("Tempo de espera excedido. Tente novamente.") from erro
        raise ErroConsulta("Não foi possível conectar à ViaCEP. Verifique a internet.") from erro

    except (json.JSONDecodeError, UnicodeDecodeError) as erro:
        raise ErroConsulta("A API retornou uma resposta inválida.") from erro

    except (OSError, HTTPException) as erro:
        raise ErroConsulta("Falha ao receber os dados da API.") from erro

    # HTTP 200 não significa que o CEP exista.
    if not isinstance(dados, dict):
        raise ErroConsulta("A API retornou um formato de dados inesperado.")

    if dados.get("erro") is True or dados.get("erro") == "true":
        raise CepNaoEncontrado("CEP não encontrado na base ViaCEP.")

    # Conferir o CEP recebido para não mostrar dados de outra consulta.
    cep_resposta = dados.get("cep")
    if not validar_cep(cep_resposta) or normalizar_cep(cep_resposta) != cep:
        raise ErroConsulta("A API retornou um CEP ausente ou diferente do solicitado.")

    for campo in ("localidade", "uf"):
        if not isinstance(dados.get(campo), str) or not dados[campo].strip():
            raise ErroConsulta("A API retornou dados essenciais incompletos.")

    return dados


# 5. Formatação de saída. Campos vazios não são tratados como informação real.
def formatar_campo(valor):
    if not isinstance(valor, str):
        return "Não informado"
    # Impede que caracteres de controle vindos de fora alterem o terminal.
    valor = "".join(c for c in valor if c.isprintable()).strip()
    return valor or "Não informado"


def exibir_endereco(dados):
    """Exibe os campos disponíveis sem alterar o dicionário recebido."""
    campos = [
        ("CEP", "cep"),
        ("Logradouro", "logradouro"),
        ("Complemento postal", "complemento"),
        ("Unidade", "unidade"),
        ("Bairro", "bairro"),
        ("Município", "localidade"),
        ("UF", "uf"),
        ("Estado", "estado"),
        ("Região", "regiao"),
        ("Código IBGE", "ibge"),
        ("GIA", "gia"),
        ("DDD", "ddd"),
        ("Código SIAFI", "siafi"),
    ]

    print("\n" + "=" * 48)
    print("ENDEREÇO ENCONTRADO")
    print("=" * 48)
    for rotulo, chave in campos:
        print(f"{rotulo:<20}: {formatar_campo(dados.get(chave))}")
    print("-" * 48)
    print("Fonte: ViaCEP | Dados informativos e sujeitos a atualização.")


# 6. Interface do terminal
def exibir_menu():
    print("\n" + "=" * 48)
    print("CONSULTA FÁCIL CEP — v1.0")
    print("=" * 48)
    print("1 - Consultar CEP")
    print("0 - Sair")


def main():
    """Mantém o menu disponível até o usuário escolher sair."""
    try:
        while True:
            exibir_menu()
            opcao = input("Escolha uma opção: ").strip()

            if opcao == "0":
                print("Programa encerrado. Até logo!")
                break

            if opcao != "1":
                print("Opção inválida. Escolha 1 ou 0.")
                continue

            cep = input("Digite o CEP (com ou sem hífen): ")

            if not validar_cep(cep):
                print("CEP inválido. Informe 8 dígitos (ex.: 01001-000).")
                continue

            print("Consultando ViaCEP...")

            try:
                dados = consultar_cep(cep)
                exibir_endereco(dados)
            except ErroConsulta as erro:
                print(f"Não foi possível concluir a consulta: {erro}")

    except (KeyboardInterrupt, EOFError):
        print("\nPrograma encerrado pelo usuário.")


# Executa o menu somente quando este arquivo é executado diretamente.
# Assim, outros programas podem importar consultar_cep sem abrir o menu.
if __name__ == "__main__":
    main()
