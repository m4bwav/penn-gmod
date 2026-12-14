# Trains stood still on a local launch (2026-12-13)

Mark launched the locally compiled map and the trains did not move. The trains need tools/lua/penn_trains_sv.lua, which ships only in the Workshop addon; the test scripts copied it into garrysmod/lua/autorun/server and deleted it again when they finished, so a plain local launch had no controller. Fix: compile.sh now installs it next to the BSP, and shots/train/walk no longer delete it.
