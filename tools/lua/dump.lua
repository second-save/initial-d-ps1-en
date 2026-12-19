-- Dump RAM and VRAM on the last frame: emu.py ... --frames N --script tools/lua/dump.lua  -> <out>/ram.bin, <out>/v.vram.bin
L.on_frame(function(f)
  if f == (DUMP_AT or FRAMES - 1) then L.dump_ram("ram.bin"); L.dump_ppu("v") end
end)
