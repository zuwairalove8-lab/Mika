package com.wangzan101.mika.ui

import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.height
import androidx.compose.foundation.layout.padding
import com.wangzan101.mika.ui.components.MikaDialog
import androidx.compose.material3.Checkbox
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.runtime.Composable
import androidx.compose.runtime.collectAsState
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.rememberCoroutineScope
import androidx.compose.runtime.saveable.rememberSaveable
import androidx.compose.runtime.setValue
import androidx.compose.ui.Modifier
import androidx.compose.ui.platform.LocalContext
import androidx.compose.ui.res.stringResource
import androidx.compose.ui.text.input.PasswordVisualTransformation
import androidx.compose.ui.unit.dp
import com.wangzan101.mika.R
import com.wangzan101.mika.mcp.McpCategory
import com.wangzan101.mika.mcp.McpConnector
import com.wangzan101.mika.mcp.McpMarketplace
import com.wangzan101.mika.settings.McpServerConfig
import com.wangzan101.mika.settings.McpServerStore
import com.wangzan101.mika.ui.components.GroupCard
import com.wangzan101.mika.ui.components.GroupLabel
import com.wangzan101.mika.ui.components.ListRow
import com.wangzan101.mika.ui.components.MikaSwitch
import com.wangzan101.mika.ui.components.PageScaffold
import com.wangzan101.mika.ui.components.SegmentedControl
import com.wangzan101.mika.ui.components.RowChevron
import com.wangzan101.mika.ui.components.ButtonKind
import com.wangzan101.mika.ui.components.EmptyNote
import com.wangzan101.mika.ui.components.MikaButton
import com.wangzan101.mika.ui.components.ButtonSize
import com.wangzan101.mika.ui.theme.MikaIcons
import com.wangzan101.mika.ui.theme.MikaTheme
import com.wangzan101.mika.ui.theme.MikaType
import android.content.Intent
import android.net.Uri
import androidx.compose.ui.platform.testTag
import kotlinx.coroutines.launch

/** 设置 › MCP 服务器:连接外部 MCP server(outbound),和「连接电脑」的 inbound 设置分开。 */
@Composable
fun McpServersScreen(store: McpServerStore, onBack: () -> Unit) {
    val servers by store.servers.collectAsState()
    val health by store.health.collectAsState()
    var editing by remember { mutableStateOf<McpServerConfig?>(null) }
    var adding by remember { mutableStateOf(false) }
    var refreshing by remember { mutableStateOf(false) }
    var browsing by remember { mutableStateOf(false) }
    var template by remember { mutableStateOf<McpServerConfig?>(null) }
    val scope = rememberCoroutineScope()

    if (browsing) {
        McpMarketplacePage(
            onBack = { browsing = false },
            onInstall = { connector ->
                browsing = false
                template = McpMarketplace.configFor(connector)
            },
        )
    } else PageScaffold(stringResource(R.string.mcp_servers_title), onBack) {
        if (servers.isEmpty()) {
            GroupCard {
                ListRow(MikaIcons.Link, stringResource(R.string.mcp_servers_empty), stringResource(R.string.mcp_servers_empty_sub), first = true)
            }
        } else {
            GroupCard {
                servers.forEachIndexed { i, server ->
                    val state = health[server.id]
                    val address = if (server.transport == "stdio") server.command else server.url
                    ListRow(
                        MikaIcons.Link, server.name,
                        subtitle = (state?.let {
                            if (it.ok) stringResource(R.string.mcp_servers_status_ok, it.tools.size)
                            else stringResource(R.string.mcp_servers_status_fail, it.message.orEmpty())
                        } ?: address),
                        detail = state?.let { address },
                        first = i == 0,
                        onClick = { editing = server },
                    ) {
                        MikaSwitch(server.enabled, { on -> store.setEnabled(server.id, on) })
                    }
                }
            }
        }
        Row(Modifier.padding(top = 12.dp), horizontalArrangement = Arrangement.spacedBy(12.dp)) {
            MikaButton(stringResource(R.string.mcp_servers_add), { adding = true }, size = ButtonSize.Small)
            MikaButton(
                stringResource(if (refreshing) R.string.mcp_servers_testing else R.string.mcp_servers_refresh_all),
                {
                    refreshing = true
                    scope.launch {
                        store.testAll()
                        refreshing = false
                    }
                },
                size = ButtonSize.Small,
                enabled = !refreshing && servers.isNotEmpty(),
            )
        }
        MikaButton(
            "Browse MCP marketplace",
            { browsing = true },
            Modifier.fillMaxWidth().padding(top = 10.dp),
            ButtonKind.Tonal,
            ButtonSize.Small,
        )
        GroupLabel(stringResource(R.string.mcp_servers_help))
        Text(
            stringResource(R.string.mcp_servers_help_text),
            Modifier.padding(horizontal = 16.dp),
        )
    }

    if (adding || editing != null || template != null) {
        McpServerDialog(
            store = store,
            initial = editing,
            template = if (adding || editing != null) null else template,
            onDismiss = { adding = false; editing = null; template = null },
            onChanged = { adding = false; editing = null; template = null },
        )
    }
}

@Composable
private fun McpServerDialog(
    store: McpServerStore,
    initial: McpServerConfig?,
    onDismiss: () -> Unit,
    onChanged: () -> Unit,
    template: McpServerConfig? = null,
) {
    // template 只用来把市场里的连接器填进表单,没有 id,所以保存走 add 而不是 update。
    val seed = initial ?: template
    var name by remember { mutableStateOf(seed?.name.orEmpty()) }
    var url by remember { mutableStateOf(seed?.url.orEmpty()) }
    var token by remember { mutableStateOf("") }
    var allowLocal by remember { mutableStateOf(seed?.allowLocalHttp == true) }
    var trustAnnotations by remember { mutableStateOf(seed?.trust == "trust-annotations") }
    var oauth by remember { mutableStateOf(seed?.auth == "oauth") }
    var transport by remember { mutableStateOf(seed?.transport ?: "streamable-http") }
    var command by remember { mutableStateOf(seed?.command.orEmpty()) }
    var allowlist by remember { mutableStateOf(seed?.allowedTools?.joinToString(", ").orEmpty()) }
    var error by remember { mutableStateOf<String?>(null) }
    var testing by remember { mutableStateOf(false) }
    var signingIn by remember { mutableStateOf(false) }
    var savedId by remember { mutableStateOf(initial?.id) }
    val scope = rememberCoroutineScope()
    val context = LocalContext.current
    val signInLabel = stringResource(R.string.mcp_servers_sign_in)
    val signInOk = stringResource(R.string.mcp_servers_sign_in_ok)
    val transportIds = listOf("streamable-http", "http-sse", "stdio")
    val transportLabels = listOf(
        stringResource(R.string.mcp_servers_transport_http),
        stringResource(R.string.mcp_servers_transport_sse),
        stringResource(R.string.mcp_servers_transport_stdio),
    )

    fun config() = McpServerConfig(
        id = savedId ?: initial?.id ?: java.util.UUID.randomUUID().toString(),
        name = name.trim(),
        url = if (transport == "stdio") "" else url.trim(),
        allowLocalHttp = allowLocal,
        trust = if (trustAnnotations) "trust-annotations" else "restricted",
        auth = if (oauth && transport != "stdio") "oauth" else "token",
        transport = transport,
        command = if (transport == "stdio") command.trim() else "",
        allowedTools = allowlist.split(',').map { it.trim() }.filter { it.isNotEmpty() }.takeIf { it.isNotEmpty() },
    )

    fun save(): McpServerConfig? {
        val cfg = config()
        val result = if (savedId == null) {
            store.add(cfg, token.ifBlank { null }).onSuccess { savedId = it.id }
        } else {
            store.update(cfg).also {
                if (it.isSuccess && token.isNotBlank()) store.setToken(cfg.id, token)
                if (it.isSuccess && !oauth && initial?.auth == "oauth") store.clearOAuth(cfg.id)
            }
        }
        result.exceptionOrNull()?.let { error = it.message; return null }
        error = null
        return cfg
    }

    MikaDialog(
        onDismissRequest = onDismiss,
        title = { Text(stringResource(if (initial == null) R.string.mcp_servers_add else R.string.mcp_servers_edit)) },
        text = {
            Column {
                OutlinedTextField(name, { name = it }, label = { Text(stringResource(R.string.mcp_servers_name)) }, singleLine = true, modifier = Modifier.fillMaxWidth())
                SegmentedControl(
                    options = transportLabels,
                    selected = transportIds.indexOf(transport).coerceAtLeast(0),
                    onSelect = { transport = transportIds[it] },
                    modifier = Modifier.padding(top = 8.dp),
                )
                if (transport == "stdio") {
                    OutlinedTextField(
                        command, { command = it },
                        label = { Text(stringResource(R.string.mcp_servers_command)) },
                        singleLine = true,
                        modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                    )
                    Text(stringResource(R.string.mcp_servers_stdio_help), Modifier.padding(top = 4.dp))
                } else {
                    OutlinedTextField(url, { url = it }, label = { Text(stringResource(R.string.mcp_servers_url)) }, singleLine = true, modifier = Modifier.fillMaxWidth().padding(top = 8.dp))
                    if (!oauth) {
                        OutlinedTextField(
                            token, { token = it }, label = { Text(stringResource(R.string.mcp_servers_token)) },
                            singleLine = true, visualTransformation = PasswordVisualTransformation(),
                            modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                        )
                    }
                }
                OutlinedTextField(
                    allowlist, { allowlist = it },
                    label = { Text(stringResource(R.string.mcp_servers_allowlist)) },
                    singleLine = true,
                    modifier = Modifier.fillMaxWidth().padding(top = 8.dp),
                )
                if (transport != "stdio") ToggleRow(stringResource(R.string.mcp_servers_use_oauth), oauth) { oauth = it }
                if (oauth && transport != "stdio") {
                    TextButton({
                        val saved = save() ?: return@TextButton
                        signingIn = true
                        scope.launch {
                            val result = store.authorize(saved) { link ->
                                context.startActivity(
                                    Intent(Intent.ACTION_VIEW, Uri.parse(link))
                                        .addCategory(Intent.CATEGORY_BROWSABLE)
                                        .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK),
                                )
                            }
                            signingIn = false
                            result.fold(
                                onSuccess = { error = signInOk },
                                onFailure = {
                                    error = context.getString(
                                        R.string.mcp_servers_sign_in_failed,
                                        it.message ?: it.javaClass.simpleName,
                                    )
                                },
                            )
                        }
                    }) { Text(signInLabel) }
                }
                if (transport != "stdio") ToggleRow(stringResource(R.string.mcp_servers_allow_local_http), allowLocal) { allowLocal = it }
                ToggleRow(stringResource(R.string.mcp_servers_trust_annotations), trustAnnotations) { trustAnnotations = it }
                error?.let { Text(it, Modifier.padding(top = 6.dp)) }
                if (testing) Text(stringResource(R.string.mcp_servers_testing), Modifier.padding(top = 6.dp))
                if (signingIn) Text(stringResource(R.string.mcp_servers_signing_in), Modifier.padding(top = 6.dp))
                if (initial != null) TextButton({ store.remove(initial.id); onChanged() }) { Text(stringResource(R.string.mcp_servers_delete)) }
            }
        },
        confirmButton = {
            TextButton({
                if (save() != null) onChanged()
            }) { Text(stringResource(R.string.mcp_servers_save)) }
        },
        dismissButton = {
            TextButton({
                val saved = save() ?: return@TextButton
                testing = true
                scope.launch {
                    val result = store.test(saved)
                    testing = false
                    result.fold(
                        onSuccess = { error = "OK: ${it.serverName ?: ""} · ${it.tools.size}" },
                        onFailure = { error = it.message ?: it.javaClass.simpleName },
                    )
                }
            }) { Text(stringResource(R.string.mcp_servers_save_test)) }
        },
    )
}

/**
 * 连接器市场:列出厂商托管的远程 MCP server,点一条就把表单填好。
 * 不直接建连接——token、OAuth 登录和测试还是走同一套表单,免得绕过校验。
 */
@Composable
private fun McpMarketplacePage(onBack: () -> Unit, onInstall: (McpConnector) -> Unit) {
    val categories = McpCategory.entries
    var category by rememberSaveable { mutableStateOf(McpCategory.Career.name) }
    val selected = categories.firstOrNull { it.name == category } ?: categories.first()
    val listed = remember(selected) { McpMarketplace.byCategory(selected) }
    PageScaffold("MCP marketplace", onBack) {
        Text(
            "Hosted MCP servers you can add in one tap. Each stays a normal server afterwards: edit its token, allowlist or remove it like any other.",
            style = MikaType.Caption, color = MikaTheme.colors.ink2,
        )
        Spacer(Modifier.height(10.dp))
        SegmentedControl(categories.map { it.label }, categories.indexOf(selected), { category = categories[it].name })
        Spacer(Modifier.height(12.dp))
        if (listed.isEmpty()) {
            EmptyNote("No hosted connector in this category yet — add your own with its URL.")
        } else {
            GroupCard {
                listed.forEachIndexed { index, connector ->
                    ListRow(
                        MikaIcons.Link,
                        connector.name,
                        subtitle = "${connector.vendor} · ${connector.signIn.label}",
                        first = index == 0,
                        detail = connector.summary,
                        onClick = { onInstall(connector) },
                    )
                }
            }
        }
        GroupLabel("Custom connector")
        Text(
            "Anything not listed still works: add it by URL with a token, or sign in with OAuth. " +
                "Only servers that speak MCP over HTTPS work this way; process-based servers need a desktop or the sandbox.",
            style = MikaType.Caption, color = MikaTheme.colors.ink2,
            modifier = Modifier.padding(horizontal = 16.dp),
        )
    }
}

@Composable
private fun ToggleRow(title: String, checked: Boolean, onChecked: (Boolean) -> Unit) {
    androidx.compose.foundation.layout.Row(Modifier.fillMaxWidth().padding(top = 6.dp)) {
        Checkbox(checked, onCheckedChange = onChecked)
        Text(title, Modifier.padding(start = 4.dp))
    }
}
