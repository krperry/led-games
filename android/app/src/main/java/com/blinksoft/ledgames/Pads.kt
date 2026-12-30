package com.blinksoft.ledgames

import android.content.Context
import android.hardware.input.InputManager
import android.os.Build
import android.os.CombinedVibration
import android.os.Handler
import android.os.Looper
import android.os.VibrationEffect
import android.os.Vibrator
import android.view.InputDevice
import android.view.KeyEvent
import android.view.MotionEvent
import kotlin.math.abs

/** Game controllers, by Bluetooth or USB. pads.py reads what is sent here. */
class Pads(context: Context, private val send: (String) -> Unit) :
    InputManager.InputDeviceListener {

    private val manager = context.getSystemService(InputManager::class.java)
    private val known = HashSet<Int>()
    private val told = HashMap<Int, String>()    // the last of the sticks

    init {
        manager.registerInputDeviceListener(this,
            Handler(Looper.getMainLooper()))
        manager.inputDeviceIds.forEach(::onInputDeviceAdded)
    }

    fun close() = manager.unregisterInputDeviceListener(this)

    // ---- controllers that come and go ------------------------------------
    /** Some phones have parts inside that call themselves a controller, so
     *  look for the A button too. */
    private fun isPad(device: InputDevice?): Boolean {
        if (device == null || device.isVirtual) return false
        val pad = InputDevice.SOURCE_GAMEPAD
        val stick = InputDevice.SOURCE_JOYSTICK
        return (device.sources and pad == pad
                || device.sources and stick == stick)
            && device.hasKeys(KeyEvent.KEYCODE_BUTTON_A)[0]
    }

    override fun onInputDeviceAdded(id: Int) {
        val device = InputDevice.getDevice(id)
        if (!isPad(device) || !known.add(id)) return
        send("J $id + ${device!!.name.replace('\n', ' ')}")
    }

    override fun onInputDeviceRemoved(id: Int) {
        told.remove(id)
        if (known.remove(id)) send("J $id -")
    }

    /** Android also calls this for a controller that finished connecting. */
    override fun onInputDeviceChanged(id: Int) = onInputDeviceAdded(id)

    /** The app lost the keys: pads.py lets go of everything, too. */
    fun forget() = told.clear()

    // ---- buttons ---------------------------------------------------------
    fun key(event: KeyEvent): Boolean {
        if (event.deviceId !in known) return false
        val name = NAMES[event.keyCode] ?: return false
        if (event.repeatCount > 0) return true
        val down = event.action == KeyEvent.ACTION_DOWN
        send("J ${event.deviceId} B $name ${if (down) 1 else 0}")
        return true
    }

    // ---- sticks, triggers, and the directional pad of most controllers ---
    fun motion(event: MotionEvent): Boolean {
        val id = event.deviceId
        if (id !in known || event.source and InputDevice.SOURCE_JOYSTICK
            != InputDevice.SOURCE_JOYSTICK) return false
        val device = event.device ?: return false
        // Between two events a stick may have gone there and back.
        for (i in 0 until event.historySize) sticks(id, device, event, i)
        sticks(id, device, event, -1)
        return true
    }

    private fun sticks(id: Int, device: InputDevice, event: MotionEvent,
                       past: Int) {
        fun has(axis: Int) = device.getMotionRange(axis) != null
        fun read(axis: Int): Float {
            val value = if (past < 0) event.getAxisValue(axis)
                else event.getHistoricalAxisValue(axis, past)
            val rest = device.getMotionRange(axis)?.flat ?: 0f
            return if (abs(value) > rest) value else 0f
        }
        fun trigger(one: Int, other: Int) =
            if (has(one)) read(one) else read(other)
        // Some have the right stick on other axes. Those have no Z.
        val z = has(MotionEvent.AXIS_Z) && has(MotionEvent.AXIS_RZ)
        val numbers = floatArrayOf(
            read(MotionEvent.AXIS_X), read(MotionEvent.AXIS_Y),
            read(if (z) MotionEvent.AXIS_Z else MotionEvent.AXIS_RX),
            read(if (z) MotionEvent.AXIS_RZ else MotionEvent.AXIS_RY),
            trigger(MotionEvent.AXIS_LTRIGGER, MotionEvent.AXIS_BRAKE),
            trigger(MotionEvent.AXIS_RTRIGGER, MotionEvent.AXIS_GAS),
            read(MotionEvent.AXIS_HAT_X), read(MotionEvent.AXIS_HAT_Y))
        // Two digits are enough, and most tiny moves need no message then.
        val text = numbers.joinToString(" ") {
            (Math.round(it * 100) / 100f).toString() }
        if (told.put(id, text) != text) send("J $id A $text")
    }

    // ---- vibration -------------------------------------------------------
    /** low is the slow and strong motor, high the fast one. 0 to 1. */
    fun rumble(id: Int, low: Float, high: Float, time: Int): Boolean {
        val device = InputDevice.getDevice(id) ?: return false
        fun shake(strength: Float) = VibrationEffect.createOneShot(
            time.toLong(), (strength * 255).toInt().coerceIn(1, 255))
        if (Build.VERSION.SDK_INT >= 31) {
            val motors = device.vibratorManager
            val ids = motors.vibratorIds
            if (ids.isEmpty()) return false
            if (time <= 0 || low + high <= 0) {
                motors.cancel()
                return true
            }
            if (ids.size == 1) {
                motors.vibrate(CombinedVibration.createParallel(
                    shake(maxOf(low, high))))
                return true
            }
            val both = CombinedVibration.startParallel()
            if (low > 0) both.addVibrator(ids[0], shake(low))
            if (high > 0) both.addVibrator(ids[1], shake(high))
            motors.vibrate(both.combine())
            return true
        }
        @Suppress("DEPRECATION")
        val motor: Vibrator = device.vibrator
        if (!motor.hasVibrator()) return false
        if (time <= 0 || low + high <= 0) motor.cancel()
        else motor.vibrate(shake(maxOf(low, high)))
        return true
    }

    private companion object {
        /** Our names, as in pads.py. Android gives the names of an Xbox
         *  controller to the buttons of all others. */
        val NAMES = mapOf(
            KeyEvent.KEYCODE_BUTTON_A to "a",
            KeyEvent.KEYCODE_BUTTON_B to "b",
            KeyEvent.KEYCODE_BUTTON_X to "x",
            KeyEvent.KEYCODE_BUTTON_Y to "y",
            KeyEvent.KEYCODE_BUTTON_L1 to "lb",
            KeyEvent.KEYCODE_BUTTON_R1 to "rb",
            KeyEvent.KEYCODE_BUTTON_L2 to "lt",
            KeyEvent.KEYCODE_BUTTON_R2 to "rt",
            KeyEvent.KEYCODE_BUTTON_THUMBL to "ls",
            KeyEvent.KEYCODE_BUTTON_THUMBR to "rs",
            KeyEvent.KEYCODE_BUTTON_START to "start",
            KeyEvent.KEYCODE_MENU to "start",
            KeyEvent.KEYCODE_BUTTON_SELECT to "back",
            // Never Android's Back: a slip would leave the game.
            KeyEvent.KEYCODE_BACK to "back",
            KeyEvent.KEYCODE_DPAD_UP to "up",
            KeyEvent.KEYCODE_DPAD_DOWN to "down",
            KeyEvent.KEYCODE_DPAD_LEFT to "left",
            KeyEvent.KEYCODE_DPAD_RIGHT to "right",
            KeyEvent.KEYCODE_DPAD_CENTER to "a")
    }
}
