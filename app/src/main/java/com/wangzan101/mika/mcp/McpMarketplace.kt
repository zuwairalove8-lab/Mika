package com.wangzan101.mika.mcp

import com.wangzan101.mika.settings.McpServerConfig
import com.wangzan101.mika.settings.ProviderPresets

/** 市场分类:只决定分组显示,和连接方式无关。 */
enum class McpCategory(val label: String) {
    Career("Jobs & career"),
    Coding("Coding"),
    Research("Research"),
    Productivity("Productivity"),
    Data("Data & cloud"),
    Ops("Ops & payments"),
}

/** 连上以后怎么认证:OAuth 走 store.authorize,token 要用户自己粘一个 key,open 什么都不用。 */
enum class McpSignIn(val label: String) {
    OAuth("Sign in"),
    Token("Access token"),
    Open("No sign-in"),
}

/**
 * 市场里的一条连接器。
 *
 * 只收厂商托管的远程 MCP server(streamable HTTP),地址以厂商文档为准:手机上没有进程可起,
 * 纯 stdio/npm 的包(Playwright、filesystem 之类)进不了这份清单。
 */
data class McpConnector(
    val id: String,
    val name: String,
    val vendor: String,
    val category: McpCategory,
    val summary: String,
    val signIn: McpSignIn,
    val url: String,
    val transport: String = "streamable-http",
    /** 服务端另外提供只读端点时填这里(如 Linear 的 /mcp/readonly)。 */
    val readOnlyUrl: String = "",
    val tokenHint: String = "",
    /** 厂商文档;没有把握的不写,界面上就不显示这一行。 */
    val docsUrl: String = "",
)

object McpMarketplace {
    /** Jobby 沙箱的地址跟着应用里的预设走,不写死在市场里。 */
    private fun jobbySandboxUrl(): String {
        val base = ProviderPresets.all.firstOrNull { it.defaultModel == "jobby-agent" }?.baseUrl.orEmpty()
        val root = base.trimEnd('/').removeSuffix("/v1")
        return if (root.isBlank()) "" else "$root/mcp"
    }

    val connectors: List<McpConnector> = listOf(
        McpConnector(
            id = "jobby-sandbox",
            name = "Jobby sandbox",
            vendor = "Your cloud worker",
            category = McpCategory.Career,
            summary = "Run commands, read and write files, and use the security toolkit in your own Jobby box.",
            signIn = McpSignIn.Token,
            url = jobbySandboxUrl(),
            tokenHint = "Your Jobby sandbox key (the same one the provider uses).",
        ),
        McpConnector(
            id = "github",
            name = "GitHub",
            vendor = "GitHub",
            category = McpCategory.Coding,
            summary = "Repositories, files, issues, pull requests and code search from GitHub's official server.",
            signIn = McpSignIn.OAuth,
            url = "https://api.githubcopilot.com/mcp/",
            tokenHint = "A GitHub personal access token also works; sign-in is easier.",
            docsUrl = "https://github.com/github/github-mcp-server",
        ),
        McpConnector(
            id = "context7",
            name = "Context7",
            vendor = "Upstash",
            category = McpCategory.Coding,
            summary = "Version-specific documentation for the libraries you are actually using.",
            signIn = McpSignIn.Token,
            url = "https://mcp.context7.com/mcp",
            tokenHint = "Context7 API key.",
            docsUrl = "https://github.com/upstash/context7",
        ),
        McpConnector(
            id = "deepwiki",
            name = "DeepWiki",
            vendor = "Cognition",
            category = McpCategory.Coding,
            summary = "Answers questions about public GitHub repositories from their code and docs.",
            signIn = McpSignIn.Open,
            url = "https://mcp.deepwiki.com/mcp",
        ),
        McpConnector(
            id = "sentry",
            name = "Sentry",
            vendor = "Sentry",
            category = McpCategory.Coding,
            summary = "Search errors, read performance data and triage issues.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.sentry.dev/mcp",
            docsUrl = "https://mcp.sentry.dev/",
        ),
        McpConnector(
            id = "linear",
            name = "Linear",
            vendor = "Linear",
            category = McpCategory.Coding,
            summary = "Issues, projects and cycles; a read-only endpoint is available too.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.linear.app/mcp",
            readOnlyUrl = "https://mcp.linear.app/mcp/readonly",
            tokenHint = "A Linear API key works instead of signing in.",
            docsUrl = "https://linear.app/docs/mcp",
        ),
        McpConnector(
            id = "atlassian",
            name = "Jira & Confluence",
            vendor = "Atlassian",
            category = McpCategory.Coding,
            summary = "Search and update Jira work items and Confluence pages.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.atlassian.com/v2/mcp",
            docsUrl = "https://support.atlassian.com/atlassian-rovo-mcp-server/docs/getting-started-with-the-atlassian-remote-mcp-server/",
        ),
        McpConnector(
            id = "exa",
            name = "Exa search",
            vendor = "Exa",
            category = McpCategory.Research,
            summary = "Web, code and paper search, plus page contents for what it finds.",
            signIn = McpSignIn.Token,
            url = "https://mcp.exa.ai/mcp",
            tokenHint = "Exa API key; the endpoint also answers without one, rate-limited.",
        ),
        McpConnector(
            id = "perplexity",
            name = "Perplexity",
            vendor = "Perplexity",
            category = McpCategory.Research,
            summary = "Ask Perplexity's models and get answers with live web results.",
            signIn = McpSignIn.Token,
            url = "https://api.perplexity.ai/mcp",
            tokenHint = "Perplexity API key.",
        ),
        McpConnector(
            id = "notion",
            name = "Notion",
            vendor = "Notion",
            category = McpCategory.Productivity,
            summary = "Search, read and update the pages and databases you can already open.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.notion.com/mcp",
            docsUrl = "https://developers.notion.com/guides/mcp/get-started-with-mcp",
        ),
        McpConnector(
            id = "asana",
            name = "Asana",
            vendor = "Asana",
            category = McpCategory.Productivity,
            summary = "Tasks, projects, sections and portfolios.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.asana.com/v2/mcp",
        ),
        McpConnector(
            id = "supabase",
            name = "Supabase",
            vendor = "Supabase",
            category = McpCategory.Data,
            summary = "Query and manage projects, tables and branches; scope it to one project.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.supabase.com/mcp",
            tokenHint = "A Supabase personal access token works instead of signing in.",
            docsUrl = "https://supabase.com/docs/guides/getting-started/mcp",
        ),
        McpConnector(
            id = "neon",
            name = "Neon Postgres",
            vendor = "Neon",
            category = McpCategory.Data,
            summary = "Manage Neon projects and branches, and run SQL.",
            signIn = McpSignIn.Token,
            url = "https://mcp.neon.tech/mcp",
            tokenHint = "Neon API key.",
        ),
        McpConnector(
            id = "cloudflare",
            name = "Cloudflare API",
            vendor = "Cloudflare",
            category = McpCategory.Data,
            summary = "Search and call thousands of Cloudflare API endpoints, DNS and Workers included.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.cloudflare.com/mcp",
            docsUrl = "https://developers.cloudflare.com/agents/model-context-protocol/",
        ),
        McpConnector(
            id = "cloudflare-docs",
            name = "Cloudflare docs",
            vendor = "Cloudflare",
            category = McpCategory.Data,
            summary = "Search Cloudflare's developer documentation only; no account needed.",
            signIn = McpSignIn.Open,
            url = "https://docs.mcp.cloudflare.com/mcp",
        ),
        McpConnector(
            id = "posthog",
            name = "PostHog",
            vendor = "PostHog",
            category = McpCategory.Data,
            summary = "Product analytics: query events, funnels and insights.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.posthog.com/mcp",
        ),
        McpConnector(
            id = "stripe",
            name = "Stripe",
            vendor = "Stripe",
            category = McpCategory.Ops,
            summary = "Customers, payments and Stripe docs; use an agent key or sign in.",
            signIn = McpSignIn.OAuth,
            url = "https://mcp.stripe.com",
            docsUrl = "https://docs.stripe.com/mcp",
        ),
        McpConnector(
            id = "pagerduty",
            name = "PagerDuty",
            vendor = "PagerDuty",
            category = McpCategory.Ops,
            summary = "Incidents, on-call schedules and services.",
            signIn = McpSignIn.Token,
            url = "https://mcp.pagerduty.com/mcp",
            tokenHint = "PagerDuty API token.",
            docsUrl = "https://support.pagerduty.com/main/docs/pagerduty-mcp-server",
        ),
    ).filter { it.url.isNotBlank() }

    fun byCategory(category: McpCategory): List<McpConnector> =
        connectors.filter { it.category == category }

    /**
     * 安装一个连接器 = 把表单填好,不是直接连:token 由用户自己粘,OAuth 由用户点登录,
     * 保存后照旧要先测试通过才算接上。
     */
    fun configFor(connector: McpConnector, readOnly: Boolean = false): McpServerConfig = McpServerConfig(
        name = connector.name,
        url = if (readOnly && connector.readOnlyUrl.isNotBlank()) connector.readOnlyUrl else connector.url,
        transport = connector.transport,
        auth = if (connector.signIn == McpSignIn.OAuth) "oauth" else "token",
    )
}
