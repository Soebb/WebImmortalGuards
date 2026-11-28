package dev.mahdisml.webimmortalguards.data

import android.content.Context
import dev.mahdisml.webimmortalguards.Core

class SettingsRepository(ctx: Context) {
    private val core = Core(ctx)

    suspend fun getGreetingsState(): Boolean = core.load("greeting_passed") == "true"

    suspend fun setGreetingsState(state: Boolean) {
        core.save("greeting_passed", state.toString())
    }

    suspend fun getDnsProvider(): String =
        core.load("dns_provider")?.takeIf { it in DNS_PROVIDERS } ?: DEFAULT_DNS_PROVIDER

    suspend fun setDnsProvider(provider: String) {
        require(provider in DNS_PROVIDERS) { "Unsupported DNS provider" }
        core.save("dns_provider", provider)
    }

    suspend fun getFragmentProfile(): String =
        core.load("fragment_profile")?.takeIf { it in FRAGMENT_PROFILES } ?: DEFAULT_FRAGMENT_PROFILE

    suspend fun setFragmentProfile(profile: String) {
        require(profile in FRAGMENT_PROFILES) { "Unsupported fragmentation profile" }
        core.save("fragment_profile", profile)
    }

    companion object {
        const val DEFAULT_DNS_PROVIDER = "rethinkdns"
        const val DEFAULT_FRAGMENT_PROFILE = "auto"
        val DNS_PROVIDERS = setOf("rethinkdns", "cloudflare", "google")
        val FRAGMENT_PROFILES = setOf("auto", "balanced", "compatibility")
    }
}
