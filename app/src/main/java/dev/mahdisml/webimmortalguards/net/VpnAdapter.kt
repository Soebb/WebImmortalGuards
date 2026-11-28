package dev.mahdisml.webimmortalguards.net

import android.util.Log
import com.chaquo.python.PyObject
import com.chaquo.python.Python
import kotlinx.coroutines.CoroutineScope
import kotlinx.coroutines.Dispatchers
import kotlinx.coroutines.Job
import kotlinx.coroutines.cancel
import kotlinx.coroutines.launch

class VpnAdapter {
    private var pythonJob: Job? = null
    @Volatile private var smlwb: PyObject? = null
    @Volatile private var stopRequested = false

    fun start(settingsJson: String) {
        stop()
        stopRequested = false
        try {
            pythonJob = CoroutineScope(Dispatchers.IO).launch {
                try {
                    val module = Python.getInstance().getModule("smlwb")
                    module.callAttr("configure", settingsJson)
                    smlwb = module
                    if (stopRequested) {
                        module.callAttr("stop")
                        return@launch
                    }
                    module.callAttr("main")
                } catch (e: Exception) {
                    Log.e("WebImmortalGuards", "Python engine failed", e)
                    stop()
                }
            }
        } catch (e: Exception) {
            Log.e("WebImmortalGuards", "Unable to start Python engine", e)
            stop()
        }
    }

    fun stop() {
        stopRequested = true
        val module = smlwb
        try {
            module?.callAttr("stop")
        } catch (e: Exception) {
            Log.w("WebImmortalGuards", "Python engine stop request failed", e)
        }
        pythonJob?.cancel("stop")
        smlwb = null
        pythonJob = null
    }

    fun isOn(): Boolean = !stopRequested && (pythonJob?.isActive == true) && (smlwb != null)
}
