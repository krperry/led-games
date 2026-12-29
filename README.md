# LED Games

All the LED games in one place. Install it once, choose a game from the menu,
and play. It is made for blind and sighted players alike, and works with JAWS,
NVDA or plain Windows speech.

The games are Auto Race, Backgammon, Baseball, Basketball, Basketball
Advanced, Blackjack, Bowling, Boxing, Brain Baffler, Brick Bounce, Bridge,
Card Table, Checkers, Chess, Codebreaker, Crazy Eights, Cribbage, Darts,
Fencing, Football, Football Advanced, Gin Rummy, Go Fish, Golf, Gravity,
Hearts, Hockey, Karate, Lantern, Maze, Memory Match, Merlin, Peg Jump,
Pinball, Poker, Reversi, Ski Slalom, Soccer, Soccer Advanced, Solitaire, Space
Defense, Spades, Street Fighting, Sub Chase, Tank Battle, Tennis, War and
Wrestling.

Most of them play like old LED handhelds and game computers, and have newer
games too. Card Table, Crazy Eights, Fencing, Hearts, Karate, Lantern,
Solitaire, Spades, Street Fighting, War and Wrestling are new games in the
same style.

The twenty-seven games that came after Lantern are only in the betas so far,
and not yet in the Android app.

## Download

- [The latest release](https://github.com/krperry/led-games/releases/latest)
- [All releases](https://github.com/krperry/led-games/releases), with the betas
  marked "Pre-release". A beta has new games to try before they are finished.
  It installs beside the normal LED Games as "LED Games Beta".
- **Android:** a test version for phones is on the same page. Look for "LED
  Games for Android". The [Android page](android/README.md) tells how to
  play.

## The menu

- **Up and Down Arrow:** choose a game
- **A letter:** jump to the next game that starts with it
- **Enter:** play. The mouse also works.
- **F1:** help
- **Escape:** close the menu

In a game, Escape closes it and brings you back to this menu. Shift+Escape
does what Escape does when the game is installed by itself, such as open its
own menu. F1 is the game's own help.

Card Table is a menu of card games itself, so Escape works there as it does
alone: it goes back one step at a time, and closes the table at the end.

High scores and settings are the same ones that a game uses when it is
installed by itself, so nothing is lost by changing to LED Games.

## Build the Windows installer

    pwsh -File build.ps1

This gets the latest of every game from GitHub, compiles them with the menu
into one program, tests the menu and each game in it, and makes
`dist/LEDGamesSetup-<version>.exe`. It stops if any step fails.

You need Git, PowerShell 7, [uv](https://docs.astral.sh/uv/) and Inno Setup 6.
If Inno Setup is not in `C:\tools\Inno Setup 6`, change the path in
`build.ps1`.

- `pwsh -File update.ps1` only gets the latest games.
- `pwsh -File build.ps1 -NoUpdate` builds with the games you already have.
- `uv run main.py` runs the menu without building, after `update.ps1`.

"The latest" is what is on each game's main branch on GitHub. Push a change to
a game before you build, or it will not be included.

## Build the Android app

You need Git, PowerShell 7, [uv](https://docs.astral.sh/uv/), Java 17 or
newer, and the Android SDK with platform 36. Android Studio has the last two.
From this folder:

    pwsh -File update.ps1
    uv python install 3.13
    cd android
    ./gradlew assembleDebug

`update.ps1` gets the latest games. The app is then
`android/app/build/outputs/apk/debug/app-debug.apk`. If the build does not
find the Android SDK, open the `android` folder in Android Studio once.

With a phone connected and USB debugging on, `./gradlew installDebug` puts the
app on it. The [Android page](android/README.md) has more: how to test, how it
works, and how to sign and publish a release.

## The games are not in this repository

Each game has a repository of its own. `update.ps1` clones them into `games/`,
which Git ignores here. Don't edit the copies in `games/`. Change a game in
its own repository instead.

## Add a game

Add it to `games.json`: its folder, its name in the menu, a few words about
it, and its repository. Then build. `update.ps1` lists any `led-*` repository
of krperry that is not in the menu yet.

A new game can be tried in a beta first: give it `"beta": true`. Only betas
include it. Remove that when the game is ready for everyone.

A game needs `main.py`, `pyproject.toml` and an `assets` folder, and must
accept `--self-test FILE`, like the others. If it uses a library that no other
game does, `stage.py` stops and says how to add it.

## Make a release

1. Set the new version in `menu.py` and `pyproject.toml`.
2. Add a part for it to the top of `CHANGELOG.md`.
3. Commit and push to `main`.
4. Run `pwsh -File release.ps1`.

This runs the tests, builds the installer with the latest games, and publishes
it on GitHub. The notes list the version of every game inside.

A version with a dash, such as `1.2.0-beta.1`, is a beta. It is published as a
pre-release, so the latest normal release stays the latest. The next beta is
`1.2.0-beta.2`, and the finished version is `1.2.0`.

Both kinds include whatever is on each game's main branch. Keep unfinished
changes to a game that is already released on another branch.

## Files

- `games.json`: the games, in the order of the menu
- `main.py`: starts the menu, or a game when given `--game FOLDER`
- `menu.py`: the menu's window, keys and speech
- `update.ps1`: gets the latest games
- `stage.py`: gets the games ready to be packed
- `build.ps1` and `installer.iss`: make the program and its installer
- `make_icon.py`: makes the icon
- `android/`: the Android app
- `tests/`: run with `uv run pytest tests`

All the games share one copy of Python and its libraries, which is why the
installer is small. Each still runs in a process of its own.

## License

LED Games is open source under the [MIT License](LICENSE). It is by Ken Perry.
The installer also contains Python, pygame-ce (LGPL), numpy,
accessible_output2 and other libraries under their own licenses. Their texts
are in the `licenses` folder where it is installed.
