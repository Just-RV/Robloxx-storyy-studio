-- RigKit.luau — Reusable R15 Blocky spawner, BFS AnimationConstraint poser,
-- FaceControls emotions, and 9:16-safe horizontal overhead badge helper.
-- Verified R15 axes (limbs -Y, facing -Z):
--   Shoulders/Hips: +X forward, -X back, -Z Left OUT, +Z Right OUT
--   Elbows:         +X natural forward bend (0..+115)
--   Knees:          -X natural backward bend (0..-110)
--   Waist/Neck:     +X tilt back / look up, -X lean fwd / look down

local Players = game:GetService("Players")
local RigKit = {}

RigKit.FC_PROPS = {
	"JawDrop", "LeftLowerLipDepressor", "RightLowerLipDepressor",
	"LeftLipCornerPuller", "RightLipCornerPuller",
	"LeftLipStretcher", "RightLipStretcher",
	"LeftInnerBrowRaiser", "RightInnerBrowRaiser",
	"LeftOuterBrowRaiser", "RightOuterBrowRaiser",
	"LeftBrowLowerer", "RightBrowLowerer",
	"LeftEyeClosed", "RightEyeClosed",
	"LeftCheekRaiser", "RightCheekRaiser",
	"LeftDimpler", "RightDimpler",
	"LeftNoseWrinkler", "RightNoseWrinkler",
	"LeftUpperLipRaiser", "RightUpperLipRaiser",
	"Corrugator", "ChinRaiser", "LipPresser", "LipsTogether",
	"Funneler", "Pucker", "MouthLeft", "MouthRight",
	"EyesLookUp", "EyesLookDown", "EyesLookLeft", "EyesLookRight",
}

RigKit.EMOTIONS = {
	neutral  = {},
	smile    = { LeftLipCornerPuller=1.0, RightLipCornerPuller=1.0, LeftCheekRaiser=0.7, RightCheekRaiser=0.7, JawDrop=0.25, LeftInnerBrowRaiser=0.35, RightInnerBrowRaiser=0.35 },
	talking  = { JawDrop=0.65, LeftLowerLipDepressor=0.45, RightLowerLipDepressor=0.45, LeftLipCornerPuller=0.45, RightLipCornerPuller=0.45 },
	smug     = { LeftBrowLowerer=0.8, RightInnerBrowRaiser=0.6, RightOuterBrowRaiser=0.9, RightLipCornerPuller=0.85, LeftLipStretcher=0.3, LeftEyeClosed=0.32, RightEyeClosed=0.1 },
	confused = { LeftBrowLowerer=0.65, RightInnerBrowRaiser=0.95, RightOuterBrowRaiser=0.75, MouthLeft=0.55, Pucker=0.45, JawDrop=0.2, EyesLookUp=0.35 },
	shocked  = { LeftInnerBrowRaiser=1.0, RightInnerBrowRaiser=1.0, LeftOuterBrowRaiser=1.0, RightOuterBrowRaiser=1.0, JawDrop=1.0, LeftLowerLipDepressor=0.8, RightLowerLipDepressor=0.8 },
	angry    = { LeftBrowLowerer=1.0, RightBrowLowerer=1.0, Corrugator=1.0, LeftNoseWrinkler=0.85, RightNoseWrinkler=0.85, JawDrop=0.45, LeftEyeClosed=0.32, RightEyeClosed=0.32 },
	sad      = { LeftInnerBrowRaiser=1.0, RightInnerBrowRaiser=1.0, LeftLowerLipDepressor=0.85, RightLowerLipDepressor=0.85, ChinRaiser=0.85, EyesLookDown=0.7, LeftEyeClosed=0.42, RightEyeClosed=0.42 },
	cringe   = { LeftEyeClosed=1.0, RightEyeClosed=1.0, LeftBrowLowerer=1.0, RightBrowLowerer=1.0, Corrugator=1.0, LeftLipStretcher=0.75, RightLipStretcher=0.75, JawDrop=0.22 },
	cheer    = { JawDrop=0.6, LeftLipCornerPuller=0.9, RightLipCornerPuller=0.9, LeftInnerBrowRaiser=0.4, RightInnerBrowRaiser=0.4 },
	focused  = { LeftLipCornerPuller=0.22, RightLipCornerPuller=0.22, LeftBrowLowerer=0.2, RightBrowLowerer=0.2, LipsTogether=0.4 },
	awe      = { JawDrop=0.55, LeftInnerBrowRaiser=0.8, RightInnerBrowRaiser=0.8, LeftOuterBrowRaiser=0.7, RightOuterBrowRaiser=0.7 },
}

function RigKit.attachOverheadBadge(model, initialText, borderColor, worldOffsetY)
	local head = model:FindFirstChild("Head")
	if not head then return nil end
	local old = head:FindFirstChild("AuraBadge")
	if old then old:Destroy() end
	-- World-stud container + StudsOffsetWorldSpace + Pill.Rotation=0 keeps text
	-- 100% horizontal, crisp, and scaled naturally at every camera distance
	-- after 90 deg camera roll + ffmpeg transpose=2 rotation!
	local bb = Instance.new("BillboardGui")
	bb.Name = "AuraBadge"
	bb.Adornee = head
	bb.Size = UDim2.fromScale(3.8, 3.8)
	bb.StudsOffset = Vector3.zero
	bb.StudsOffsetWorldSpace = Vector3.new(0, worldOffsetY or 2.25, 0)
	bb.AlwaysOnTop = false
	bb.MaxDistance = 95
	bb.Enabled = false
	bb.Parent = head

	local pill = Instance.new("Frame")
	pill.Name = "Pill"
	pill.AnchorPoint = Vector2.new(0.5, 0.5)
	pill.Position = UDim2.fromScale(0.5, 0.5)
	pill.Size = UDim2.fromScale(0.92, 0.28)
	pill.Rotation = 0
	pill.BackgroundColor3 = Color3.fromRGB(14, 16, 24)
	pill.BackgroundTransparency = 0.08
	pill.BorderSizePixel = 0
	pill.Parent = bb

	local corner = Instance.new("UICorner")
	corner.CornerRadius = UDim.new(0.42, 0)
	corner.Parent = pill

	local stroke = Instance.new("UIStroke")
	stroke.Name = "Border"
	stroke.Thickness = 3
	stroke.Color = borderColor or Color3.fromRGB(255, 215, 75)
	stroke.Parent = pill

	local txt = Instance.new("TextLabel")
	txt.Name = "AuraText"
	txt.Size = UDim2.fromScale(0.88, 0.78)
	txt.Position = UDim2.fromScale(0.06, 0.11)
	txt.BackgroundTransparency = 1
	txt.Font = Enum.Font.GothamBlack
	txt.TextScaled = true
	txt.TextColor3 = borderColor or Color3.fromRGB(255, 215, 75)
	txt.Text = initialText or ""
	txt.Parent = pill
	return bb
end

function RigKit.cacheRig(model)
	if not model then return nil end
	local root = model:FindFirstChild("HumanoidRootPart")
	local head = model:FindFirstChild("Head")
	if not root or not head then return nil end
	local raw = {}
	for _, d in ipairs(model:GetDescendants()) do
		if (d:IsA("AnimationConstraint") or d:IsA("RigidConstraint")) and d.Attachment0 and d.Attachment1 then
			local p0, p1 = d.Attachment0.Parent, d.Attachment1.Parent
			if p0 and p1 and p0:IsA("BasePart") and p1:IsA("BasePart") then
				table.insert(raw, { kind = d.ClassName, name = d.Name, joint = d, att0 = d.Attachment0, att1 = d.Attachment1, p0 = p0, p1 = p1 })
			end
		end
	end
	if #raw < 15 then return nil end
	local ordered, vis, q, idx = {}, { [root] = true }, { root }, 1
	while idx <= #q do
		local curr = q[idx]; idx += 1
		for _, j in ipairs(raw) do
			if j.p0 == curr and not vis[j.p1] then
				table.insert(ordered, { pp = j.p0, cp = j.p1, pa = j.att0, ca = j.att1, name = j.name, kind = j.kind, joint = j.joint, fwd = true })
				vis[j.p1] = true; table.insert(q, j.p1)
			elseif j.p1 == curr and not vis[j.p0] then
				table.insert(ordered, { pp = j.p1, cp = j.p0, pa = j.att1, ca = j.att0, name = j.name, kind = j.kind, joint = j.joint, fwd = false })
				vis[j.p0] = true; table.insert(q, j.p0)
			end
		end
	end
	local hum = model:FindFirstChildOfClass("Humanoid")
	local footOff = (root.Size.Y / 2) + (hum and hum.HipHeight or 2.0)
	local bb = head:FindFirstChild("AuraBadge")
	local pill = bb and bb:FindFirstChild("Pill")
	return {
		name = model.Name, model = model, root = root, head = head,
		rHand = model:FindFirstChild("RightHand"),
		lHand = model:FindFirstChild("LeftHand"),
		ordered = ordered, footOff = footOff,
		fc = head:FindFirstChildOfClass("FaceControls"),
		bb = bb,
		border = pill and pill:FindFirstChild("Border"),
		auraTxt = pill and pill:FindFirstChild("AuraText"),
	}
end

function RigKit.poseRig(r, feetPos, lookAtPos, poseDeg, faceName, extraTiltCF, talkPhase)
	if not r then return end
	local pos = Vector3.new(feetPos.X, feetPos.Y + r.footOff, feetPos.Z)
	local tgt = Vector3.new(lookAtPos.X, pos.Y, lookAtPos.Z)
	local base = (tgt - pos).Magnitude > 0.05 and CFrame.lookAt(pos, tgt) or CFrame.new(pos)
	if extraTiltCF then base = base * extraTiltCF end
	r.root.CFrame = base
	for _, step in ipairs(r.ordered) do
		local off = CFrame.identity
		if step.kind == "AnimationConstraint" then
			local v = poseDeg and poseDeg[step.name]
			if v then off = CFrame.Angles(math.rad(v.X), math.rad(v.Y), math.rad(v.Z)) end
			pcall(function() step.joint.Transform = off end)
			if not step.fwd then off = off:Inverse() end
		end
		step.cp.CFrame = step.pp.CFrame * step.pa.CFrame * off * step.ca.CFrame:Inverse()
	end
	if r.fc then
		local f = RigKit.EMOTIONS[faceName or "neutral"] or RigKit.EMOTIONS.neutral
		local jawTalk = talkPhase and (math.max(0, math.sin(talkPhase * 15)) * 0.45) or 0
		for _, fp in ipairs(RigKit.FC_PROPS) do
			local v = f[fp] or 0
			if fp == "JawDrop" then v = math.max(v, jawTalk) end
			pcall(function() r.fc[fp] = v end)
		end
	end
end

function RigKit.setBadge(r, show, text, col)
	if not r or not r.bb then return end
	r.bb.Enabled = show
	if show and text and r.auraTxt then
		r.auraTxt.Text = text
		if col then
			r.auraTxt.TextColor3 = col
			if r.border then r.border.Color = col end
		end
	end
end

function RigKit.applyOutfitColors(model, outfit)
	if not model or not outfit then return end
	-- Destroy BodyColors so Humanoid does not revert direct part colors on Play start
	local bc = model:FindFirstChildOfClass("BodyColors")
	if bc then bc:Destroy() end
	local function setCol(partNames, col)
		if not col then return end
		for _, pn in ipairs(partNames) do
			local p = model:FindFirstChild(pn)
			if p and p:IsA("BasePart") then p.Color = col end
		end
	end
	setCol({ "Head", "LeftHand", "RightHand" }, outfit.skin)
	setCol({ "UpperTorso" }, outfit.shirt)
	setCol({ "LeftUpperArm", "RightUpperArm", "LeftLowerArm", "RightLowerArm" }, outfit.sleeve or outfit.shirt)
	setCol({ "LowerTorso", "LeftUpperLeg", "RightUpperLeg", "LeftLowerLeg", "RightLowerLeg" }, outfit.pants)
	setCol({ "LeftFoot", "RightFoot" }, outfit.shoe)
end

function RigKit.spawnBlockyActor(spec, parent)
	local desc = Instance.new("HumanoidDescription")
	local skin = Color3.fromRGB(spec.skin_rgb[1], spec.skin_rgb[2], spec.skin_rgb[3])
	desc.HeadColor, desc.TorsoColor = skin, skin
	desc.LeftArmColor, desc.RightArmColor = skin, skin
	desc.LeftLegColor, desc.RightLegColor = skin, skin
	desc.Torso, desc.LeftArm, desc.RightArm, desc.LeftLeg, desc.RightLeg = 0, 0, 0, 0, 0
	local sc = spec.scales or {}
	desc.HeightScale, desc.WidthScale, desc.DepthScale, desc.HeadScale = sc.H or 1, sc.W or 1, sc.D or 1, sc.Hd or 1
	desc.Head = spec.head or 0
	desc.Face = 0
	desc.HairAccessory = spec.hair or ""
	desc.FaceAccessory = spec.face_acc or ""
	desc.HatAccessory = spec.hat_acc or ""
	desc.Shirt = spec.shirt or 0
	desc.Pants = spec.pants or 0
	desc.GraphicTShirt = 0
	local model = Players:CreateHumanoidModelFromDescriptionAsync(desc, Enum.HumanoidRigType.R15)
	model.Name = spec.name
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BaseScript") then d:Destroy() end
	end
	for _, d in ipairs(model:GetDescendants()) do
		if d:IsA("BasePart") then d.Anchored = true end
	end
	local hum = model:FindFirstChildOfClass("Humanoid")
	if hum then
		hum.DisplayDistanceType = Enum.HumanoidDisplayDistanceType.None
		hum.HealthDisplayType = Enum.HumanoidHealthDisplayType.AlwaysOff
		hum.DisplayName = ""
	end
	if spec.outfit then RigKit.applyOutfitColors(model, spec.outfit) end
	if spec.model_scale and spec.model_scale ~= 1.0 then model:ScaleTo(spec.model_scale) end
	model.Parent = parent
	return model
end

return RigKit
