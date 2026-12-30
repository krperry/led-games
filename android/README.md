# LED Games for Android

All forty-eight LED Games on an Android phone or tablet, played with gestures.
The games speak by themselves. A game controller or a keyboard works too, with
the same buttons and keys as on Windows.

This is a test version, `1.2.0-android.13`. The twenty-seven newest games
and the controllers have not been played on a phone by a person yet.

## Play

Hold the phone sideways, with a thumb on each side.

- **Left side:** move
- **Right side:** act: shoot, punch, start
- **Top strip,** the top centimeter of the screen: ask questions, get
  help, or stop

In every game, **flick down on the top strip** to hear the gestures of that
game and what they do. The game stops while you read. On a keyboard it is F9.

[GESTURES.md](GESTURES.md) lists all the gestures. The app reads the same
page, so the two always agree.

The menu of all games has four lines that Windows does not have:

- **Gestures:** read the gestures of any game
- **Practice the gestures:** make a gesture and hear its name
- **Phone settings:** voice, speech speed, flick length, swapped thumbs,
  vibration
- **Support:** write an email to kperry@blinksoft.com

### Game controllers

Connect a controller by Bluetooth or USB, before the app starts or at any
time. The buttons are those of the Windows version. In a game, press Back for
what to do now, and again for the full help page, where Game controller lists
all the buttons. The controller vibrates if it and the phone can do that.
Controller vibration, in the menu, turns that off for all the games.

The app names buttons after you press one, gestures after you touch the
screen, and keys after you use a keyboard.

### Card Table

It works as on Windows, with one difference: a game cannot be put aside on the
phone. Close it to go back to the table.

### Speech

The app speaks by itself. It starts with the speech engine, voice and speed of
Android's own settings, under Text-to-speech output. In any
menu, flick up or down with three fingers for faster or slower speech, and
left or right for another voice. In a game, start on the top strip. Phone
settings has both too.

Turn TalkBack off to play, because it keeps the gestures for itself. If
TalkBack is on, the app says so when it starts and when you come back to it.
If its shortcut is set up, hold both volume keys for three seconds to turn it
off, and again to turn it on.

## Build it

You need Android Studio or the Android SDK with platform 36, Java 17 or
newer, and [uv](https://docs.astral.sh/uv/). From the main folder of this
repository:

    pwsh -File update.ps1
    uv python install 3.13
    cd android
    ./gradlew assembleDebug

The first command gets the games. The app is then
`app/build/outputs/apk/debug/app-debug.apk`.

`local.properties` tells where the Android SDK is. Android Studio writes it.
By hand it is one line:

    sdk.dir=C\:/Users/you/AppData/Local/Android/Sdk

## Put it on a phone

1. On the phone, open Settings, About phone, and tap Build number seven times.
2. In Settings, System, Developer options, turn on USB debugging.
3. Connect the phone to the computer, and allow the computer on the phone.
4. Run `./gradlew installDebug`

It needs Android 8 or newer, on a 64-bit phone.

## Test it

- `uv run pytest android/tests`, from the main folder, plays the real games
  with a pretend phone. It takes about a minute and a half.
  The phone has Python 3.13, so run them with that too, in an environment
  with pytest, pygame-ce and numpy.
- `python tests/tour.py FOLDER` starts every game on a connected phone or
  emulator, makes some gestures, and saves pictures in FOLDER. It takes about
  seven minutes, and needs the debug version.
- `./gradlew installDebug installDebugAndroidTest`, then the command below,
  plays Auto Race with two fingers. The log shows what it does and hears.

      adb shell am instrument -w \
        com.blinksoft.ledgames.test/com.blinksoft.ledgames.TwoFingers

- `adb logcat -s LEDGames python.stderr` shows what the debug version says,
  and any problems.

## How it works

The games are not changed or copied into this folder. Gradle packs `main.py`,
`menu.py` and everything in `games/`, just as they are, and they run on
Python 3.13 inside the app, by way of
[Chaquopy](https://chaquo.com/chaquopy/). So a fix in a game reaches both
Windows and Android.

pygame does not come ready for this, so a small package takes its place.

- `stage_android.py`: packs the games into one zip
- `app/src/main/python/pygame/`: the parts of pygame that the games use
- `app/src/main/python/accessible_output2/`: speech, for the games
- `app/src/main/python/ledphone/`: what is new for the phone
  - `layouts.py`: which gesture presses which key, for the older games
  - `plays.py`: the same for the newer games, as one table
  - `pads.py`: game controllers. `Pads.kt` sends their buttons, and
    `pygame/joystick.py` shows them to `gamepad.py`, which comes from the pack
  - `table.py`: how Card Table starts its games and hears from them
  - `gestures.py`: tells the gestures apart
  - `words.py`: says "tap with the right thumb" where a game says "press
    Space". Once a key is pressed on a keyboard, the games name keys again.
  - `guide.py` and `reader.py`: read GESTURES.md and the help pages aloud
  - `phone_menu.py`: the menu of all games
  - `runner.py`: starts the menu or a game
- `app/src/main/java/`: the screen, touches, drawing, sound and speech.
  `TouchHelper.kt` passes the touches while TalkBack is on. TalkBack resets
  that after each touch, so the helper keeps asking. To test it, use real
  touches: those of `adb shell input` never go through TalkBack.

### Add a game

For a game with a table of keys in `players.py`, add its lines to `plays.py`,
and run `python android/make_gestures.py` from the main folder. That writes
its part of `GESTURES.md`. For any other game, add its layout to `layouts.py`
and write its part of the page by hand.

The tests stop if something is missing, if a key of the game cannot be
reached, or if the page and the app do not agree. A game that is not ready for
the phone goes into `NOT_YET` in `stage_android.py`.

## Make a release

A release needs a key to sign it. Keep the key safe and out of this
repository: without it nobody can update the app. Put a file
`signing.properties` in this folder, which Git ignores:

    storeFile=C:/path/to/key.jks
    storePassword=...
    keyAlias=...
    keyPassword=...

1. Raise `versionCode` and `versionName` in `app/build.gradle.kts`.
2. Run the tests, then `./gradlew assembleRelease`. The app is then
   `app/build/outputs/apk/release/app-release.apk`. Try it on a phone.
3. Commit and push to `main`.
4. Publish it on GitHub as a pre-release, with a tag that starts with
   `android-v`. So the Windows release stays the latest:

       gh release create android-v1.2.0-android.13 PATH_TO_APK --prerelease

An app signed with the release key cannot replace one from `installDebug`, or
the other way around. Uninstall the old one first.

## License

MIT, like LED Games. The app also contains Python, numpy, OpenBLAS and
Chaquopy under their own licenses.
