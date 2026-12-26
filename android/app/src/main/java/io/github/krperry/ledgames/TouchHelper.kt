package io.github.krperry.ledgames

import android.accessibilityservice.AccessibilityService
import android.content.BroadcastReceiver
import android.content.Context
import android.content.Intent
import android.content.IntentFilter
import android.graphics.Region
import android.os.Binder
import android.os.Build
import android.os.Bundle
import android.os.Handler
import android.os.IBinder
import android.os.Looper
import android.os.SystemClock
import android.util.Log
import android.view.Display
import android.view.WindowManager
import android.view.accessibility.AccessibilityEvent

/** Lets the touches reach LED Games while TalkBack is on.
 *
 *  Only an accessibility service may ask Android for this, and the player
 *  turns it on in Android's settings. It only hears that a touch began or ended,
 *  and cannot read the screen. A window of LED Games tells it when it is in front. If that
 *  window goes away, or its process ends, TalkBack has the touches again. */
class TouchHelper : AccessibilityService() {
    private var window: IBinder? = null
    private val region = Region()
    private val clock = Handler(Looper.getMainLooper())
    private var hurryUntil = 0L
    private val gone = IBinder.DeathRecipient { clock.post { pass(null) } }

    /** TalkBack has a pass-through of its own, for one gesture. There is only
     *  one region, and TalkBack clears it when a touch ends. So it is set
     *  again and again: quickly after a touch, when the next one may come
     *  soon, and slowly when nothing happens. */
    private val again: Runnable = object : Runnable {
        override fun run() {
            clock.removeCallbacks(this)
            if (window == null) return
            set()
            clock.postDelayed(this,
                if (SystemClock.uptimeMillis() < hurryUntil) 10 else 100)
        }
    }

    private fun set() {
        if (Build.VERSION.SDK_INT >= 30)
            setTouchExplorationPassthroughRegion(Display.DEFAULT_DISPLAY, region)
    }

    private val news = object : BroadcastReceiver() {
        override fun onReceive(context: Context, intent: Intent) {
            val sender = intent.extras?.getBinder(WINDOW) ?: return
            if (intent.getBooleanExtra(IN_FRONT, false)) pass(sender)
            // The next window may have spoken first.
            else if (sender == window) pass(null)
        }
    }

    override fun onServiceConnected() {
        val filter = IntentFilter(ACTION)
        if (Build.VERSION.SDK_INT >= 33)
            registerReceiver(news, filter, Context.RECEIVER_NOT_EXPORTED)
        else registerReceiver(news, filter, "$packageName.TOUCH", null)
    }

    private fun pass(sender: IBinder?) {
        if (Build.VERSION.SDK_INT < 30) return
        window?.unlinkToDeath(gone, 0)
        window = null
        region.setEmpty()
        if (sender != null) try {
            sender.linkToDeath(gone, 0)
            window = sender
            val screen = getSystemService(WindowManager::class.java)
                .maximumWindowMetrics.bounds
            // A service may see the screen upright while the game lies on
            // its side, so a square covers both.
            val side = maxOf(screen.width(), screen.height())
            region.set(0, 0, side, side)
        } catch (_: android.os.RemoteException) {}
        set()
        clock.removeCallbacks(again)
        again.run()
        Log.i("LEDGames", "touches pass: ${!region.isEmpty}")
    }

    override fun onUnbind(intent: Intent): Boolean {
        pass(null)
        try { unregisterReceiver(news) } catch (_: IllegalArgumentException) {}
        return false
    }

    /** Only the beginning and end of touches come here. */
    override fun onAccessibilityEvent(event: AccessibilityEvent) {
        hurryUntil = SystemClock.uptimeMillis() + 1000
        again.run()
    }

    override fun onInterrupt() {}

    companion object {
        private const val ACTION = "io.github.krperry.ledgames.WINDOW"
        private const val WINDOW = "window"
        private const val IN_FRONT = "front"

        /** One for each window: it dies together with the process. */
        fun name(): IBinder = Binder()

        fun tell(context: Context, window: IBinder, inFront: Boolean) {
            context.sendBroadcast(Intent(ACTION)
                .setPackage(context.packageName)
                .addFlags(Intent.FLAG_RECEIVER_FOREGROUND)
                .putExtras(Bundle().apply {
                    putBinder(WINDOW, window)
                    putBoolean(IN_FRONT, inFront)
                }))
        }
    }
}
