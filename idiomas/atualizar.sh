#!/bin/sh
# SPDX-License-Identifier: GPL-3.0-or-later
# Refaz miragem.pot a partir do código e atualiza as traduções. Precisa do pacote gettext.
set -e
cd "$(dirname "$(readlink -f "$0")")/.."
xgettext --language=Python --from-code=UTF-8 --add-comments=Translators --no-wrap \
    --add-location=file --package-name=Miragem -o - miragem/*.py |
    sed -e 's/charset=CHARSET/charset=UTF-8/' -e '/^"PO.*-Date/d' -e '/^"Report-Msgid/d' \
        -e '/^# /d' -e '1i # Texts of Miragem. License: GPL-3.0-or-later.' > idiomas/miragem.pot
for po in idiomas/*.po; do
    msgmerge --quiet --update --backup=none --no-wrap --add-location=file "$po" idiomas/miragem.pot
    msgfmt --check-format --statistics -o /dev/null "$po"
done
