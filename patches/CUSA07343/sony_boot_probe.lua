-- CUSA07343 / SLES-50306 boot-loader probe. No graphics/code replacements.
apiRequest(0.1)
local emu = getEmuObject()
emu.SetGsTitleFix("clipScissors", "reserved", {alpha=0, frameW=4, psm=0})
local function report(message)
    print("CVX_BOOT_PROBE " .. message)
    if type(io) == "table" and type(io.open) == "function" then
        local ok, f = pcall(io.open, "/data/cvx-graphics/boot-probe.log", "a")
        if ok and f then f:write(message .. "\n"); f:close() end
    end
end
report("loaded probe v1")
local ee = getEEObject()
for _, name in ipairs({"ReadMem16", "ReadMem32", "WriteMem32", "AddHook", "GetGpr", "GetGPR", "SetGpr", "SetGPR"}) do
    report("ee." .. name .. "=" .. type(ee[name]))
end
for _, name in ipairs({"SetDisplayAspectWide", "SetDeinterlace", "AddVsyncHook"}) do
    report("emu." .. name .. "=" .. type(emu[name]))
end
report("eeInsnReplace=" .. type(eeInsnReplace))
local observed = false
if type(ee.AddHook) == "function" then
    ee.AddHook(0x0012B430, 0x0C0B4ABC, function()
        if observed then return end
        observed = true
        report("main frame hook reached")
        if type(ee.ReadMem32) == "function" then
            report(string.format("frame opcode=%08X", ee.ReadMem32(0x0012B430)))
            report(string.format("guest GS word=%08X", ee.ReadMem32(0x0030A390)))
        end
    end)
end
