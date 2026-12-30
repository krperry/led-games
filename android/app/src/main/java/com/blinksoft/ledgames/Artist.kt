package com.blinksoft.ledgames

import android.graphics.Bitmap
import android.graphics.Canvas
import android.graphics.Color
import android.graphics.Paint
import android.graphics.Path
import android.graphics.PorterDuff
import android.graphics.PorterDuffXfermode
import android.graphics.Rect
import android.graphics.RectF
import android.graphics.Typeface
import java.nio.ByteBuffer
import java.nio.ByteOrder
import java.nio.FloatBuffer
import kotlin.math.ceil

/** Draws what surface.py wrote down. The numbers of the commands are in
 *  phone.py. All of this runs on the thread of the game. */
class Artist(private val show: (Bitmap) -> Unit) {
    private class Sheet(val bitmap: Bitmap, val solid: Boolean) {
        val canvas = Canvas(bitmap)
    }

    private val sheets = HashMap<Int, Sheet>()
    private val fill = Paint(Paint.ANTI_ALIAS_FLAG)
    private val copy = Paint(Paint.FILTER_BITMAP_FLAG)
    private val light = PorterDuffXfermode(PorterDuff.Mode.ADD)
    private val letters = Paint(
        Paint.ANTI_ALIAS_FLAG or Paint.SUBPIXEL_TEXT_FLAG)
    private val path = Path()
    private val box = RectF()
    private val from = Rect()

    @Synchronized
    private fun font(size: Int, bold: Boolean): Paint = letters.apply {
        textSize = size.toFloat()
        typeface = if (bold) Typeface.DEFAULT_BOLD else Typeface.DEFAULT
    }

    @Synchronized
    fun measure(size: Int, bold: Boolean, text: String): Int =
        ceil(font(size, bold).measureText(text)).toInt()

    @Synchronized
    fun lineHeight(size: Int, bold: Boolean): Int =
        font(size, bold).fontMetricsInt.let { it.descent - it.ascent }

    fun draw(bytes: ByteArray, words: String) {
        val list = ByteBuffer.wrap(bytes).order(ByteOrder.nativeOrder())
            .asFloatBuffer()
        val texts = words.split('\u001f')
        while (list.hasRemaining()) step(list, texts)
    }

    private fun FloatBuffer.int() = get().toInt()

    private fun color(list: FloatBuffer, solid: Boolean): Int {
        val red = list.int()
        val green = list.int()
        val blue = list.int()
        val alpha = list.int()
        return Color.argb(if (solid) 255 else alpha, red, green, blue)
    }

    private fun box(list: FloatBuffer): RectF {
        val x = list.get()
        val y = list.get()
        box.set(x, y, x + list.get(), y + list.get())
        return box
    }

    /** Whole shapes if width is 0, or else lines inside of their edge. */
    private fun style(paint: Int, width: Float): Paint = fill.apply {
        color = paint
        style = if (width > 0) Paint.Style.STROKE else Paint.Style.FILL
        strokeWidth = width
    }

    private fun step(list: FloatBuffer, texts: List<String>) {
        val command = list.int()
        if (command == SHOW) {
            sheets[0]?.let { show(it.bitmap) }
            return
        }
        val number = list.int()
        if (command == NEW) {
            val width = list.int().coerceAtLeast(1)
            val height = list.int().coerceAtLeast(1)
            val solid = list.get() == 0f
            val bitmap = Bitmap.createBitmap(width, height,
                Bitmap.Config.ARGB_8888)
            if (solid) bitmap.eraseColor(Color.BLACK)
            sheets.put(number, Sheet(bitmap, solid))
            return
        }
        if (command == FREE) {
            sheets.remove(number)?.bitmap?.recycle()
            return
        }
        val sheet = sheets.getValue(number)
        val canvas = sheet.canvas
        when (command) {
            FILL -> {
                val paint = color(list, sheet.solid)
                box(list)
                canvas.save()
                canvas.clipRect(box)
                canvas.drawColor(paint, PorterDuff.Mode.SRC)
                canvas.restore()
            }
            RECT -> {
                val paint = color(list, sheet.solid)
                box(list)
                val width = list.get()
                val corners = FloatArray(4) { list.get() }
                style(paint, width)
                box.inset(width / 2, width / 2)
                if (corners.all { it == 0f }) canvas.drawRect(box, fill)
                else {
                    path.rewind()
                    path.addRoundRect(box, FloatArray(8) {
                        (corners[it / 2] - width / 2).coerceAtLeast(0f)
                    }, Path.Direction.CW)
                    canvas.drawPath(path, fill)
                }
            }
            CIRCLE -> {
                val paint = color(list, sheet.solid)
                val x = list.get()
                val y = list.get()
                val radius = list.get()
                val width = list.get()
                style(paint, width)
                if (radius > 0) canvas.drawCircle(x, y,
                    (radius - width / 2).coerceAtLeast(0.5f), fill)
            }
            LINE -> {
                val paint = color(list, sheet.solid)
                val x = list.get()
                val y = list.get()
                val toX = list.get()
                val toY = list.get()
                style(paint, list.get().coerceAtLeast(1f))
                canvas.drawLine(x, y, toX, toY, fill)
            }
            POLYGON -> {
                val paint = color(list, sheet.solid)
                val width = list.get()
                val closed = list.get() != 0f
                val count = list.int()
                path.rewind()
                for (i in 0 until count) {
                    val x = list.get()
                    val y = list.get()
                    if (i == 0) path.moveTo(x, y) else path.lineTo(x, y)
                }
                if (closed) path.close()
                canvas.drawPath(path, style(paint, width))
            }
            ELLIPSE -> {
                val paint = color(list, sheet.solid)
                box(list)
                val width = list.get()
                box.inset(width / 2, width / 2)
                canvas.drawOval(box, style(paint, width))
            }
            ARC -> {
                val paint = color(list, sheet.solid)
                box(list)
                val start = Math.toDegrees(list.get().toDouble()).toFloat()
                val stop = Math.toDegrees(list.get().toDouble()).toFloat()
                val width = list.get()
                box.inset(width / 2, width / 2)
                canvas.drawArc(box, -start, start - stop, false,
                    style(paint, width))
            }
            BLIT -> {
                val source = sheets.getValue(list.int()).bitmap
                val x = list.get()
                val y = list.get()
                copy.alpha = list.int()
                copy.xfermode = if (list.get() != 0f) light else null
                val left = list.int()
                val top = list.int()
                val width = list.int()
                val height = list.int()
                from.set(left, top, left + width, top + height)
                box.set(x, y, x + width, y + height)
                canvas.drawBitmap(source, from, box, copy)
                copy.xfermode = null
            }
            SCALED -> {
                val source = sheets.getValue(list.int()).bitmap
                copy.alpha = 255
                canvas.drawBitmap(source, null, box(list), copy)
            }
            TEXT -> {
                val text = texts[list.int()]
                val size = list.int()
                val bold = list.get() != 0f
                val paint = color(list, false)
                synchronized(this) {
                    val font = font(size, bold)
                    font.color = paint
                    canvas.drawText(text, 0f,
                        -font.fontMetricsInt.ascent.toFloat(), font)
                }
            }
            CLIP -> {
                box(list)
                canvas.restoreToCount(1)
                canvas.save()
                canvas.clipRect(box)
            }
            TURNED -> {
                val source = sheets.getValue(list.int()).bitmap
                val angle = list.get()
                val scale = list.get()
                val x = sheet.bitmap.width / 2f
                val y = sheet.bitmap.height / 2f
                copy.alpha = 255
                canvas.save()
                canvas.translate(x, y)
                canvas.rotate(-angle)
                canvas.scale(scale, scale)
                canvas.drawBitmap(source, -source.width / 2f,
                    -source.height / 2f, copy)
                canvas.restore()
            }
            else -> error("unknown drawing command $command")
        }
    }

    private companion object {
        const val NEW = 1
        const val FREE = 2
        const val FILL = 3
        const val RECT = 4
        const val CIRCLE = 5
        const val LINE = 6
        const val POLYGON = 7
        const val ELLIPSE = 8
        const val ARC = 9
        const val BLIT = 10
        const val SCALED = 11
        const val TEXT = 12
        const val CLIP = 13
        const val SHOW = 14
        const val TURNED = 15
    }
}
