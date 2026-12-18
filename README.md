# Consulta Fácil CEP em Python — v1.0

Projeto educacional para consultar endereços pela ViaCEP no terminal. Utiliza somente a biblioteca padrão do Python (testado com Python 3.12; recomendado Python 3.14 nesta trilha). Não exige pip install, Live Server ou banco de dados.

## Executar no Windows

1. Extraia o ZIP e abra a pasta interna consulta-facil-cep-python no VS Code.
2. Se já criou a pasta na Etapa 2, preserve uma cópia de backup antes de substituí-la.
3. Pressione Ctrl+Shift+P e escolha Python: Select Interpreter para selecionar uma versão instalada.
4. Abra Terminal > Novo Terminal. Confirme que o terminal está na pasta do projeto.
5. Execute:

   ```powershell
   py main.py
   ```

   Se usar o comando python em vez do py:

   ```powershell
   python main.py
   ```

   Alternativamente, abra main.py e clique em Run Python File.
6. Escolha 1 e informe o CEP; escolha 0 para sair. Ctrl+C também encerra o programa.

## Exemplo de consulta

CEP público: 01001-000. Espera-se encontrar Praça da Sé, São Paulo/SP, conforme os dados da ViaCEP no momento da consulta.

## API

GET https://viacep.com.br/ws/{cep}/json/

Documentação: https://viacep.com.br/

A entrada deve ter exatamente oito algarismos, com ou sem um hífen no formato 00000-000. O CEP é mantido como texto, preservando o zero inicial. A resposta pode informar erro mesmo com HTTP 200; o programa reconhece tanto true quanto "true". Falhas HTTP, conexão, tempo de espera, formato JSON e respostas inesperadas são tratadas.

O limite configurado em urlopen é de 10 segundos para operações de espera de rede (não é uma garantia de duração total da requisição). Não há novas tentativas automáticas.

## Organização

- main.py: configurações, validação, consulta, formatação, menu.
- testes/test_main.py: testes automatizados com dados fictícios e falhas simuladas.
- .gitignore: exclusão de caches e arquivos locais.
- README.md: documentação.

A função consultar_cep devolve um dicionário independente da interface e pode ser reutilizada por outros programas. O menu é iniciado somente na execução direta de main.py, não na importação.

## Testes

Execute a partir da pasta do projeto:

```powershell
py -m unittest discover -s testes -v
```

Ou:

```powershell
python -m unittest discover -s testes -v
```

Esperado: 16 testes e OK. Não dependem da rede nem de pacotes adicionais. Testes manuais:

- 01001-000 e 01001000 (válidos)
- 99999999 (formato válido, inexistente no teste de integração)
- 123, ABCDEFGH, vazio, 01001--000 (inválidos)
- Opção de menu inválida, nova consulta, saída 0 e Ctrl+C.
- Sem internet, realizar uma consulta e verificar recuperação. Restabelecer a conexão e consultar novamente.

## Privacidade e limites

A aplicação não armazena histórico, dados de clientes ou credenciais. O CEP digitado é enviado à ViaCEP e o resultado é informativo; não comprova a existência física de um imóvel, titularidade ou atualidade. Campos ausentes são exibidos como "Não informado". A consulta requer internet. Respeite os limites do provedor e não utilize consultas em massa.

O programa executa localmente; o GitHub será usado para publicar o código, não para executar Python no GitHub Pages.

Próxima etapa: testes e validação no Windows.
