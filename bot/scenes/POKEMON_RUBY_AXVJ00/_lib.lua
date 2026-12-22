-- 兼容垫片：旧 Ruby 专属/探针场景仍从 bot/scenes/POKEMON_RUBY_AXVJ00/_lib.lua 加载，
-- 实际实现统一在 bot/scenes/pokeRS/_lib.lua。
local root = (os.getenv("BOT_ROOT") or "."):gsub("\\", "/"):gsub("/+$", "")
return dofile(root .. "/scenes/pokeRS/_lib.lua")
