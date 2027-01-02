#!/bin/bash
# Plays as a player does, with the keyboard, and takes pictures. Fails if the
# keyboard does not come back to the menu after a game.
cd "$(dirname "$0")/.."
mkdir -p build/pictures
bad=0
front() { osascript -e 'tell application "System Events" to unix id of (first process whose frontmost is true)'; }
press() { osascript -e "tell application \"System Events\" to key code $1" >/dev/null; sleep "${2:-1}"; }
picture() { screencapture -x "build/pictures/$1.png"; echo "$1: front $(front), ours: $(pgrep -f 'MacOS/LED Games' | tr '\n' ' ')"; }
wants() { if [ "$(front)" = "$2" ]; then echo "ok $1"; else echo "FAILED $1: front $(front), wanted $2"; bad=1; fi; }
newest() { pgrep -nf 'MacOS/LED Games'; }
enter=36 down=125 escape=53 c=8

open "dist/LED Games.app"; sleep 12
menu=$(newest); picture 01-menu; wants "the menu has the keyboard" "$menu"
press $enter 10; picture 02-game; wants "the game has the keyboard" "$(newest)"
press $escape 4; picture 03-back; wants "back from a game" "$menu"

press $enter 9; kill -9 "$(newest)"; sleep 4
picture 04-killed; wants "back from a game that crashed" "$menu"

press $escape 3                          # no problem report, thank you

press $c 1; press $enter 10; table=$(newest); picture 05-table
if [ "$table" = "$menu" ]; then echo "FAILED Card Table did not open"; bad=1; fi
wants "Card Table has the keyboard" "$table"
for step in 1 2 3 4; do                  # a list, a game, Play
    press $enter 6; picture "06-table-enter-$step"
    [ "$(newest)" != "$table" ] && break
done
inside=$(newest)
if [ "$inside" = "$table" ]; then
    echo "FAILED no game opened inside Card Table"; bad=1
else
    sleep 5; picture 07-inside
    wants "a game inside Card Table has the keyboard" "$inside"
    for step in 1 2 3; do
        kill -0 "$inside" 2>/dev/null && press $escape 4
    done
    picture 08-table-back; wants "back at Card Table" "$table"
fi
for step in 1 2 3 4; do
    kill -0 "$table" 2>/dev/null && press $escape 4
done
picture 09-menu-back; wants "back from Card Table" "$menu"
press $escape 4
if kill -0 "$menu" 2>/dev/null; then echo "FAILED the menu did not close"; bad=1
else echo "ok the menu closed"; fi
for file in "$HOME/Library/Application Support/LED Games" "$HOME/LED Games"; do
    [ -d "$file" ] && find "$file" -type f
done
pkill -f 'MacOS/LED Games'
exit $bad
