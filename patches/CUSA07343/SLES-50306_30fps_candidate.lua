-- EXPERIMENTAL, UNAPPLIED: CUSA07343 01.00 / SLES-50306 only.
-- Candidate boot config. Not a PS Patch System XML or a mid-game cheat.
-- Credits and original words: candidate.json / README.md.
apiRequest(0.1)
assert(type(eeInsnReplace) == "function", "eeInsnReplace unavailable")
assert(type(getEEObject) == "function", "EE API unavailable")
local ee = getEEObject()
local getRegister = ee.GetGpr or ee.GetGPR
local setRegister = ee.SetGpr or ee.SetGPR
assert(type(getRegister) == "function" and type(setRegister) == "function", "GPR API unavailable")
assert(type(ee.ReadMem16) == "function" and type(ee.AddHook) == "function", "clock hook API unavailable")
local emu = getEmuObject()
emu.SetGsTitleFix("clipScissors", "reserved", {alpha = 0, frameW = 4, psm = 0})

eeInsnReplace(0x001002F4, 0x14A40029, 0x10A40029)
eeInsnReplace(0x0010030C, 0x260209FF, 0x260202D0)
eeInsnReplace(0x00100370, 0x26450019, 0x26450023)
eeInsnReplace(0x00100398, 0x64E3027C, 0x64E30134)
eeInsnReplace(0x00132510, 0x3C023F88, 0x3C023F80)
eeInsnReplace(0x00132514, 0x3442F5C3, 0x00000000)
eeInsnReplace(0x00132B5C, 0x3C023F88, 0x3C023F80)
eeInsnReplace(0x00132B60, 0x3442F5C3, 0x00000000)
eeInsnReplace(0x00137224, 0x28632328, 0x28632A30)
eeInsnReplace(0x0013AEA4, 0x2841001A, 0x2841001F)
eeInsnReplace(0x0013CA84, 0x284100FB, 0x2841012D)
eeInsnReplace(0x00294C20, 0x00062080, 0x00062100)
eeInsnReplace(0x00294C24, 0x00863021, 0x00862023)
eeInsnReplace(0x00294C28, 0x00062080, 0x00042040)
eeInsnReplace(0x00294C2C, 0x00C42021, 0x00000000)
eeInsnReplace(0x00294E20, 0x00062080, 0x00062100)
eeInsnReplace(0x00294E24, 0x00863021, 0x00862023)
eeInsnReplace(0x00294E28, 0x00062080, 0x00042040)
eeInsnReplace(0x00294E2C, 0x00C42021, 0x00000000)
eeInsnReplace(0x00296DE4, 0x00062080, 0x00062100)
eeInsnReplace(0x00296DE8, 0x00863021, 0x00862023)
eeInsnReplace(0x00296DEC, 0x00062080, 0x00042040)
eeInsnReplace(0x00296DF0, 0x00C42021, 0x00000000)
eeInsnReplace(0x0029B9B4, 0x00041880, 0x00041900)
eeInsnReplace(0x0029B9B8, 0x00642021, 0x00641823)
eeInsnReplace(0x0029B9BC, 0x00041880, 0x00031840)
eeInsnReplace(0x0029B9C0, 0x00831821, 0x00000000)
eeInsnReplace(0x0029BCFC, 0x24070025, 0x2407002A)
eeInsnReplace(0x0029C618, 0x24020019, 0x2402001E)
eeInsnReplace(0x0029CBD0, 0x24030001, 0x0000182D)
eeInsnReplace(0x002B4A2C, 0x3C023F88, 0x3C023F80)
eeInsnReplace(0x002B4A30, 0x3442F5C3, 0x00000000)
eeInsnReplace(0x002B7994, 0x3C023F88, 0x3C023F80)
eeInsnReplace(0x002B7998, 0x3442F5C3, 0x00000000)
eeInsnReplace(0x002B8298, 0x3C023F88, 0x3C023F80)
eeInsnReplace(0x002B829C, 0x3442F5C3, 0x00000000)
eeInsnReplace(0x002C7A3C, 0x00031080, 0x00031100)
eeInsnReplace(0x002C7A40, 0x00431821, 0x00431023)
eeInsnReplace(0x002C7A44, 0x00031080, 0x00021040)
eeInsnReplace(0x002C7A48, 0x00621021, 0x00000000)
eeInsnReplace(0x002C8328, 0x3C0345EA, 0x3C03460C)
eeInsnReplace(0x002C832C, 0x34636000, 0x3463A000)
eeInsnReplace(0x002C9AE4, 0x3C0242FA, 0x3C024316)
eeInsnReplace(0x002C9D24, 0x3C0242FA, 0x3C024316)
eeInsnReplace(0x002CB690, 0x3C02443B, 0x3C024461)
eeInsnReplace(0x002CB694, 0x34438000, 0x34430000)
eeInsnReplace(0x002D1B44, 0x28630032, 0x2863003C)
eeInsnReplace(0x002D25D0, 0x24050001, 0x0000282D)
eeInsnReplace(0x002D25D4, 0x24060003, 0x24060050)
eeInsnReplace(0x002D25E0, 0x70003E28, 0x00000000)
eeInsnReplace(0x002D2678, 0x3C0A0006, 0x3C0A0002)
eeInsnReplace(0x002D267C, 0x3C01002A, 0x3C010082)
eeInsnReplace(0x002D2680, 0x342CC000, 0x342C3000)
eeInsnReplace(0x002D27CC, 0x3C010114, 0x0C0B49FD)
eeInsnReplace(0x002D27D0, 0x8C2243C8, 0x00000000)
eeInsnReplace(0x002D27FC, 0xAC2243F0, 0x00000000)
eeInsnReplace(0x002F3D60, 0x1043FFFA, 0x1443FFFA)

-- Host Lua state: no guest code cave and no writes to native RX memory.
local timePhase, eventPhase = 0, 0
local function activeMode()
    return ee.ReadMem16(0x0030A392) == 0x50
end
-- 60 vblanks/s -> 50 PAL clock units/s; original ADDIU still runs.
ee.AddHook(0x002E8B44, 0x24630001, function()
    if not activeMode() then timePhase = 0; return end
    timePhase = (timePhase + 1) % 6
    if timePhase == 0 then setRegister(3, getRegister(3) - 1) end
end)
-- 30 logic ticks/s -> 50 countdown units/s; preserve a1/a2 and clamp at zero.
ee.AddHook(0x002D1C2C, 0xACC30000, function()
    if not activeMode() then eventPhase = 0; return end
    eventPhase = (eventPhase + 1) % 6
    local step = (eventPhase == 0 or eventPhase == 5) and 1 or 2
    setRegister(3, math.max(getRegister(5) - step, 0))
end)
