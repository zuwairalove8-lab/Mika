#!/usr/bin/env python3
"""Apply the composer model-switch edits to files that are too large to send
through the contents API by hand. Idempotent: running it twice changes nothing.
"""
from __future__ import annotations

import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parents[2]


def patch(relative: str, pairs: list[tuple[str, str]]) -> None:
    path = ROOT / relative
    text = path.read_text(encoding="utf-8")
    for old, new in pairs:
        if new in text:
            continue
        if old not in text:
            print(f"anchor missing in {relative}: {old.splitlines()[0][:80]!r}")
            sys.exit(1)
        text = text.replace(old, new, 1)
    path.write_text(text, encoding="utf-8")
    print(f"patched {relative}")


patch(
    "app/src/main/java/com/wangzan101/mika/ui/ChatScreen.kt",
    [
        (
            "import com.wangzan101.mika.settings.Prerequisites\n",
            "import com.wangzan101.mika.settings.Prerequisites\nimport com.wangzan101.mika.settings.ProviderStore\n",
        ),
        (
            "    /** 沙箱就绪、没有任务在跑时才有「＋」;点开是这块面板。 */\n    attachPanel: (@Composable () -> Unit)? = null,",
            "    /** 输入栏上方的模型开关(见 [ModelSwitch]);没有可换的模型时为 null。 */\n"
            "    modelBar: (@Composable () -> Unit)? = null,\n"
            "    /** 沙箱就绪、没有任务在跑时才有「＋」;点开是这块面板。 */\n"
            "    attachPanel: (@Composable () -> Unit)? = null,",
        ),
        (
            "        Column(Modifier.fillMaxWidth()) {\n"
            "            if (busy || (mode == ComposerMode.Answer && attachments.isNotEmpty())) {",
            "        Column(Modifier.fillMaxWidth()) {\n"
            "            modelBar?.let { bar -> Box(Modifier.fillMaxWidth().padding(start = 4.dp, bottom = 4.dp)) { bar() } }\n"
            "            if (busy || (mode == ComposerMode.Answer && attachments.isNotEmpty())) {",
        ),
        (
            "            onTeach = if (ui.composer == ComposerMode.Idle) ({ onOpenTeach(input.trim()) }) else null,\n"
            "            onStop = vm::cancel,",
            "            onTeach = if (ui.composer == ComposerMode.Idle) ({ onOpenTeach(input.trim()) }) else null,\n"
            "            modelBar = { ModelSwitch(ProviderStore.get(context)) },\n"
            "            onStop = vm::cancel,",
        ),
    ],
)

patch(
    "app/src/main/java/com/wangzan101/mika/settings/ProviderPresets.kt",
    [
        (
            "        // 自己机器上跑的:地址是本机的默认端口,跑在电脑上时改成电脑的局域网地址;不要 Key",
            "        // Jobby 自己的云端工人:两台本地模型跑在云沙箱里(jobby-agent 干活、jobby-cyber 渗透),\n"
            "        // 按 tools/jobby-sandbox 建好后把这里的地址改成沙箱的预览地址(网关 /v1),Key 填网关令牌\n"
            '        ProviderPreset("Jobby Sandbox", ProviderConfig.Kind.OpenAiCompat, "http://127.0.0.1:8080/v1", caps(context = 8_192),\n'
            '            selfHosted = true, defaultModel = "jobby-agent"),\n'
            "        // 自己机器上跑的:地址是本机的默认端口,跑在电脑上时改成电脑的局域网地址;不要 Key",
        ),
    ],
)

patch(
    "app/src/main/res/values/strings.xml",
    [
        (
            '    <string name="model_reasoning_title">Thinking effort · %1$s</string>',
            '    <string name="model_switch_pick">Choose model</string>\n'
            '    <string name="model_switch_cyber">Cyber security worker</string>\n'
            '    <string name="model_reasoning_title">Thinking effort · %1$s</string>',
        ),
    ],
)
