# SPDX-License-Identifier: GPL-3.0-or-later
"""Textos no idioma do sistema. Sem tradução para ele, ficam em inglês."""

import gettext
import os

PASTA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "dados", "idiomas")

_ = gettext.translation("miragem", PASTA, fallback=True).gettext

# Translators: the decimal separator of your language, "." or ","
SEPARADOR = _(".")


def numero(valor, casas=0):
    return f"{valor:.{casas}f}".replace(".", SEPARADOR)
