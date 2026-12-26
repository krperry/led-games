package io.github.krperry.ledgames

import android.app.Instrumentation
import android.app.UiAutomation
import android.content.Intent
import android.os.Bundle
import android.os.SystemClock
import android.util.Log
import android.view.InputDevice
import android.view.InputEvent
import android.view.MotionEvent
import android.view.MotionEvent.PointerCoords
import android.view.MotionEvent.PointerProperties

/** Plays Auto Race with two fingers, which adb cannot do. What the app says
 *  and which gestures it made are in the log. Places are parts of the screen. */
class TwoFingers : Instrumentation() {
    private val down = sortedMapOf<Int, Pair<Float, Float>>()
    private var since = 0L
    // Else Android turns TalkBack off for the test.
    private val phone by lazy { getUiAutomation(
        UiAutomation.FLAG_DONT_SUPPRESS_ACCESSIBILITY_SERVICES) }
    private var width = 0
    private var height = 0

    override fun onCreate(arguments: Bundle?) {
        super.onCreate(arguments)
        start()
    }

    private fun send(action: Int) {
        val now = SystemClock.uptimeMillis()
        val names = down.keys.map { PointerProperties().apply {
            id = it
            toolType = MotionEvent.TOOL_TYPE_FINGER
        } }.toTypedArray()
        val places = down.values.map { (px, py) -> PointerCoords().apply {
            x = px * width
            y = py * height
            pressure = 1f
            size = 1f
        } }.toTypedArray()
        val event = MotionEvent.obtain(since, now, action, down.size, names,
            places, 0, 0, 1f, 1f, 0, 0, InputDevice.SOURCE_TOUCHSCREEN, 0)
        // Through the filter where TalkBack takes touches, as from a finger.
        // The usual call goes past it, and would prove nothing.
        UiAutomation::class.java.getMethod("injectInputEventToInputFilter",
            InputEvent::class.java).invoke(phone, event)
        event.recycle()
    }

    private fun change(finger: Int, first: Int, more: Int) {
        val index = down.keys.indexOf(finger)
        send(if (down.size == 1) first
             else more or (index shl MotionEvent.ACTION_POINTER_INDEX_SHIFT))
    }

    private fun press(finger: Int, x: Float, y: Float) {
        if (down.isEmpty()) since = SystemClock.uptimeMillis()
        down[finger] = x to y
        change(finger, MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN)
    }

    private fun lift(finger: Int) {
        change(finger, MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP)
        down.remove(finger)
    }

    private fun slide(dx: Float, dy: Float, vararg fingers: Int) {
        repeat(5) {
            for (f in fingers) down[f] = down.getValue(f).let { (x, y) ->
                x + dx / 5 to y + dy / 5 }
            send(MotionEvent.ACTION_MOVE)
            SystemClock.sleep(16)
        }
    }

    private fun doubleTap() = repeat(2) {
        press(0, .3f, .7f)
        lift(0)
        SystemClock.sleep(90)
    }

    private fun step(name: String, wait: Long, action: () -> Unit) {
        Log.i("LEDGames", "step: $name")
        action()
        SystemClock.sleep(wait)
    }

    override fun onStart() {
        targetContext.startActivity(Intent(targetContext,
            MenuActivity::class.java).addFlags(Intent.FLAG_ACTIVITY_NEW_TASK))
        phone.serviceInfo                // connects before the first touch
        SystemClock.sleep(6000)
        val size = targetContext.resources.displayMetrics
        val shot = phone.takeScreenshot()
        width = shot?.width ?: size.widthPixels
        height = shot?.height ?: size.heightPixels
        step("open Auto Race", 5000) { doubleTap() }
        step("skip the opening", 2000) { doubleTap() }
        step("Play", 2000) { doubleTap() }
        step("start", 600) { press(1, .8f, .8f); lift(1) }
        step("right thumb flicks up and holds", 900) {
            press(1, .8f, .8f)
            slide(0f, -.3f, 1)
        }
        step("left thumb flicks left, the right one still holds", 900) {
            press(0, .3f, .6f)
            slide(-.12f, 0f, 0)
            lift(0)
        }
        step("right thumb lifts", 600) { lift(1) }
        step("flick down on the top strip", 2000) {
            press(0, .5f, .03f)
            slide(0f, .25f, 0)
            lift(0)
        }
        step("two-finger flick left closes the list", 2000) {
            press(0, .5f, .5f)
            press(1, .5f, .75f)
            slide(-.15f, 0f, 0, 1)
            lift(1)
            lift(0)
        }
        finish(0, Bundle())
    }
}
