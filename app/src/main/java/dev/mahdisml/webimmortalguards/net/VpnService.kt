package dev.mahdisml.webimmortalguards.net

import android.app.NotificationChannel
import android.app.NotificationManager
import android.app.PendingIntent
import android.content.Intent
import android.graphics.BitmapFactory
import android.net.ProxyInfo
import android.net.VpnService
import android.os.IBinder
import android.os.ParcelFileDescriptor
import android.util.Log
import androidx.core.app.NotificationCompat
import dev.mahdisml.webimmortalguards.MainActivity
import dev.mahdisml.webimmortalguards.R
import dev.mahdisml.webimmortalguards.Strings.app_name
import dev.mahdisml.webimmortalguards.Strings.channel_id
import dev.mahdisml.webimmortalguards.Strings.engine_settings_extra
import dev.mahdisml.webimmortalguards.Strings.home_text_on
import dev.mahdisml.webimmortalguards.Strings.package_name
import dev.mahdisml.webimmortalguards.Strings.stop_action
import dev.mahdisml.webimmortalguards.Strings.vpn_address
import dev.mahdisml.webimmortalguards.Strings.vpn_state_key
import dev.mahdisml.webimmortalguards.Strings.vpn_state_prefs
import java.io.IOException

class VpnService : VpnService() {
    private val vpnAdapter = VpnAdapter()
    private var vpnInterface: ParcelFileDescriptor? = null

    override fun onCreate() {
        super.onCreate()
    }

    override fun onStartCommand(intent: Intent?, flags: Int, startId: Int): Int {
        if (intent?.action == stop_action) {
            stopVpn()
            return START_NOT_STICKY
        }
        startVpn(intent?.getStringExtra(engine_settings_extra) ?: "{}")
        return START_STICKY
    }

    override fun onBind(intent: Intent?): IBinder? = null

    override fun onDestroy() {
        stopVpn()
        super.onDestroy()
    }

    private fun setRunningState(running: Boolean) {
        getSharedPreferences(vpn_state_prefs, MODE_PRIVATE).edit()
            .putBoolean(vpn_state_key, running)
            .apply()
    }

    private fun stopVpn() {
        setRunningState(false)
        vpnAdapter.stop()
        try {
            vpnInterface?.close()
        } catch (e: IOException) {
            Log.e("WebImmortalGuards", "Unable to close VPN interface", e)
        } finally {
            vpnInterface = null
        }
        try {
            stopForeground(STOP_FOREGROUND_REMOVE)
        } catch (_: Exception) {
        }
        stopSelf()
    }

    private fun startVpn(settingsJson: String) {
        if (vpnInterface != null) return
        try {
            val channel = NotificationChannel(
                channel_id,
                app_name,
                NotificationManager.IMPORTANCE_DEFAULT
            )
            (getSystemService(NOTIFICATION_SERVICE) as NotificationManager)
                .createNotificationChannel(channel)

            val launchIntent = packageManager.getLaunchIntentForPackage(package_name)
                ?: Intent(this, MainActivity::class.java)
            val pendingIntent = PendingIntent.getActivity(
                this,
                0,
                launchIntent,
                PendingIntent.FLAG_IMMUTABLE or PendingIntent.FLAG_UPDATE_CURRENT
            )
            val notification = NotificationCompat.Builder(this, channel_id)
                .setContentTitle(app_name)
                .setSmallIcon(R.drawable.notification_logo)
                .setLargeIcon(BitmapFactory.decodeResource(resources, R.drawable.notification_logo))
                .setContentText(home_text_on)
                .setContentIntent(pendingIntent)
                .build()
            startForeground(1, notification)

            vpnAdapter.start(settingsJson)

            val builder = Builder()
            builder.setUnderlyingNetworks(null)
            builder.setMetered(false)
            builder.addDisallowedApplication(package_name)
            builder.setHttpProxy(ProxyInfo.buildDirectProxy("127.0.0.1", 4525))
            builder.addAddress(vpn_address, 32)
            builder.addDnsServer("8.8.8.8")

            vpnInterface = builder.setSession(app_name).establish()
                ?: throw IllegalStateException("Android did not establish the VPN interface")
            setRunningState(true)
        } catch (e: Exception) {
            Log.e("WebImmortalGuards", "Unable to start proxy service", e)
            stopVpn()
        }
    }

    fun isOn(): Boolean = vpnInterface != null && vpnAdapter.isOn()
}
