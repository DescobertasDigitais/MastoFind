# MastoFind

![banner](https://files.catbox.moe/xnrf73.png)

Ferramenta de linha de comando, em Python, para buscar informações públicas de perfis do Mastodon. Ela usa o endpoint público de consulta de contas da instância e mostra um resumo legível no terminal, com opção de exportar o perfil completo em JSON.

Não precisa instalar nenhuma biblioteca: o MastoFind usa só a biblioteca padrão do Python 3.8 ou mais novo.

## O que ele mostra

- Nome, usuário, ID e link do perfil
- Data de criação da conta e da última publicação
- Seguidores, contas seguidas e total de publicações
- Se a conta é de robô ou privada
- Bio e campos do perfil, sem o HTML
- Exportação do perfil completo em JSON

## Instalação

```bash
git clone https://github.com/DescobertasDigitais/MastoFind.git
cd MastoFind
```

Pronto. Não há dependências para instalar.

## Como usar

Busca básica, usando a instância padrão `mastodon.social`:

```bash
python3 mastofind.py nome_de_usuario
```

Busca em outra instância, informando a conta completa:

```bash
python3 mastofind.py @nome_de_usuario@bolha.one
```

Também aceita a URL do perfil:

```bash
python3 mastofind.py https://bolha.one/@nome_de_usuario
```

Exportar o perfil completo para JSON:

```bash
python3 mastofind.py nome_de_usuario -o perfil.json
```

Mostrar o JSON completo direto no terminal:

```bash
python3 mastofind.py nome_de_usuario --json
```

## Opções

| Opção | Descrição | Padrão |
| --- | --- | --- |
| `-i, --instance` | Instância usada na busca | `mastodon.social` |
| `-o, --output ARQUIVO` | Salva o perfil completo em JSON | nenhum |
| `--json` | Mostra o JSON completo em vez do resumo | desligado |
| `--timeout SEGUNDOS` | Tempo máximo de espera pela instância | `10` |
| `--no-color` | Desliga as cores da saída | desligado |
| `--version` | Mostra a versão | |

## Exemplo de saída

```text
MastoFind

Nome: Perfil de Exemplo
Usuário: @exemplo@mastodon.social
ID: 123
Perfil: https://mastodon.social/@exemplo
Conta criada em: 11/05/2023
Última publicação: 01/12/2026
Seguidores: 1.234
Seguindo: 56
Publicações: 789
Conta de robô: não
Conta privada: não

Bio:
Olá, mundo.
```

## API utilizada

```text
GET https://mastodon.social/api/v1/accounts/lookup?acct=usuario@instancia
```

A consulta é pública e não precisa de conta nem de token. Só informações que o próprio perfil deixa públicas são mostradas. Use a ferramenta com respeito à privacidade das pessoas e às regras de cada instância.

## Testes

```bash
python3 -m unittest discover -s tests
```

## Contribuição

Contribuições são bem-vindas. Abra uma issue ou envie um pull request.

## Licença

Distribuído sob a licença MIT. Veja o arquivo [LICENSE](LICENSE).
