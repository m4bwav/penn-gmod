# Moving trains in Source / GMod

The how-to is in modwright (skills/modwright/references/source-trains.md, merged 2026-12-13) and in m4bwav/penn-modern-gmod ai-docs/solutions/moving-trains-in-source.md. Notes specific to this map:

- Tracks along y: build the train in a train frame (x forward, y left) and map to world with x = tx - d*y, y = oy + d*x (d = +1 eastbound). Brush face normals map the same way: (-d*ny, d*nx, nz).
- Prop yaw for a skin whose SMD +x points forward: studiomdl turns SMD +x into model +y, and yaw t sends that to (-sin t, cos t), so eastbound (+y) is yaw 0 and westbound yaw 180.
- In Lua, get each track's direction from (H - S):GetNormalized() and positions along it with a dot product; then nothing in the controller assumes an axis.
