-- gm_penn_station moving trains (2026-12-13). Ships in the Workshop addon as lua/autorun/server.
-- Drives the func_tracktrain trains built by tools/build_vmf.py trains(): two per moving track
-- (pnt_<track>_1 and _2). Path per track: S (hidden, entry tunnel) -> P (platform) -> H (hidden,
-- exit tunnel) -> S (teleport node). Each track's axis comes from its path_track nodes, so the same
-- code serves eastbound and westbound tracks. Ported from gm_penn_modern's pm_trains_sv.lua.
-- States:
--   wait   stopped at S, starts when its platform is free and its gap has run out
--   arrive rolling in, braking to a stop at P
--   dwell  doors open for 60-120 s, then close (a blocked door reopens; we close again)
--   depart pulling out; riders are handed to a hidden train on another track once out of sight
--   hold   stopped at H until S is clear of the track's other train
--   wrap   crawling past H, the path teleports the train to S
-- Events go to hook "PennTrainEvent" (name, event, data) for tools/lua/penn_train_test_sv.lua.
if game.GetMap() ~= "gm_penn_station" then return end

local DWELL_MIN = CreateConVar("penn_train_dwell_min", "60", FCVAR_ARCHIVE, "gm_penn_station: shortest dwell (s)")
local DWELL_MAX = CreateConVar("penn_train_dwell_max", "120", FCVAR_ARCHIVE, "gm_penn_station: longest dwell (s)")
local GAP_MIN = CreateConVar("penn_train_gap_min", "15", FCVAR_ARCHIVE, "gm_penn_station: shortest wait in the tunnel (s)")
local GAP_MAX = CreateConVar("penn_train_gap_max", "45", FCVAR_ARCHIVE, "gm_penn_station: longest wait in the tunnel (s)")

-- tools/build_vmf.py: HIDE, CARS, CL/CW/FLOOR/ROOF, DOORX/DOORW, DD1_X (+ 768 u long).
local HIDE = 3000                       -- S and H lie this far inside the tunnels
local FRONT, REAR = 2226, 1456          -- train extent ahead of / behind its origin
local VMAX, ACC, DEC, VMIN = 450, 55, 60, 12
local CARS = { -972, 0, 972 }
local DOORX = { -432, 432 }
local TRACKS = {}                       -- [i] = { S, P, H (vectors), dir, yaw, sP, sH }
local SND_RUMBLE = { "ambient/machines/train_wheels_loop1.wav", "ambient/machines/train_freight_loop1.wav",
                     "ambient/machines/train_idle.wav" }
local SND_CHIME = { "buttons/bell1.wav", "buttons/blip1.wav" }
local function pick(list) for _, s in ipairs(list) do if file.Exists("sound/" .. s, "GAME") then return s end end end
local rumble, chime

local trains = {}
local function event(t, ev, data) hook.Run("PennTrainEvent", t.name, ev, data or {}) end

local function s_of(t) local tr = TRACKS[t.track]; return (t.ent:GetPos() - tr.S):Dot(tr.dir) end
local function speed(t, v)
  v = math.max(0, v)
  if math.abs(v - (t.v or -1)) > 0.5 then t.ent:Fire("SetSpeedReal", tostring(v)) end
  t.v = v
end
local function stop(t) t.ent:Fire("Stop"); t.v = 0 end

-- Train frame: origin at the train's origin on the rail, x forward (direction of travel), y left.
local function toCar(t, p) local l = p - t.ent:GetPos(); l:Rotate(Angle(0, -TRACKS[t.track].yaw, 0)); return l end
local function fromCar(t, l) local w = Vector(l); w:Rotate(Angle(0, TRACKS[t.track].yaw, 0)); return t.ent:GetPos() + w end
local function inCar(l)
  if math.abs(l.y) > 50 or l.z < 40 or l.z > 150 then return false end
  for _, c in ipairs(CARS) do if math.abs(l.x - c) < 470 then return true end end
  return false
end
PENN_TRAINS = { list = trains, toCar = toCar, fromCar = fromCar, inCar = inCar, TRACKS = TRACKS, DOORX = DOORX, CARS = CARS }

local function doors(t, input) for _, d in ipairs(t.doors) do d:Fire(input) end end
local function doorsClosed(t)
  for _, d in ipairs(t.doors) do if d:GetInternalVariable("m_toggle_state") ~= 1 then return false end end
  return true
end

-- Parented func_door leaves pass through players instead of being blocked by them, so the doors
-- have a sensor: nobody may stand in a doorway (door x +-24, the leaf plane |y| 56..60 widened by
-- the 16 u player hull, both sides) while they close.
local function doorwayBusy(t)
  for _, p in ipairs(player.GetAll()) do
    local l = toCar(t, p:GetPos())
    local ay = math.abs(l.y)
    if ay > 38 and ay < 78 and l.z > 20 and l.z < 150 then
      for _, c in ipairs(CARS) do for _, o in ipairs(DOORX) do
        if math.abs(l.x - c - o) < 42 then return true end
      end end
    end
  end
  return false
end

local function riders(t)
  local out = {}
  for _, p in ipairs(player.GetAll()) do
    if p:Alive() and inCar(toCar(t, p:GetPos())) then out[#out + 1] = p end
  end
  return out
end

-- Move players from train a to the same place in train b (train frame), keeping their velocity
-- relative to the car and their view relative to its heading.
local function handOver(a, b, list)
  local dy = TRACKS[b.track].yaw - TRACKS[a.track].yaw
  for _, p in ipairs(list) do
    local l = toCar(a, p:GetPos())
    local vrel = p:GetVelocity() - (a.ent:GetVelocity() or vector_origin)
    vrel:Rotate(Angle(0, dy, 0))
    local ang = p:EyeAngles(); ang.y = ang.y + dy
    p:SetPos(fromCar(b, l)); p:SetEyeAngles(ang)
    p:SetLocalVelocity((b.ent:GetVelocity() or vector_origin) + vrel)
    event(b, "board", { ply = p, from = a.name, offset = l })
  end
end

-- The exit portal sits HIDE before H, the entry portal HIDE after S (along the track).
local function sExit(tr) return tr.sH - HIDE end
local function platformFree(t)
  for _, o in ipairs(trains) do
    if o ~= t and o.track == t.track then
      if o.state == "arrive" or o.state == "dwell" then return false end
      if o.state == "depart" and s_of(o) < sExit(TRACKS[t.track]) + REAR + 50 then return false end
    end
  end
  return true
end
local function startClear(t)
  for _, o in ipairs(trains) do
    if o ~= t and o.track == t.track and (o.state == "wait" or (o.state == "arrive" and s_of(o) < FRONT + REAR + 200)) then return false end
  end
  return true
end

local function setState(t, st)
  t.state, t.since = st, CurTime()
  event(t, st, { pos = t.ent:GetPos() })
end

local function think(t, dt)
  local tr, s = TRACKS[t.track], s_of(t)
  if t.state == "wait" then
    if CurTime() >= t.ready and platformFree(t) then
      setState(t, "arrive")
      if t.snd then t.snd:PlayEx(0.8, 100) end
    end
  elseif t.state == "arrive" then
    local d = tr.sP - s
    if d < 3 then
      stop(t); setState(t, "dwell"); t.err = d
      event(t, "stopped", { err = d })
      if t.snd then t.snd:FadeOut(2) end
      t.phase, t.at = "opening", CurTime() + 1.5
    else
      speed(t, math.Clamp(math.min((t.v or 0) + ACC * dt, math.sqrt(2 * DEC * d)), VMIN, VMAX))
    end
  elseif t.state == "dwell" then
    if t.phase == "opening" and CurTime() >= t.at then
      doors(t, "Open"); t.phase = "open"; t.reclose = 0
      t.dwell = math.Rand(DWELL_MIN:GetFloat(), DWELL_MAX:GetFloat()); t.at = CurTime() + t.dwell
      event(t, "doors_open", { dwell = t.dwell })
    elseif t.phase == "open" and CurTime() >= t.at then
      if chime then t.ent:EmitSound(chime, 80, 100) end
      doors(t, "Close"); t.phase, t.at, t.reclose = "closing", CurTime() + 4, t.reclose or 0
    elseif t.phase == "closing" then
      if doorwayBusy(t) then   -- someone in a doorway: open again, chime and retry in 4 s
        t.reclose = t.reclose + 1; event(t, "door_blocked", { n = t.reclose })
        doors(t, "Open"); t.phase, t.at = "open", CurTime() + 4
      elseif doorsClosed(t) then
        event(t, "doors_closed", { blocked = t.reclose }); t.phase, t.at = "ready", CurTime() + 2
      elseif CurTime() >= t.at then
        doors(t, "Close"); t.at = CurTime() + 4
      end
    elseif t.phase == "ready" and CurTime() >= t.at then
      setState(t, "depart"); t.handed = false
      if t.snd then t.snd:PlayEx(0.8, 100) end
    end
  elseif t.state == "depart" then
    local d = tr.sH - s
    if not t.handed and s > sExit(tr) + REAR + 400 then
      t.handed = true
      local list = riders(t)
      if #list > 0 then
        -- Another track's train still out of sight: one rolling in with its front still 300 u
        -- inside the tunnel, else one waiting with its platform free, else any waiting one, else
        -- one in hold (it wraps round and comes in next).
        local best, rank = nil, 0
        for _, o in ipairs(trains) do
          if o.track ~= t.track then
            local r = 0
            if o.state == "arrive" and s_of(o) + FRONT < HIDE - 300 then r = 4
            elseif o.state == "wait" then r = platformFree(o) and 3 or 2
            elseif o.state == "hold" or o.state == "wrap" then r = 1 end
            if r > rank then best, rank = o, r end
          end
        end
        if best then
          handOver(t, best, list); if best.state == "wait" then best.ready = math.min(best.ready, CurTime() + 3) end
        else
          event(t, "no_handover", { n = #list })   -- they ride round with this train
        end
      end
    end
    if d < 3 then stop(t); setState(t, "hold"); if t.snd then t.snd:Stop() end
    else speed(t, math.Clamp(math.min((t.v or 0) + ACC * dt, math.sqrt(2 * DEC * d)), VMIN, VMAX)) end
  elseif t.state == "hold" then
    if startClear(t) then setState(t, "wrap"); t.last = t.ent:GetPos(); speed(t, 60) end
  elseif t.state == "wrap" then
    local p = t.ent:GetPos()
    if p:Distance(t.last) > 1000 then   -- the path teleported it to S: bring riders along
      stop(t)
      local yaw = TRACKS[t.track].yaw
      for _, pl in ipairs(player.GetAll()) do
        local l = pl:GetPos() - t.last; l:Rotate(Angle(0, -yaw, 0))
        if math.abs(l.y) < 60 and l.x > -REAR and l.x < FRONT and l.z > 0 and l.z < 180 then pl:SetPos(pl:GetPos() + (p - t.last)) end
      end
      setState(t, "wait"); t.ready = CurTime() + math.Rand(GAP_MIN:GetFloat(), GAP_MAX:GetFloat())
    end
    t.last = p
  end
end

local last = 0
local function setup()
  trains = {}
  for k in pairs(TRACKS) do TRACKS[k] = nil end
  rumble, chime = pick(SND_RUMBLE), pick(SND_CHIME)
  local first = 5
  for i = 0, 9 do
    local S, P, H = ents.FindByName("pnt_" .. i .. "_S")[1], ents.FindByName("pnt_" .. i .. "_P")[1], ents.FindByName("pnt_" .. i .. "_H")[1]
    if IsValid(S) and IsValid(P) and IsValid(H) then
      local dir = (H:GetPos() - S:GetPos()):GetNormalized()
      local tr = { S = S:GetPos(), P = P:GetPos(), H = H:GetPos(), dir = dir, yaw = dir:Angle().y }
      tr.sP, tr.sH = (tr.P - tr.S):Dot(dir), (tr.H - tr.S):Dot(dir)
      TRACKS[i] = tr
      for k = 1, 2 do
        local name = "pnt_" .. i .. "_" .. k
        local e = ents.FindByName(name)[1]
        if IsValid(e) then
          local t = { name = name, ent = e, track = i, doors = ents.FindByName(name .. "_door"), v = 0 }
          if rumble then t.snd = CreateSound(e, rumble) end
          trains[#trains + 1] = t
          if k == 1 then   -- staggered first arrivals, 30 s apart per track
            setState(t, "wait"); t.ready = CurTime() + first; first = first + 30
          else
            setState(t, "hold")
          end
        end
      end
    end
  end
  PENN_TRAINS.list = trains
  PENN_TRAINS.sounds = { rumble = rumble, chime = chime }
  print(string.format("[penn_trains] %d trains, rumble %s, chime %s", #trains, tostring(rumble), tostring(chime)))
end
hook.Add("InitPostEntity", "penn_trains", function() timer.Simple(1, setup) end)
hook.Add("PostCleanupMap", "penn_trains", function() timer.Simple(1, setup) end)
hook.Add("Tick", "penn_trains", function()
  local now = CurTime(); local dt = now - last
  if dt < 0.05 then return end
  last = now
  for _, t in ipairs(trains) do if IsValid(t.ent) then think(t, dt) end end
end)
