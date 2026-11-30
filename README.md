# Banco Fabrício

Sistema bancário de autoatendimento feito em Python com interface gráfica em Tkinter.
Permite abrir conta, entrar com CPF e senha, consultar saldo, depositar, sacar,
transferir entre contas, ver o extrato e alterar a senha.

Projeto acadêmico desenvolvido na **UESC (Universidade Estadual de Santa Cruz)**.

## Integrantes

- José Vinícius Jesus do Rosário
- Matheus Santiago Dutra
- Davi Araujo Faria Alves
- Paulo Vitor Sa de Pinho Figueiredo
- Kaio Vitor de Oliveira Fidelis

## Requisitos

- **Python 3.8 ou mais novo**, com o **Tkinter**, que já vem junto no Windows e no macOS
- Nenhuma biblioteca externa: não precisa de `pip install`

Para conferir se o Python e o Tkinter estão instalados:

```bash
python --version
python -m tkinter
```

O segundo comando abre uma janelinha de teste. Se der erro no Linux, instale o Tkinter:

```bash
sudo apt install python3-tk      # Ubuntu / Debian
sudo dnf install python3-tkinter # Fedora
```

> No macOS e no Linux, talvez o comando seja `python3` em vez de `python`.

## Como rodar

1. Clone o repositório e entre na pasta:

   ```bash
   git clone https://github.com/ViniRosario/sistema-banco-24hrs.git
   cd sistema-banco-24hrs
   ```

2. Rode o arquivo principal **a partir da raiz do projeto**:

   ```bash
   python main.py
   ```

A janela do Banco Fabrício vai abrir na tela de login.

> **Importante:** rode sempre o `main.py`. Se você executar direto um arquivo de dentro
> da pasta `banco/` (por exemplo o `app.py`), aparece o erro
> `ModuleNotFoundError: No module named 'banco'`.

No VS Code, também dá para abrir o `main.py` e clicar no botão ▶ (Run Python File),
desde que a pasta aberta no VS Code seja a raiz do projeto.

## Primeiro uso

1. Na tela de login, clique em **Abrir uma conta**.
2. Preencha CPF, nome e senha (mínimo de 4 caracteres). O celular é opcional.
   O CPF precisa ser válido, porque o sistema confere os dígitos verificadores.
   Para testar, você pode usar:
   - `529.982.247-25`
   - `111.444.777-35`
3. Anote o número da conta gerado (as contas começam em **1001**).
4. Volte ao login e entre com o CPF e a senha.

Para testar transferências, crie duas contas e transfira de uma para a outra usando o
número da conta de destino.

## Onde ficam os dados

Os clientes e as contas são salvos automaticamente em `dados/clientes.pkl` e
`dados/contas.pkl`. Esses arquivos não vão para o Git (estão no `.gitignore`), então
cada computador tem os próprios dados.

Para **começar do zero**, feche o programa e apague esses dois arquivos.

## Testes automatizados

Os testes ficam na pasta `tests/` e usam o `unittest`, que já vem com o Python.
Para rodar todos, a partir da raiz do projeto:

```bash
python -m unittest -v
```

Para rodar só um arquivo:

```bash
python -m unittest tests.test_banco24h -v
```

| Arquivo | O que testa |
|---|---|
| `test_cliente.py` | validação e formatação de CPF e telefone, senha com hash |
| `test_conta.py` | depósito, saque, transferência, extrato e arredondamento |
| `test_repositorio.py` | gravação e leitura dos arquivos `.pkl` |
| `test_banco24h.py` | casos de uso: cadastro, login, operações, alteração de senha e dados salvos após reiniciar |
| `test_interface.py` | formatação de valores na tela e um teste que abre a janela e percorre todas as telas |

Os testes usam pastas temporárias, então **não mexem nos seus dados** em `dados/`.
O teste que abre a janela é pulado automaticamente em computadores sem tela.

## Identidade visual

- **Logo:** o cachorro Fabrício, que dá nome ao banco. O desenho é vetorial e fica em
  `banco/interface/logo.py`. Versões prontas para usar fora do programa (slides,
  relatório) estão em `docs/logo.svg`, `docs/logo.png` e nas variações `logo-branco`.
- **Brasão da UESC:** aparece no rodapé das telas de login e cadastro, junto com o nome
  da universidade, indicando que este é um projeto acadêmico da UESC. A imagem fica em
  `banco/interface/assets/brasao_uesc.png` e é reduzida com suavização quando o
  programa abre. Se a janela ficar baixa demais, o rodapé se esconde para não cobrir
  o formulário.

## Estrutura do projeto

```
sistema-banco-24h/
├── main.py                     # ponto de entrada: python main.py
├── banco/
│   ├── banco24h.py             # regras do banco (casos de uso)
│   ├── modelos/
│   │   ├── cliente.py          # Cliente: CPF, nome, telefone, senha com hash
│   │   ├── conta.py            # Conta: saldo, depósito, saque, transferência
│   │   └── movimentacao.py     # Transacao: cada linha do extrato
│   ├── persistencia/
│   │   └── repositorio.py      # salva e carrega os dados em arquivos .pkl
│   └── interface/
│       ├── app.py              # telas (login, cadastro, início, operações...)
│       ├── componentes.py      # botões, campos, cartões, animações
│       ├── logo.py             # desenho vetorial do logo (o cachorro Fabrício)
│       ├── tema.py             # cores, fontes e ícones
│       └── assets/
│           └── brasao_uesc.png # brasão da UESC
├── dados/                      # arquivos de dados (criados ao usar o sistema)
├── docs/                       # logo em PNG e SVG
└── tests/
```

## Problemas comuns

| Problema | Solução |
|---|---|
| `No module named 'banco'` | Rode `python main.py` a partir da raiz do projeto. |
| `No module named 'tkinter'` | Instale o Tkinter (veja [Requisitos](#requisitos)). |
| Erro ao abrir depois de atualizar o projeto (`pickle`, `AttributeError`, `ModuleNotFoundError: No module named 'conta'`) | Os dados antigos são de uma versão anterior. Apague `dados/clientes.pkl` e `dados/contas.pkl`. |
| Ícones aparecem como símbolos simples | Normal no macOS e no Linux: os ícones usam uma fonte que só existe no Windows. |
