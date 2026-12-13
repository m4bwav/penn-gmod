-- gm_penn_station train test, installed by tools/train.sh only (runs when data/penn_train_go.txt exists).
-- Logs to data/penn_train/result.txt: every stop (error from the mark), doors, dwell, departure; then
-- with player 1: (1) standing on the platform beside a door while it closes is never pushed,
-- (2) standing in a doorway blocks the door, which reopens and closes once they step in,
-- (3) walking and jumping in a moving car keeps them inside it, (4) when the train is out of sight
-- they are handed to a train on the other track at the same place in the car, (5) they arrive in it,
-- (6) they can walk down the aisle through the gangway into the next coach.
if game.GetMap() ~= "gm_penn_station" then return end
if not file.Exists("penn_train_go.txt", "DATA") then return end
file.Delete("penn_train_go.txt")
file.CreateDir("penn_train")
local out, t0 = {}, 0
local function log(fmt, ...) out[#out + 1] = string.format("%6.1f  " .. fmt, CurTime() - t0, ...) end
local function finish()
  file.Write("penn_train/result.txt", table.concat(out, "\n") .. "\n"); file.Write("penn_train/done.txt", "done")
end
local QZ = -240   -- P_TOP in tools/build_vmf.py
local ply, step, walk, watch = nil, 0, nil, nil
local function T(name) for _, t in ipairs(PENN_TRAINS.list) do if t.name == name then return t end end end
local function place(t, l, yaw)
  ply:SetPos(PENN_TRAINS.fromCar(t, l)); ply:SetEyeAngles(Angle(0, PENN_TRAINS.TRACKS[t.track].yaw + (yaw or 0), 0))
  ply:SetLocalVelocity(vector_origin)
end
hook.Add("StartCommand", "penn_train_test", function(p, cmd)
  if p ~= ply then return end
  cmd:ClearButtons(); cmd:ClearMovement()
  if walk and CurTime() < walk then cmd:SetButtons(IN_FORWARD); cmd:SetForwardMove(200) end
  if walk and CurTime() >= walk and CurTime() < walk + 0.2 then cmd:SetButtons(IN_JUMP) end
end)
hook.Add("PennTrainEvent", "penn_train_test", function(name, ev, d)
  local t = T(name); if not t then return end
  if ev == "wait" or ev == "arrive" or ev == "hold" or ev == "wrap" then local p = t.ent:GetPos(); log("%-8s %s at (%.0f, %.0f)", name, ev, p.x, p.y) end
  if ev == "stopped" then
    timer.Simple(1, function()
      local tr = PENN_TRAINS.TRACKS[t.track]; local e = math.abs((t.ent:GetPos() - tr.S):Dot(tr.dir) - tr.sP)
      log("%-8s stopped %.1f u from the mark %s", name, e, e < 8 and "PASS" or "FAIL")
    end)
  elseif ev == "doors_open" then
    log("%-8s doors open, dwell %.0f s", name, d.dwell)
    if step == 0 then   -- (1) on the platform 40 u from the car side, beside a door
      step = 1; watch = t; place(t, Vector(432, -110, 48), 90); watch.p0 = ply:GetPos()
    elseif step == 2 then   -- (2) in the doorway, half in the car
      step = 3; watch = t; place(t, Vector(-432, -58, 48), 90)
    end
  elseif ev == "door_blocked" then
    log("%-8s door blocked, closing again (%d)", name, d.n)
    if step == 3 and t == watch then
      step = 4; timer.Simple(1, function() place(t, Vector(-432, -10, 48), 0) end)
    end
  elseif ev == "doors_closed" then
    log("%-8s doors closed after %d reopenings", name, d.blocked)
    if step == 3 and t == watch then
      local l = PENN_TRAINS.toCar(t, ply:GetPos())
      log("door_block FAIL  doors closed on the player; player now car-frame (%.0f, %.0f, %.0f)", l.x, l.y, l.z)
      step = 4; place(t, Vector(-432, 0, 48), 0)
    end
    if step == 4 and t == watch then log("door_block %s", d.blocked > 0 and "PASS" or "FAIL") end
  elseif ev == "depart" then
    log("%-8s departs", name)
    if step == 1 and t == watch then
      timer.Simple(4, function()
        local p = ply:GetPos(); local moved = (p - watch.p0):Length()
        log("platform_safe %s  moved %.1f u, z %.0f", (moved < 8 and math.abs(p.z - QZ) < 4) and "PASS" or "FAIL", moved, p.z)
        step = 2
      end)
    elseif step == 4 and t == watch then
      step = 5; local x0 = ply:GetPos()
      timer.Simple(5, function()   -- face the closed door (car-frame -y) and walk and jump into it
        ply:SetEyeAngles(Angle(0, PENN_TRAINS.TRACKS[t.track].yaw - 90, 0)); walk = CurTime() + 1.5
      end)
      timer.Simple(9, function()
        local l = PENN_TRAINS.toCar(t, ply:GetPos())
        log("ride_walk %s  in car %s, rode %.0f u, car-frame (%.0f, %.0f, %.0f)",
          PENN_TRAINS.inCar(l) and ply:GetPos():Distance(x0) > 300 and "PASS" or "FAIL",
          tostring(PENN_TRAINS.inCar(l)), ply:GetPos():Distance(x0), l.x, l.y, l.z)
        watch.lb = l
      end)
    end
  elseif ev == "board" and d.ply == ply then
    timer.Simple(0.5, function()
      local l = PENN_TRAINS.toCar(t, ply:GetPos())
      local ok = PENN_TRAINS.inCar(l) and t.track ~= T(d.from).track
      log("handover %s  %s -> %s, car-frame (%.0f, %.0f, %.0f), was (%.0f, %.0f, %.0f)", ok and "PASS" or "FAIL",
        d.from, name, l.x, l.y, l.z, d.offset.x, d.offset.y, d.offset.z)
      step = 6; watch = t
    end)
  elseif ev == "no_handover" then
    log("%-8s no train waiting on the other track for %d riders", name, d.n)
  end
  if ev == "stopped" and step == 6 and t == watch then
    timer.Simple(1.5, function()
      local l = PENN_TRAINS.toCar(t, ply:GetPos())
      log("arrive_with_player %s  car-frame (%.0f, %.0f, %.0f)", PENN_TRAINS.inCar(l) and "PASS" or "FAIL", l.x, l.y, l.z)
      log("sounds: rumble %s, chime %s", tostring(PENN_TRAINS.sounds.rumble), tostring(PENN_TRAINS.sounds.chime))
      -- (6) from the middle coach's vestibule down the aisle through the gangway into the next coach
      place(t, Vector(400, 0, 48), 0); walk = CurTime() + 3
      timer.Simple(4, function()
        local g = PENN_TRAINS.toCar(t, ply:GetPos())
        log("gangway %s  car-frame (%.0f, %.0f, %.0f)", (g.x > 560 and math.abs(g.z - 48) < 4) and "PASS" or "FAIL", g.x, g.y, g.z)
        finish()
      end)
    end)
  end
end)
timer.Simple(8, function()
  ply = Entity(1); t0 = CurTime()
  RunConsoleCommand("penn_train_dwell_min", "10"); RunConsoleCommand("penn_train_dwell_max", "12")
  RunConsoleCommand("penn_train_gap_min", "4"); RunConsoleCommand("penn_train_gap_max", "8")
  if IsValid(ply) then ply:SetPos(Vector(-260, -4500, -230)) end
  log("trains %d", PENN_TRAINS and #PENN_TRAINS.list or -1)
end)
timer.Simple(480, function() log("TIMEOUT FAIL at step %d", step); finish() end)
