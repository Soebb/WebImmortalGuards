package dev.mahdisml.webimmortalguards.net

import android.content.Context
import android.content.Intent
import androidx.core.content.ContextCompat
import dev.mahdisml.webimmortalguards.Strings.engine_settings_extra
import dev.mahdisml.webimmortalguards.Strings.package_name
import dev.mahdisml.webimmortalguards.Strings.start_action
import dev.mahdisml.webimmortalguards.Strings.stop_action
import dev.mahdisml.webimmortalguards.Strings.vpn_state_key
import dev.mahdisml.webimmortalguards.Strings.vpn_state_prefs

class VpnController(private val ctx: Context) {
    fun startVpn(settingsJson: String = "{}") {
        val intent = Intent(ctx, VpnService::class.java).apply {
            action = start_action
            putExtra(engine_settings_extra, settingsJson)
        }
        ContextCompat.startForegroundService(ctx, intent)
    }

    fun endVpn() {
        val intent = Intent(ctx, VpnService::class.java).apply {
            action = stop_action
        }
        ContextCompat.startForegroundService(ctx, intent)
    }

    fun isOn(): Boolean =
        ctx.getSharedPreferences(vpn_state_prefs, Context.MODE_PRIVATE)
            .getBoolean(vpn_state_key, false)
}
