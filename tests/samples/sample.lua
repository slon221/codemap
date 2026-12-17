local M = {}
-- TODO: cache
function M.new(x)
  return setmetatable({x = x}, M)
end
function M:update(dt)
  self.x = self.x + dt
end
local helper = function(a)
  return a
end
return M
