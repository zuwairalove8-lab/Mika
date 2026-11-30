#!/usr/bin/env python3
"""Add the composer model-switch strings to every locale, and drop the
throwaway probe files used while writing the sandbox scripts.

StringResourcesTest requires every entry in values/strings.xml to exist in each
localised file, so the two new labels cannot be English-only. Idempotent.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]
ANCHOR = '    <string name="model_reasoning_title">'

TEXTS = {
    "values-zh": ("选择模型", "网络安全模型"),
    "values-b+zh+Hant": ("選擇模型", "網路安全模型"),
    "values-ja": ("モデルを選択", "セキュリティモデル"),
    "values-ko": ("모델 선택", "보안 모델"),
    "values-es": ("Elegir modelo", "Modelo de ciberseguridad"),
    "values-pt": ("Escolher modelo", "Modelo de segurança"),
    "values-ru": ("Выбрать модель", "Модель для кибербезопасности"),
    "values-ar": ("اختيار النموذج", "نموذج الأمن السيبراني"),
    "values-fa": ("انتخاب مدل", "مدل امنیت سایبری"),
    "values-in": ("Pilih model", "Model keamanan siber"),
}


def main() -> None:
    for folder, (pick, cyber) in TEXTS.items():
        path = ROOT / "app/src/main/res" / folder / "strings.xml"
        text = path.read_text(encoding="utf-8")
        if 'name="model_switch_pick"' in text:
            print(f"skip {folder}")
            continue
        if ANCHOR not in text:
            sys.exit(f"anchor missing in {folder}")
        block = (
            f'    <string name="model_switch_pick">{pick}</string>\n'
            f'    <string name="model_switch_cyber">{cyber}</string>\n'
        )
        path.write_text(text.replace(ANCHOR, block + ANCHOR, 1), encoding="utf-8")
        print(f"patched {folder}")

    for probe in sorted((ROOT / "tools/jobby-sandbox").glob("probe-*")):
        probe.unlink()
        print(f"removed {probe.name}")


if __name__ == "__main__":
    main()
