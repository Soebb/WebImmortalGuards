package dev.mahdisml.webimmortalguards.ui

import android.app.Activity
import android.content.Context
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.setValue
import androidx.lifecycle.ViewModel
import androidx.lifecycle.viewModelScope
import dev.mahdisml.webimmortalguards.data.SettingsRepository
import dev.mahdisml.webimmortalguards.net.VpnController
import kotlinx.coroutines.Job
import kotlinx.coroutines.launch
import org.json.JSONObject

class MainViewModel : ViewModel() {
    var pageState: Int? by mutableStateOf(null) // 0=greeting, 1=home, 2=settings
    private var checkPageStateJob: Job? = null
    private var greetingsDoneJob: Job? = null
    private var vpnController: VpnController? = null

    var vpnState: Boolean by mutableStateOf(false)
        private set

    var dnsProvider: String by mutableStateOf(SettingsRepository.DEFAULT_DNS_PROVIDER)
        private set
    var fragmentProfile: String by mutableStateOf(SettingsRepository.DEFAULT_FRAGMENT_PROFILE)
        private set
    private var engineSettingsLoaded = false

    fun setVpnState(ctx: Context) {
        val prepared = android.net.VpnService.prepare(ctx)
        if (prepared != null) {
            (ctx as Activity).startActivityForResult(prepared, 0x0F)
            return
        }

        if (vpnState) {
            vpnController?.endVpn()
            vpnState = false
        } else {
            viewModelScope.launch {
                if (!engineSettingsLoaded) refreshEngineSettings(ctx)
                if (vpnController == null) vpnController = VpnController(ctx)
                vpnController?.startVpn(engineSettingsJson())
                vpnState = true
            }
        }
    }

    fun checkVpnState(ctx: Context) {
        viewModelScope.launch {
            if (!engineSettingsLoaded) refreshEngineSettings(ctx)
            if (vpnController == null) vpnController = VpnController(ctx)
            vpnController?.let { vpnState = it.isOn() }
        }
    }

    fun loadEngineSettings(ctx: Context) {
        if (engineSettingsLoaded) return
        viewModelScope.launch {
            if (!engineSettingsLoaded) refreshEngineSettings(ctx)
        }
    }

    fun setDnsProvider(ctx: Context, provider: String) {
        if (provider !in SettingsRepository.DNS_PROVIDERS) return
        dnsProvider = provider
        viewModelScope.launch { SettingsRepository(ctx).setDnsProvider(provider) }
    }

    fun setFragmentProfile(ctx: Context, profile: String) {
        if (profile !in SettingsRepository.FRAGMENT_PROFILES) return
        fragmentProfile = profile
        viewModelScope.launch { SettingsRepository(ctx).setFragmentProfile(profile) }
    }

    private suspend fun refreshEngineSettings(ctx: Context) {
        val repository = SettingsRepository(ctx)
        dnsProvider = repository.getDnsProvider()
        fragmentProfile = repository.getFragmentProfile()
        engineSettingsLoaded = true
    }

    private fun engineSettingsJson(): String = JSONObject()
        .put("dnsProvider", dnsProvider)
        .put("fragmentProfile", fragmentProfile)
        .toString()

    fun checkPageState(ctx: Context) {
        checkPageStateJob?.cancel()
        checkPageStateJob = viewModelScope.launch {
            pageState = if (SettingsRepository(ctx).getGreetingsState()) 1 else 0
        }
    }

    fun greetingsDone(ctx: Context) {
        greetingsDoneJob?.cancel()
        greetingsDoneJob = viewModelScope.launch {
            SettingsRepository(ctx).setGreetingsState(true)
            checkPageState(ctx)
        }
    }
}
