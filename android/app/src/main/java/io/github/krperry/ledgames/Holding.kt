package io.github.krperry.ledgames

import android.content.Context
import android.hardware.Sensor
import android.hardware.SensorEvent
import android.hardware.SensorEventListener
import android.hardware.SensorManager
import android.view.Surface
import android.view.View
import kotlin.math.abs

/** Is the phone held upright, although the picture lies on its side? Then
 *  "up" for the player is left or right for the picture. */
class Holding(private val view: View) : SensorEventListener {
    private val manager =
        view.context.getSystemService(Context.SENSOR_SERVICE) as SensorManager
    @Volatile private var upright = false

    fun watch(on: Boolean) {
        val sensor = manager.getDefaultSensor(Sensor.TYPE_ACCELEROMETER)
        if (on && sensor != null) manager.registerListener(this, sensor,
            SensorManager.SENSOR_DELAY_NORMAL)
        else manager.unregisterListener(this)
    }

    override fun onSensorChanged(event: SensorEvent) {
        val (x, y) = event.values
        upright = y > 3 && y > abs(x) * 1.5f
    }

    override fun onAccuracyChanged(sensor: Sensor, accuracy: Int) {}

    /** Which way of the picture is up for the player. */
    fun up(): String = if (!upright) "up" else when (view.display?.rotation) {
        Surface.ROTATION_90 -> "left"
        Surface.ROTATION_270 -> "right"
        else -> "up"
    }
}
