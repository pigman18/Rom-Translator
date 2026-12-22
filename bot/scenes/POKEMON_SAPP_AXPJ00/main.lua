-- 兼容垫片：入口统一在 bot/scenes/pokeRS/main.lua。
local root = assert(os.getenv("BOT_ROOT"), "BOT_ROOT missing; use bot/run.py")
dofile(root:gsub("\\", "/"):gsub("/+$", "") .. "/scenes/pokeRS/main.lua")
