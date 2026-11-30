package com.wangzan101.mika.ui

import androidx.compose.foundation.background
import androidx.compose.foundation.clickable
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Box
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.layout.size
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.Icon
import androidx.compose.material3.Text
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.draw.clip
import androidx.compose.ui.draw.rotate
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.style.TextOverflow
import androidx.compose.ui.unit.dp
import com.wangzan101.mika.R
import com.wangzan101.mika.core.model.ModelRole
import com.wangzan101.mika.settings.ModelOptions
import com.wangzan101.mika.settings.ProviderStore
import com.wangzan101.mika.ui.theme.MikaIcons
import com.wangzan101.mika.ui.theme.MikaShapes
import com.wangzan101.mika.ui.theme.MikaTheme
import com.wangzan101.mika.ui.theme.MikaType

/**
 * 输入栏上的模型开关:一点就列出所有已连接服务商里能当主模型的模型,选了立刻换主模型。
 *
 * 用在「同一个 App,两支 AI」:沙箱里跑的 jobby-agent(干活)和 jobby-cyber(渗透),
 * 以及任何别的服务商,都在这一张表里,不必每次都去设置里翻。
 * 只有一条可选时返回,输入栏和以前一模一样。
 */
@Composable
internal fun ModelSwitch(store: ProviderStore, modifier: Modifier = Modifier) {
    val c = MikaTheme.colors
    val providers by store.providers.collectAsState()
    val configs by store.configs.collectAsState()
    val roles by store.roles.collectAsState()
    val current = roles.main?.let { id -> configs.firstOrNull { it.id == id } }
    val rows = providers.flatMap { p ->
        ModelOptions.ofProvider(p, configs).filter { it.canBeMain }.map { p to it }
    }
    if (rows.size < 2) return
    var open by remember { mutableStateOf(false) }
    val cyber = current?.model?.contains("cyber", ignoreCase = true) == true
    Box(modifier) {
        Row(
            Modifier.clip(MikaShapes.Pill).background(c.fill)
                .clickable(onClickLabel = stringResource(R.string.model_switch_pick)) { open = true }
                .padding(start = 10.dp, end = 8.dp, top = 5.dp, bottom = 5.dp),
            verticalAlignment = Alignment.CenterVertically,
            horizontalArrangement = Arrangement.spacedBy(5.dp),
        ) {
            Icon(
                if (cyber) MikaIcons.Shield else MikaIcons.Spark, null, Modifier.size(13.dp),
                tint = if (cyber) c.warn else c.accent,
            )
            Text(
                current?.model?.let(::shortModelName) ?: stringResource(R.string.model_switch_pick),
                style = MikaType.Caption, color = c.ink2, maxLines = 1, overflow = TextOverflow.Ellipsis,
            )
            Icon(MikaIcons.Chevron, null, Modifier.size(11.dp).rotate(90f), tint = c.ink3)
        }
        DropdownMenu(expanded = open, onDismissRequest = { open = false }) {
            rows.forEach { (provider, option) ->
                val picked = option.id == current?.model
                DropdownMenuItem(
                    text = {
                        Column {
                            Text(option.id, style = MikaType.Body, maxLines = 1, overflow = TextOverflow.Ellipsis)
                            Text(
                                if (option.id.contains("cyber", ignoreCase = true)) stringResource(R.string.model_switch_cyber)
                                else provider.name,
                                style = MikaType.Caption, color = c.ink3, maxLines = 1,
                            )
                        }
                    },
                    trailingIcon = if (picked) ({ Icon(MikaIcons.Check, null, Modifier.size(16.dp), tint = c.accent) }) else null,
                    onClick = {
                        // 换主模型:配置没有就当场建一条(和设置里选模型是同一条路)
                        store.use(ModelRole.Main, provider.id, option.id, option.capabilities)
                        open = false
                    },
                )
            }
        }
    }
}

/** 输入栏上放得下的叫法:jobby-cyber → Cyber。 */
private fun shortModelName(model: String): String {
    val tail = model.substringAfterLast('/').removeSuffix(":latest")
    val bare = tail.substringAfter(':', tail)
    val word = bare.removePrefix("jobby-").ifBlank { bare }
    return word.replaceFirstChar { it.uppercase() }.take(18)
}
