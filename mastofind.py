#!/usr/bin/env python3

import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime
from html.parser import HTMLParser

VERSION = "1.0.0"
DEFAULT_INSTANCE = "mastodon.social"
USER_AGENT = "MastoFind/{} (+https://github.com/DescobertasDigitais/MastoFind)".format(VERSION)
HOST_PATTERN = re.compile(r"^[a-z0-9]([a-z0-9-]*[a-z0-9])?(\.[a-z0-9]([a-z0-9-]*[a-z0-9])?)+$")
USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_][A-Za-z0-9_.-]*$")


class MastoFindError(Exception):
    pass


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []

    def handle_starttag(self, tag, attrs):
        if tag in ("br", "p"):
            self.parts.append("\n")

    def handle_endtag(self, tag):
        if tag == "p":
            self.parts.append("\n")

    def handle_data(self, data):
        self.parts.append(data)

    def text(self):
        lines = [line.strip() for line in "".join(self.parts).splitlines()]
        return "\n".join(line for line in lines if line)


def html_to_text(value):
    if not value:
        return ""
    parser = TextExtractor()
    parser.feed(str(value))
    parser.close()
    return parser.text()


def normalize_instance(value):
    instance = value.strip().lower()
    if "://" in instance:
        instance = urllib.parse.urlparse(instance).netloc
    instance = instance.strip("/").split("/")[0]
    if not HOST_PATTERN.match(instance):
        raise MastoFindError("Instância inválida: {}".format(value))
    return instance


def parse_account(value, default_instance):
    account = value.strip()
    if not account:
        raise MastoFindError("Informe um nome de usuário.")
    if "://" in account:
        parsed = urllib.parse.urlparse(account)
        path_parts = [part for part in parsed.path.split("/") if part]
        if not path_parts or not path_parts[0].startswith("@"):
            raise MastoFindError("URL de perfil inválida: {}".format(value))
        username = path_parts[0][1:]
        instance = normalize_instance(parsed.netloc)
    else:
        account = account.lstrip("@")
        if "@" in account:
            username, instance = account.rsplit("@", 1)
            instance = normalize_instance(instance)
        else:
            username = account
            instance = normalize_instance(default_instance)
    if not USERNAME_PATTERN.match(username):
        raise MastoFindError("Nome de usuário inválido: {}".format(username))
    return username, instance


def lookup_account(username, instance, timeout):
    acct = "{}@{}".format(username, instance)
    query = urllib.parse.urlencode({"acct": acct})
    url = "https://{}/api/v1/accounts/lookup?{}".format(instance, query)
    request = urllib.request.Request(
        url,
        headers={"Accept": "application/json", "User-Agent": USER_AGENT},
    )
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8")
    except urllib.error.HTTPError as error:
        if error.code == 404:
            raise MastoFindError(
                "Perfil não encontrado: @{}@{}".format(username, instance)
            )
        if error.code == 429:
            raise MastoFindError(
                "A instância limitou as consultas. Tente de novo em alguns minutos."
            )
        raise MastoFindError(
            "A instância respondeu com erro {} ao buscar o perfil.".format(error.code)
        )
    except urllib.error.URLError as error:
        raise MastoFindError(
            "Não foi possível conectar em {}: {}".format(instance, error.reason)
        )
    except TimeoutError:
        raise MastoFindError(
            "A consulta a {} demorou demais e foi cancelada.".format(instance)
        )
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        raise MastoFindError("A instância devolveu uma resposta que não é JSON válido.")
    if not isinstance(data, dict) or "id" not in data:
        raise MastoFindError("A instância devolveu um perfil incompleto.")
    return data


def format_date(value):
    if not value:
        return ""
    try:
        moment = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except ValueError:
        return str(value)
    return moment.strftime("%d/%m/%Y")


def format_number(value):
    try:
        return "{:,}".format(int(value)).replace(",", ".")
    except (TypeError, ValueError):
        return str(value)


class Palette:
    def __init__(self, enabled):
        self.enabled = enabled

    def paint(self, text, code):
        if not self.enabled:
            return text
        return "\033[{}m{}\033[0m".format(code, text)

    def title(self, text):
        return self.paint(text, "1;36")

    def label(self, text):
        return self.paint(text, "1;33")

    def value(self, text):
        return self.paint(text, "32")


def print_profile(profile, palette):
    display_name = profile.get("display_name") or profile.get("username") or ""
    acct = profile.get("acct") or profile.get("username") or ""
    rows = [
        ("Nome", display_name),
        ("Usuário", "@{}".format(acct)),
        ("ID", profile.get("id", "")),
        ("Perfil", profile.get("url", "")),
        ("Conta criada em", format_date(profile.get("created_at"))),
        ("Última publicação", format_date(profile.get("last_status_at"))),
        ("Seguidores", format_number(profile.get("followers_count", 0))),
        ("Seguindo", format_number(profile.get("following_count", 0))),
        ("Publicações", format_number(profile.get("statuses_count", 0))),
        ("Conta de robô", "sim" if profile.get("bot") else "não"),
        ("Conta privada", "sim" if profile.get("locked") else "não"),
    ]
    print(palette.title("MastoFind"))
    print()
    for label, value in rows:
        if value == "":
            continue
        print("{} {}".format(palette.label(label + ":"), palette.value(str(value))))
    bio = html_to_text(profile.get("note"))
    if bio:
        print()
        print(palette.label("Bio:"))
        print(bio)
    fields = profile.get("fields") or []
    clean_fields = []
    for field in fields:
        if not isinstance(field, dict):
            continue
        name = html_to_text(field.get("name"))
        value = html_to_text(field.get("value"))
        if name and value:
            clean_fields.append((name, value))
    if clean_fields:
        print()
        print(palette.label("Campos do perfil:"))
        for name, value in clean_fields:
            print("- {}: {}".format(name, value))


def save_json(profile, path):
    try:
        with open(path, "w", encoding="utf-8") as file:
            json.dump(profile, file, ensure_ascii=False, indent=2)
            file.write("\n")
    except OSError as error:
        raise MastoFindError("Não foi possível salvar em {}: {}".format(path, error))


def build_parser():
    parser = argparse.ArgumentParser(
        prog="mastofind.py",
        description="Busca informações públicas de um perfil do Mastodon.",
    )
    parser.add_argument(
        "usuario",
        help="nome de usuário, @usuario@instancia ou URL do perfil",
    )
    parser.add_argument(
        "-i",
        "--instance",
        default=DEFAULT_INSTANCE,
        help="instância usada na busca (padrão: {})".format(DEFAULT_INSTANCE),
    )
    parser.add_argument(
        "-o",
        "--output",
        metavar="ARQUIVO",
        help="salva o perfil completo em um arquivo JSON",
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="mostra o JSON completo em vez do resumo",
    )
    parser.add_argument(
        "--timeout",
        type=float,
        default=10.0,
        help="tempo máximo de espera pela instância, em segundos (padrão: 10)",
    )
    parser.add_argument(
        "--no-color",
        action="store_true",
        help="desliga as cores da saída",
    )
    parser.add_argument(
        "--version",
        action="version",
        version="MastoFind {}".format(VERSION),
    )
    return parser


def main(argv=None):
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.timeout <= 0:
        parser.error("o timeout precisa ser maior que zero")
    try:
        username, instance = parse_account(args.usuario, args.instance)
        profile = lookup_account(username, instance, args.timeout)
        if args.output:
            save_json(profile, args.output)
    except MastoFindError as error:
        print("Erro: {}".format(error), file=sys.stderr)
        return 1
    if args.json:
        print(json.dumps(profile, ensure_ascii=False, indent=2))
    else:
        use_color = (
            not args.no_color
            and sys.stdout.isatty()
            and "NO_COLOR" not in os.environ
        )
        print_profile(profile, Palette(use_color))
        if args.output:
            print()
            print("Perfil salvo em {}".format(args.output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
