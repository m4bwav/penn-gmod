-- Installed by tools/shots.sh for the shot run only: a local FNaF addon prints a centre message while it precaches.
VJ_FNAFSB_CACHED = true
-- Addons (ZBASE, 308 Base, ...) open windows on join; the runs use no UI, so close every frame
-- (from gm_penn_modern's a_pm_nofnaf.lua; a ZBASE window covered the 2026-12-13 train shots).
if CLIENT then
  hook.Add("Think", "penn_close_zbase", function()
    for _, p in ipairs(vgui.GetWorldPanel():GetChildren()) do
      if IsValid(p) and p.GetTitle and p:IsVisible() and p:GetClassName() ~= "CGModBase" then p:Remove() end
    end
  end)
end
