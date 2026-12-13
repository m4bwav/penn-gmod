#!/bin/sh
# Train test: launch GMod on gm_penn_station with the train controller (penn_trains_sv.lua) and
# tools/lua/penn_train_test_sv.lua, which boards, rides and checks the trains and writes PASS/FAIL lines. Run after compile.sh.
G="${GMOD:-D:/SteamLibrary/steamapps/common/GarrysMod}"
cd "$(dirname "$0")/.."
. tools/gmod_lock.sh; gmod_lock_take   # shared GMod lock, released on exit
D="$G/garrysmod/data"
echo 4000 > "$G/steam_appid.txt"
mkdir -p "$G/garrysmod/lua/autorun/server" "$D"
cp tools/lua/penn_train_test_sv.lua "$G/garrysmod/lua/autorun/server/penn_train_test_sv.lua"
cp tools/lua/penn_trains_sv.lua "$G/garrysmod/lua/autorun/server/penn_trains_sv.lua"
cp tools/lua/a_penn_nofnaf.lua "$G/garrysmod/lua/autorun/a_penn_nofnaf.lua"
rm -rf "$D/penn_train"; echo go > "$D/penn_train_go.txt"
gmod_snapshot
"$G/gmod.exe" -windowed -w 1280 -h 720 -novid -nojoy -condebug +sv_cheats 1 +vj_fnaf_cache 0 +map gm_penn_station &
for n in $(seq 1 ${WAIT:-110}); do [ -f "$D/penn_train/done.txt" ] && break; sleep 5; done
sleep 2
gmod_kill_own
rm -f "$G/garrysmod/lua/autorun/server/penn_trains_sv.lua" "$G/garrysmod/lua/autorun/server/penn_train_test_sv.lua" "$G/garrysmod/lua/autorun/a_penn_nofnaf.lua" "$D/penn_train_go.txt"
cat "$D/penn_train/result.txt" 2>/dev/null || { echo "no train result: see $G/garrysmod/console.log"; exit 1; }
! grep -q FAIL "$D/penn_train/result.txt"
