#!/usr/bin/python3
# SPDX-License-Identifier: GPL-3.0-or-later
"""Compila idiomas/*.po para DESTINO/<idioma>/LC_MESSAGES/miragem.mo, sem precisar do gettext.

Uso: compilar.py DESTINO. Não aceita plurais nem contextos, que o Miragem não usa.
"""

import ast
import os
import struct
import sys


def ler(caminho):
    textos, chave, campo, incerto = {}, None, None, False
    partes = {"msgid": "", "msgstr": ""}

    def guardar():
        if chave and partes["msgstr"] and (not incerto or partes["msgid"] == ""):
            textos[partes["msgid"]] = partes["msgstr"]

    with open(caminho, encoding="utf-8") as f:
        for numero, linha in enumerate(f, 1):
            linha = linha.strip()
            if not linha or linha.startswith("#"):
                if campo == "msgstr":
                    guardar()
                    chave, campo, incerto = None, None, False
                    partes = {"msgid": "", "msgstr": ""}
                incerto = incerto or (linha.startswith("#,") and "fuzzy" in linha)
                continue
            palavra, _, resto = linha.partition(" ")
            if palavra in partes:
                if palavra == "msgid" and campo == "msgstr":
                    guardar()
                    incerto, partes = False, {"msgid": "", "msgstr": ""}
                chave, campo, linha = True, palavra, resto
            elif not linha.startswith('"') or campo is None:
                sys.exit(f"{caminho}:{numero}: não entendi: {linha}")
            partes[campo] += ast.literal_eval(linha)
    guardar()
    return textos


def gravar(textos, caminho):
    itens = sorted((k.encode(), v.encode()) for k, v in textos.items())
    inicio = 7 * 4 + 16 * len(itens)
    dados, originais, traducoes = b"", [], []
    for lista, indice in ((originais, 0), (traducoes, 1)):
        for item in itens:
            lista += [len(item[indice]), inicio + len(dados)]
            dados += item[indice] + b"\0"
    n = len(itens)
    os.makedirs(os.path.dirname(caminho), exist_ok=True)
    with open(caminho, "wb") as f:
        f.write(struct.pack("<7I", 0x950412DE, 0, n, 28, 28 + 8 * n, 0, 0))
        f.write(struct.pack(f"<{4 * n}I", *originais, *traducoes) + dados)


if __name__ == "__main__":
    aqui = os.path.dirname(os.path.abspath(__file__))
    for nome in sorted(os.listdir(aqui)):
        idioma, extensao = os.path.splitext(nome)
        if extensao == ".po":
            gravar(ler(os.path.join(aqui, nome)),
                   os.path.join(sys.argv[1], idioma, "LC_MESSAGES", "miragem.mo"))
