# Moving trains: brush func_tracktrain + Lua controller (ported from gm_penn_modern)

Date: 2026-12-13. Status: built; see the log entry for test results.

Choice: the same design as gm_penn_modern 0.7.0 (m4bwav/penn-modern-gmod, decisions/2026-12-13-moving-trains.md). Tracks 1, 3 and 5 (the three middle tracks; each has a platform on both sides) carry two trains each: a DD1 electric and three P70-style coaches. Each train is one `func_tracktrain`: the inside of the coaches as brushes (unlit penn/car_* materials inside, nodraw outside), a nodraw block for the DD1, steel trap plates over the platform gap at every doorway, parented `prop_dynamic` skins (pcoach.mdl, pdd1.mdl, no $staticprop, built by tools/penn_models.py with open vestibule doorways) and two `func_door` leaves per doorway on both sides. tools/lua/penn_trains_sv.lua (shipped in the addon) drives arrival, dwell (60-120 s), doors with a doorway sensor, departure and the hand-over of riders to a hidden train on another track.

Track directions: 1 and 5 eastbound (west tunnel to a new tunnel under the waiting room), 3 westbound. In 1910 the station's tracks ran through to the East River tunnels, so opening the east end wall is closer to the real station than the dead end the map had.

Differences from gm_penn_modern: the tracks run along y; the Lua reads each track's axis from its path_track nodes (pnt_<track>_S/P/H) instead of assuming x, so one file serves both directions; doors on both sides; trap plates, because the 1910 platform edge sits 10 ft from the track centre and a 10 ft car leaves a 58 u gap a player could drop through.

Removed: the two static train.mdl props on tracks 1 and 3 (sessions 29-30). train.mdl is still built (unused) so older notes stay valid.

Limits: as in gm_penn_modern, the BSP without the addon's Lua shows the trains standing in the tunnels.
