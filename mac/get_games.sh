#!/bin/bash
# Gets the games into games/, each at its commit in mac/games.txt, and gives
# them the shared files of this branch. Six at a time.
set -euo pipefail
cd "$(dirname "$0")/.."

get() {
    set -euo pipefail
    folder=$1 commit=$2
    repo=$(python3 -c "import json, sys; print(next(game['repo'] for game in
json.load(open('games.json')) if game['folder'] == sys.argv[1]))" "$folder")
    git init -q "games/$folder"
    git -C "games/$folder" fetch -q --depth 1 "$repo" "$commit"
    git -C "games/$folder" checkout -q FETCH_HEAD
    # Card Table has games inside, with copies of their own.
    find "games/$folder" -name together.py -not -path '*/tests/*' |
        while read -r file; do
            cp gamepad.py crashlog.py together.py "$(dirname "$file")/"
        done
}
export -f get
# xargs fails if any of them does.
xargs -P 6 -L 1 bash -c 'get "$0" "$1"' < mac/games.txt
wanted=$(wc -l < mac/games.txt) found=$(ls games | wc -l)
echo "$((found)) of $((wanted)) games"
[ "$((found))" = "$((wanted))" ]
python3 mac/fix_games.py
