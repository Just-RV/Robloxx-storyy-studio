-- DirectorTemplate.luau — Clone into StarterPlayer.StarterPlayerScripts as a LocalScript per reel.
-- Implements: zero in-Studio UI/captions/music, Magenta(0.8s+1.2s)->Black(0.4s) sync cover,
-- 90-degree vertical camera roll, hideAll() on every shot cut, balanced lighting moods, DONE run=<id>.
-- Before Play capture in Edit mode:
--   1. Set Workspace.StreamingEnabled = false (and use :WaitForChild on nested props parked at Y = -500).
--   2. Set Locked = true on all Workspace.ReelSets parts to prevent accidental drags.
--   3. If coloring R15 limbs directly, call RigKit.applyOutfitColors(model, outfit) on Play start
--      (destroys BodyColors so Humanoid never reverts outfits to skin color).
local Players = game:GetService("Players")
local RunService = game:GetService("RunService")
local StarterGui = game:GetService("StarterGui")
local UserInputService = game:GetService("UserInputService")
local Workspace = game:GetService("Workspace")
local Lighting = game:GetService("Lighting")

local localPlayer = Players.LocalPlayer
pcall(function() StarterGui:SetCoreGuiEnabled(Enum.CoreGuiType.All, false) end)
task.spawn(function()
	for _ = 1, 20 do
		if pcall(function() StarterGui:SetCore("TopbarEnabled", false) end) then break end
		task.wait(0.1)
	end
end)
UserInputService.MouseIconEnabled = false
if localPlayer.Character then pcall(function() localPlayer.Character:Destroy() end) end
localPlayer.CharacterAdded:Connect(function(ch) pcall(function() ch:Destroy() end) end)

local cam = Workspace.CurrentCamera
cam.CameraType = Enum.CameraType.Scriptable

-- Full-screen sync marker (Magenta 1.0s -> Black 0.4s -> Hidden)
local pgui = localPlayer:WaitForChild("PlayerGui")
local oldGui = pgui:FindFirstChild("ReelSyncCover")
if oldGui then oldGui:Destroy() end
local gui = Instance.new("ScreenGui")
gui.Name = "ReelSyncCover"
gui.IgnoreGuiInset = true
gui.DisplayOrder = 1000
gui.ResetOnSpawn = false
local cover = Instance.new("Frame")
cover.Size = UDim2.fromScale(1, 1)
cover.BorderSizePixel = 0
cover.BackgroundColor3 = Color3.fromRGB(255, 0, 255)
cover.Parent = gui
gui.Parent = pgui

local atmo = Lighting:FindFirstChild("Reel_Atmosphere") or Lighting:FindFirstChildOfClass("Atmosphere")
local cc = Lighting:FindFirstChild("Reel_ColorCorrection") or Lighting:FindFirstChildOfClass("ColorCorrectionEffect")

local function setLightMood(mode)
	if mode == "day" then
		Lighting.ClockTime = 14.5
		Lighting.Brightness = 0.90
		Lighting.ExposureCompensation = -0.85
		Lighting.Ambient = Color3.fromRGB(64, 62, 66)
		Lighting.OutdoorAmbient = Color3.fromRGB(82, 80, 86)
		if atmo then atmo.Color = Color3.fromRGB(205, 214, 228) atmo.Decay = Color3.fromRGB(140, 160, 195) atmo.Density = 0.22 atmo.Haze = 0.6 atmo.Glare = 0.15 end
		if cc then cc.TintColor = Color3.new(1, 1, 1) cc.Saturation = 0.12 cc.Contrast = 0.12 cc.Brightness = -0.04 end
	elseif mode == "flashback" then
		Lighting.ClockTime = 15.8
		Lighting.Brightness = 0.80
		Lighting.ExposureCompensation = -0.85
		Lighting.Ambient = Color3.fromRGB(78, 70, 62)
		Lighting.OutdoorAmbient = Color3.fromRGB(92, 82, 72)
		if atmo then atmo.Color = Color3.fromRGB(220, 204, 178) atmo.Density = 0.26 atmo.Haze = 0.6 atmo.Glare = 0.15 end
		if cc then cc.TintColor = Color3.fromRGB(255, 240, 206) cc.Saturation = -0.18 cc.Contrast = 0.08 cc.Brightness = -0.04 end
	elseif mode == "red" then
		Lighting.ClockTime = 14.5
		Lighting.Brightness = 0.72
		Lighting.ExposureCompensation = -0.78
		Lighting.Ambient = Color3.fromRGB(108, 36, 40)
		Lighting.OutdoorAmbient = Color3.fromRGB(96, 38, 42)
		if atmo then atmo.Color = Color3.fromRGB(215, 78, 86) atmo.Density = 0.28 atmo.Haze = 0.6 atmo.Glare = 0.15 end
		if cc then cc.TintColor = Color3.fromRGB(255, 206, 208) cc.Saturation = 0.18 cc.Contrast = 0.14 cc.Brightness = -0.02 end
	elseif mode == "purple" then
		Lighting.ClockTime = 17.3
		Lighting.Brightness = 0.90
		Lighting.ExposureCompensation = -0.72
		Lighting.Ambient = Color3.fromRGB(92, 42, 150)
		Lighting.OutdoorAmbient = Color3.fromRGB(140, 64, 225)
		if atmo then atmo.Color = Color3.fromRGB(205, 90, 255) atmo.Decay = Color3.fromRGB(148, 36, 255) atmo.Density = 0.42 atmo.Haze = 2.8 atmo.Glare = 0.5 end
		if cc then cc.TintColor = Color3.fromRGB(232, 192, 255) cc.Saturation = 0.26 cc.Contrast = 0.14 cc.Brightness = -0.02 end
	end
end

local function setCamVertical(pos, target, fov, dutchDeg)
	local look = target - pos
	local up = Vector3.yAxis
	if look.Magnitude > 0 and math.abs(look.Unit.Y) > 0.985 then up = Vector3.new(0, 0, -1) end
	cam.CFrame = CFrame.lookAt(pos, target, up) * CFrame.Angles(0, 0, math.rad(90 + (dutchDeg or 0)))
	cam.FieldOfView = fov
end

-- Replace SHOTS, DURATION, and per-shot logic using RigKit!
local SHOTS = {
	{ 1, 0.00 },
}
local DURATION = 10.0

local function hideAll()
	-- Park every cast member under ground (Y = -500) and hide badges/props
end

hideAll()
setLightMood("day")
setCamVertical(Vector3.new(0, 5, -5), Vector3.new(0, 4.5, -15), 40, 0)

task.wait(0.8)
task.wait(1.2)
cover.BackgroundColor3 = Color3.new(0, 0, 0)
task.wait(0.4)
cover.Visible = false

local t0 = os.clock()
local lastShot = 0
local donePrinted = false
local runId = tostring(Workspace:GetAttribute("ReelRun") or "manual")

local conn
conn = RunService.RenderStepped:Connect(function()
	local t = os.clock() - t0
	local s = 1
	for i = 1, #SHOTS do
		if t >= SHOTS[i][2] then s = SHOTS[i][1] end
	end
	if s ~= lastShot then
		lastShot = s
		hideAll()
		print(string.format("SHOT %d t=%.3f", s, t))
	end

	-- Per-shot staging goes here (call RigKit.poseRig / setLightMood / setCamVertical)

	if t >= DURATION and not donePrinted then
		donePrinted = true
		print("DONE run=" .. runId)
		task.delay(1.0, function() if conn then conn:Disconnect() end end)
	end
end)
