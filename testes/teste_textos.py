# SPDX-License-Identifier: GPL-3.0-or-later
"""Confere os textos sem abrir janela: python3 testes/teste_textos.py

Uma função que recebe ou cria "_" cobre a função de tradução, e o texto falha só ao ser usado.
"""

import ast
import glob
import os
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ESCOPOS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)


def nomes(funcao):
    a = funcao.args
    for arg in (*a.posonlyargs, *a.args, *a.kwonlyargs, a.vararg, a.kwarg):
        if arg:
            yield arg.arg
    for no in ast.walk(funcao):
        if isinstance(no, ast.Name) and isinstance(no.ctx, ast.Store):
            yield no.id


erros = []
for caminho in sorted(glob.glob(os.path.join(RAIZ, "miragem", "*.py"))):
    with open(caminho, encoding="utf-8") as f:
        arvore = ast.parse(f.read())
    for funcao in (n for n in ast.walk(arvore) if isinstance(n, ESCOPOS) and "_" in nomes(n)):
        for no in ast.walk(funcao):
            if isinstance(no, ast.Call) and isinstance(no.func, ast.Name) and no.func.id == "_":
                erros.append(f"{os.path.relpath(caminho, RAIZ)}:{no.lineno}: _ coberto na linha {funcao.lineno}")
print("\n".join(erros) or "textos certos")
sys.exit(bool(erros))
