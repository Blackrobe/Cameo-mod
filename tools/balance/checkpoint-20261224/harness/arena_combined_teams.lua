-- One-owner-per-side mixed composition trial.
-- All units remain HoldFire at full health until the exact team roster is checked.
local cases = CASES
local target_stance = STANCE_TARGET
local function desired_stance(actor_id)
	if type(target_stance) == "table" then
		return target_stance[actor_id] or target_stance.default
	end
	return target_stance
end
local ix, active, left, right, p, q, objective, started, case, failed
local firstA, firstB, lostA, lostB

local function unit_alive(e)
	return not e.actor.IsDead and e.actor.IsInWorld
end

local function state(team)
	local n, hp, hurt = 0, 0, false
	for _, e in ipairs(team) do
		if unit_alive(e) then
			n = n + 1
			hp = hp + e.actor.Health
			if e.actor.Health < e.spec.hp then hurt = true end
		else
			hurt = true
		end
	end
	return n, hp, hurt
end

local function clear()
	local n = 0
	for _, u in ipairs(Map.ActorsInWorld) do
		if u.IsInWorld and not u.IsDead and u.HasProperty("Health") then
			n = n + 1
			u.Stop()
			u.Destroy()
		end
	end
	return n
end

local function fail(message)
	if failed then return end
	failed = true
	active = false
	print("BATCH_FAIL " .. ix .. "," .. message)
	clear()
	p.MarkFailedObjective(objective)
end

local function spawn_team(specs, owner_name, faction, side)
	local owner = Player.GetPlayer(owner_name)
	if not owner or owner.Faction ~= faction then fail("owner faction mismatch " .. owner_name); return nil end
	local units = {}
	for i, spec in ipairs(specs) do
		local facing = spec.facing == "East" and Angle.East or Angle.West
		local u = Actor.Create(spec.id, true, { Owner = owner, Location = CPos.New(spec.x, spec.y), Facing = facing })
		if not u or u.IsDead then fail("spawn failed " .. spec.id); return nil end
		if u.Owner ~= owner or u.Owner.Faction ~= faction then fail("actor owner mismatch " .. spec.id); return nil end
		if not u.HasProperty("Stance") then fail("missing Stance " .. spec.id); return nil end
		if u.Health ~= spec.hp or u.MaxHealth ~= spec.hp then fail("spawn HP mismatch " .. spec.id); return nil end
		local native = u.Stance
		if native ~= "AttackAnything" then fail("native stance mismatch " .. spec.id); return nil end
		u.Stance = "HoldFire"
		units[i] = { actor = u, spec = spec, native = native, last_hp = u.Health, dead_logged = false }
	end
	return units, owner
end

local function log_init(side, team, owner_name, faction)
	for index, e in ipairs(team) do
		local u, s = e.actor, e.spec
		if u.IsDead or not u.IsInWorld or u.Health ~= s.hp or u.MaxHealth ~= s.hp then
			fail("pre-order damage or HP mismatch " .. s.id); return false
		end
		if u.Owner.Faction ~= faction then fail("pre-order owner changed " .. s.id); return false end
		local pos = u.CenterPosition
		if math.floor(pos.X / 1024) ~= s.x or math.floor(pos.Y / 1024) ~= s.y then
			fail("spawn coordinate mismatch " .. s.id); return false
		end
		print("UNIT_INIT " .. ix .. "," .. side .. "," .. index .. "," .. s.id .. "," .. owner_name .. "," ..
			faction .. "," .. s.hp .. "," .. u.Health .. "," .. u.MaxHealth .. "," .. s.x .. "," .. s.y .. "," ..
			s.facing .. "," .. pos.X .. "," .. pos.Y)
		if u.Stance ~= "HoldFire" then fail("staging stance mismatch " .. s.id); return false end
		print("STANCE_NATIVE " .. ix .. "," .. side .. "," .. index .. "," .. s.id .. "," .. e.native)
		local desired = desired_stance(s.id)
		if desired ~= "AttackAnything" and desired ~= "Defend" then
			fail("unsupported target stance " .. tostring(desired) .. " " .. s.id); return false
		end
		u.Stance = desired
		if u.Stance ~= desired then fail("applied stance mismatch " .. s.id); return false end
		print("STANCE_APPLIED " .. ix .. "," .. side .. "," .. index .. "," .. s.id .. "," .. u.Stance)
	end
	return true
end

local function track(side, team, tick)
	for index, e in ipairs(team) do
		local u, s = e.actor, e.spec
		local current = unit_alive(e) and u.Health or 0
		if current < e.last_hp then
			print("UNIT_DAMAGE " .. ix .. "," .. side .. "," .. index .. "," .. s.id .. "," .. tick .. "," ..
				e.last_hp .. "," .. current)
		end
		if current <= 0 and not e.dead_logged then
			e.dead_logged = true
			print("UNIT_DEATH " .. ix .. "," .. side .. "," .. index .. "," .. s.id .. "," .. tick .. "," .. e.last_hp)
		end
		e.last_hp = current
	end
end

local function log_end(side, team, owner_name, spend)
	local groups = {}
	for index, e in ipairs(team) do
		local u, s = e.actor, e.spec
		local alive = unit_alive(e)
		local hp = alive and u.Health or 0
		local maxhp = alive and u.MaxHealth or s.hp
		print("UNIT_END " .. ix .. "," .. side .. "," .. index .. "," .. s.id .. "," ..
			(alive and 1 or 0) .. "," .. hp .. "," .. maxhp .. "," .. s.cost)
		local g = groups[s.id]
		if not g then g = { count = 0, alive = 0, hp = 0, maxhp = 0, spend = 0 }; groups[s.id] = g end
		g.count = g.count + 1
		g.alive = g.alive + (alive and 1 or 0)
		g.hp = g.hp + hp
		g.maxhp = g.maxhp + s.hp
		g.spend = g.spend + s.cost
	end
	for id, g in pairs(groups) do
		print("GROUP_END " .. ix .. "," .. side .. "," .. id .. "," .. g.count .. "," .. g.alive .. "," ..
			g.hp .. "," .. g.maxhp .. "," .. g.spend .. "," .. owner_name)
	end
end

local function begin()
	ix = ix + 1
	if ix > #cases then p.MarkFailedObjective(objective); return end
	case = cases[ix]
	local owner_a = "ArenaA_" .. case.owner_a
	local owner_b = "ArenaB_" .. case.owner_b
	local faction_a, faction_b = case.owner_a, case.owner_b
	local player_a = Player.GetPlayer(owner_a)
	local player_b = Player.GetPlayer(owner_b)
	if not player_a or not player_b or player_a.Faction ~= faction_a or player_b.Faction ~= faction_b then
		fail("owner faction mismatch at " .. ix); return
	end
	print("OWNER_OK " .. ix .. "," .. player_a.Faction .. "," .. player_b.Faction)
	left = spawn_team(case.a, owner_a, faction_a, "A")
	if not left then return end
	right = spawn_team(case.b, owner_b, faction_b, "B")
	if not right then return end
	Trigger.AfterDelay(1, function()
		if failed then return end
		local a, ha = state(left)
		local b, hb = state(right)
		if a ~= #case.a or ha ~= case.hp_a or b ~= #case.b or hb ~= case.hp_b then
			fail("pre-order team strength mismatch at " .. ix); return
		end
		print("BATCH_INIT " .. ix .. "," .. a .. "," .. ha .. "," .. b .. "," .. hb .. ",0,0")
		if not log_init("A", left, owner_a, faction_a) then return end
		if not log_init("B", right, owner_b, faction_b) then return end
		for _, e in ipairs(left) do e.actor.AttackMove(CPos.New(case.b[1].x, 48)) end
		for _, e in ipairs(right) do e.actor.AttackMove(CPos.New(case.a[1].x, 48)) end
		firstA, firstB, lostA, lostB = -1, -1, -1, -1
		started = DateTime.GameTime
		active = true
	end)
end

local function empty(delay)
	local previous, checks, stamp = -1, 0, -1
	local function check()
		local n = clear()
		checks = checks + 1
		if n == 0 and previous == 0 then
			print("BATCH_CLEAN " .. (ix + 1) .. "," .. stamp .. "," .. DateTime.GameTime .. ",0,0")
			begin()
		elseif checks > 50 then
			fail("cleanup failed")
		else
			previous, stamp = n, DateTime.GameTime
			Trigger.AfterDelay(5, check)
		end
	end
	Trigger.AfterDelay(delay, check)
end

WorldLoaded = function()
	p = Player.GetPlayer("Player")
	q = Player.GetPlayer("Opponent")
	objective = p.AddPrimaryObjective("Measure mixed-team combat.")
	ix, active, failed = 0, false, false
	empty(10)
end

Tick = function()
	if not active then return end
	local tick = DateTime.GameTime - started
	track("A", left, tick)
	track("B", right, tick)
	local a, ha, hurtA = state(left)
	local b, hb, hurtB = state(right)
	if hurtA and firstA < 0 then firstA = tick end
	if hurtB and firstB < 0 then firstB = tick end
	if a < #case.a and lostA < 0 then lostA = tick end
	if b < #case.b and lostB < 0 then lostB = tick end
	if a == 0 or b == 0 or tick >= case.cap_ticks then
		local status = tick >= case.cap_ticks and a > 0 and b > 0 and "TIMEOUT" or "END"
		log_end("A", left, "ArenaA_" .. case.owner_a, case.spend_a)
		log_end("B", right, "ArenaB_" .. case.owner_b, case.spend_b)
		print("TRACE_FINAL_STATUS " .. ix .. "," .. status .. "," .. case.cap_ticks .. "," .. tick .. "," .. a .. "," .. b)
		print("BATCH_END " .. ix .. "," .. tick .. "," .. a .. "," .. ha .. "," .. b .. "," .. hb .. "," ..
			firstA .. "," .. firstB .. "," .. lostA .. "," .. lostB)
		active = false
		clear()
		empty(245)
	end
end
