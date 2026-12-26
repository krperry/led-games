package com.blinksoft.ledgames

import android.content.Context
import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Rect
import android.graphics.RectF
import android.os.Build
import android.view.KeyEvent
import android.view.MotionEvent
import android.view.View
import android.view.WindowInsets
import org.json.JSONArray
import kotlin.math.min

/** The whole screen: the game's picture, and touches and keys for it. */
class GameView(context: Context, private val send: (String) -> Unit) :
    View(context) {

    private class Box(val place: RectF, val label: String)

    private val lock = Any()
    // Two pictures, so that one can be drawn while the other is shown.
    private val pictures = arrayOfNulls<Bitmap>(2)
    private var front = 0
    private var boxes = emptyList<Box>()
    private val smooth = Paint(Paint.FILTER_BITMAP_FLAG)
    private val line = Paint(Paint.ANTI_ALIAS_FLAG)
    private val place = RectF()
    private var edgeLeft = 0
    private var edgeRight = 0
    private var told = ""
    private val ignored = HashSet<Int>()

    init {
        isFocusable = true
        isFocusableInTouchMode = true
        keepScreenOn = true
        contentDescription = context.getString(R.string.app_name)
        setBackgroundColor(Color.BLACK)
    }

    // ---- the picture ------------------------------------------------------
    /** Called on the thread of the game. */
    fun show(window: Bitmap) {
        synchronized(lock) {
            val back = 1 - front
            var picture = pictures[back]
            if (picture == null || picture.width != window.width
                || picture.height != window.height) {
                picture = Bitmap.createBitmap(window.width, window.height,
                    Bitmap.Config.ARGB_8888)
                pictures[back] = picture
            }
            Canvas(picture!!).drawBitmap(window, 0f, 0f, null)
            front = back
        }
        postInvalidateOnAnimation()
    }

    fun showKeys(json: String) {
        val list = JSONArray(json)
        val found = List(list.length()) {
            val box = list.getJSONArray(it)
            Box(RectF(box.getDouble(0).toFloat(), box.getDouble(1).toFloat(),
                box.getDouble(2).toFloat(), box.getDouble(3).toFloat()),
                box.getString(4))
        }
        post {
            boxes = found
            keepEdges()
            invalidate()
        }
    }

    override fun onDraw(canvas: Canvas) {
        super.onDraw(canvas)
        val picture = synchronized(lock) { pictures[front] } ?: return
        val scale = min(width.toFloat() / picture.width,
            height.toFloat() / picture.height)
        place.set(0f, 0f, picture.width * scale, picture.height * scale)
        place.offset((width - place.width()) / 2, (height - place.height()) / 2)
        canvas.drawBitmap(picture, null, place, smooth)
        tellScreen(scale)
        boxes.forEach { drawBox(canvas, it) }
    }

    private fun drawBox(canvas: Canvas, box: Box) {
        place.set(box.place.left * width, box.place.top * height,
            box.place.right * width, box.place.bottom * height)
        val key = box.label.isNotEmpty()
        val small = place.height() < height * 0.7f
        if (key && small) {
            place.inset(4f, 4f)
            line.style = Paint.Style.FILL
            line.color = Color.argb(200, 20, 30, 52)
            canvas.drawRoundRect(place, 14f, 14f, line)
        }
        line.style = Paint.Style.STROKE
        line.strokeWidth = 2f
        line.color = Color.argb(if (key && small) 230 else 70, 120, 170, 210)
        canvas.drawRect(place, line)
        if (!key) return
        line.style = Paint.Style.FILL
        line.color = Color.WHITE
        line.textAlign = Paint.Align.CENTER
        line.textSize = min(place.height() * 0.5f, height * 0.09f)
        val wide = line.measureText(box.label)
        if (wide > place.width() * 0.9f)
            line.textSize *= place.width() * 0.9f / wide
        // The parts of a whole game have their name at the lower edge.
        val y = if (small) place.centerY() + line.textSize * 0.35f
            else place.bottom - line.textSize * 0.4f
        canvas.drawText(box.label, place.centerX(), y, line)
    }

    /** Where the picture is, so gestures.py can find a line of a menu. */
    private fun tellScreen(scale: Float) {
        // Some phones are wrong about their dots, so stay near the density.
        val usual = resources.displayMetrics.density * 160 / 25.4f
        val real = resources.displayMetrics.ydpi / 25.4f
        val mm = if (real in usual * 0.7f..usual * 1.4f) real else usual
        val text = "S $width $height $mm ${place.left} ${place.top} $scale"
        if (text != told) {
            told = text
            send(text)
        }
    }

    // ---- touches ----------------------------------------------------------
    override fun onApplyWindowInsets(insets: WindowInsets): WindowInsets {
        if (Build.VERSION.SDK_INT >= 30) {
            val edges = insets.getInsetsIgnoringVisibility(
                WindowInsets.Type.systemGestures())
            edgeLeft = edges.left
            edgeRight = edges.right
            keepEdges()
        }
        return super.onApplyWindowInsets(insets)
    }

    override fun onSizeChanged(w: Int, h: Int, oldW: Int, oldH: Int) {
        super.onSizeChanged(w, h, oldW, oldH)
        keepEdges()
    }

    /** In a game the thumbs also need the edges, where Android has its Back
     *  swipe. Android gives up only the lowest 200 dp of each edge; for the
     *  rest, see back() in gestures.py. Menus have no boxes, and keep Back. */
    private fun keepEdges() {
        if (Build.VERSION.SDK_INT < 30) return
        systemGestureExclusionRects = if (boxes.isEmpty()) emptyList()
            else listOf(Rect(0, 0, edgeLeft, height),
                Rect(width - edgeRight, 0, width, height))
    }

    private fun touch(event: MotionEvent, index: Int, action: Int) {
        val id = event.getPointerId(index)
        val x = event.getX(index)
        if (action == DOWN && boxes.isEmpty()
            && (x < edgeLeft || x > width - edgeRight))
            ignored.add(id)              // Android's own Back swipe
        if (id !in ignored)
            send("T $id $action $x ${event.getY(index)} ${event.eventTime}")
        if (action == UP || action == LOST) ignored.remove(id)
    }

    @Suppress("ClickableViewAccessibility")
    override fun onTouchEvent(event: MotionEvent): Boolean {
        if (event.getToolType(0) == MotionEvent.TOOL_TYPE_MOUSE) {
            when (event.actionMasked) {
                MotionEvent.ACTION_DOWN -> send("M ${event.x} ${event.y} 1")
                MotionEvent.ACTION_UP -> send("M ${event.x} ${event.y} 0")
            }
            return true
        }
        when (event.actionMasked) {
            MotionEvent.ACTION_DOWN, MotionEvent.ACTION_POINTER_DOWN -> {
                if (event.actionMasked == MotionEvent.ACTION_DOWN) {
                    ignored.clear()
                    requestUnbufferedDispatch(event)
                }
                touch(event, event.actionIndex, DOWN)
            }
            MotionEvent.ACTION_MOVE ->
                for (i in 0 until event.pointerCount) touch(event, i, MOVE)
            MotionEvent.ACTION_UP, MotionEvent.ACTION_POINTER_UP -> touch(
                event, event.actionIndex,
                if (Build.VERSION.SDK_INT >= 33 && event.flags
                    and MotionEvent.FLAG_CANCELED != 0) LOST else UP)
            MotionEvent.ACTION_CANCEL ->
                for (i in 0 until event.pointerCount) touch(event, i, LOST)
        }
        return true
    }

    // ---- a real keyboard --------------------------------------------------
    fun key(event: KeyEvent): Boolean {
        when (event.keyCode) {
            KeyEvent.KEYCODE_VOLUME_UP, KeyEvent.KEYCODE_VOLUME_DOWN,
            KeyEvent.KEYCODE_VOLUME_MUTE, KeyEvent.KEYCODE_POWER,
            KeyEvent.KEYCODE_HOME, KeyEvent.KEYCODE_BACK -> return false
        }
        if (event.isSystem) return false
        if (event.repeatCount > 0) return true
        val mods = (if (event.isShiftPressed) 1 else 0) or
            (if (event.isCtrlPressed) 0x40 else 0) or
            (if (event.isAltPressed) 0x100 else 0)
        val down = if (event.action == KeyEvent.ACTION_DOWN) 1 else 0
        send("K ${event.keyCode} $down $mods")
        return true
    }

    private companion object {
        const val DOWN = 0
        const val MOVE = 1
        const val UP = 2
        const val LOST = 3
    }
}
