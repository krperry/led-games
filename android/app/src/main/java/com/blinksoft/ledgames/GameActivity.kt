package com.blinksoft.ledgames

import com.chaquo.python.PyObject

/** One game, in a process of its own. */
open class GameActivity : GameScreen() {
    // Card Table is a game that starts others.
    override val stage: Class<out GameScreen>? = CardActivity::class.java

    override fun play(runner: PyObject, root: String, data: String) =
        runner.callAttr("run_game", host, root, data,
            intent.getStringExtra("folder"),
            intent.getStringExtra("card") ?: "").toInt()

    override fun ended(result: Int) {
        setResult(if (result == 0) RESULT_OK else RESULT_FIRST_USER)
        finish()
    }
}

/** A card game that was started at the Card Table, which waits behind it. */
class CardActivity : GameActivity()
