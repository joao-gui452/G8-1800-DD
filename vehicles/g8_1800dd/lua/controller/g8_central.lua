-- G8 1800 DD: central multimidia com o mapa (16/11/2026). Mantido a mao.
-- A tela a direita do painel (malha g8dd_central_tela em g8dd_central.dae, gen_central_dae.py) usa o material
-- g8dd_central_tela (gen_materials.py), cuja textura e a pagina HTML '@g8dd_central' (central/central.html).
-- O mapa e o navegador do proprio jogo, como no controlador beamNavigator (ETK 800, Vivace):
--   * o GE manda o mapa do nivel uma vez: extensions.ui_uinavi.requestVehicleDashboardMap -> map.setData;
--   * este controlador manda posicao, rumo e velocidade 15x/s (upd) quando ha alguem sentado no veiculo;
--   * 1x/s pede ao GE a rota do GPS (core_groundMarkers, a linha azul do mapa grande) -> rota().
-- Carregado pela parte g8dd_body (gen_jbeam.py) com o nome "central":
--   controller.getControllerSafe('central').proximaTela()   mapa perto -> mapa longe -> inicio (Alt+G)

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1210

local htmlTexture = require("htmlTexture")
local TEX = "@g8dd_central"
local W, H = 800, 500

local timer, routeTimer, mapTimer = 0, 0, 0
local mapTries = 0
local page, pages = 0, 3
local data = {}

-- codigo do GE que le a rota do GPS do jogador e manda para a pagina deste veiculo
local ROUTE_GE = [[
local v = be:getObjectByID(%d)
if not v then return end
local m, dist = {}, 0
if be:getPlayerVehicleID(0) == %d and extensions.isExtensionLoaded("core_groundMarkers") and core_groundMarkers.endWP then
  local path = core_groundMarkers.routePlanner and core_groundMarkers.routePlanner.path
  if path and #path > 1 then
    local prev = v:getPosition()
    for _, e in ipairs(path) do
      m[#m + 1] = math.floor(e.pos.x * 10 + 0.5) / 10
      m[#m + 1] = math.floor(e.pos.y * 10 + 0.5) / 10
      dist = dist + (e.pos - prev):length()
      prev = e.pos
    end
  end
end
v:queueJSUITexture("%s", "rota(" .. jsonEncode({markers = m, dist = dist}) .. ")")
]]

local function requestMap()
  obj:queueGameEngineLua(string.format("extensions.ui_uinavi.requestVehicleDashboardMap(%q, nil, %d)", TEX, obj:getID()))
end

local function proximaTela()
  page = (page + 1) % pages
end

local function init()
  page = 0
  timer, routeTimer, mapTimer, mapTries = 0, 0, 0, 0
  htmlTexture.create(TEX, "local://local/vehicles/g8_1800dd/central/central.html", W, H, 15, "automatic")
  requestMap()
end

local function updateGFX(dt)
  timer = timer + dt
  routeTimer = routeTimer + dt
  -- o mapa do nivel e pedido de novo 2 vezes (3 s e 10 s), caso a pagina ainda nao estivesse pronta no init
  if mapTries < 2 then
    mapTimer = mapTimer + dt
    if mapTimer > (mapTries == 0 and 3 or 10) then
      mapTries = mapTries + 1
      requestMap()
    end
  end

  local seated = playerInfo.anyPlayerSeated
  if timer < (seated and 1 / 15 or 0.5) then return end
  timer = 0

  local e = electrics.values
  local pos = obj:getPosition()
  data.x, data.y = pos.x, pos.y
  data.rotation = math.deg(obj:getDirection()) + 180
  data.speed = (e.airspeed or 0) * 3.6
  data.ign = e.ignitionLevel or 0
  data.page = page
  local ok, s = pcall(os.date, "%H:%M")
  data.clock = ok and s or "--:--"
  ok, s = pcall(os.date, "%d/%m/%Y")
  data.date = ok and s or ""
  data.temp = (obj.getEnvTemperature and obj:getEnvTemperature() or 293.15) - 273.15
  htmlTexture.call(TEX, "upd", data)

  if routeTimer > 1 and seated then
    routeTimer = 0
    local id = obj:getID()
    obj:queueGameEngineLua(string.format(ROUTE_GE, id, id, TEX))
  end
end

M.init = init
M.reset = nop          -- a pagina e o mapa continuam valendo depois do Ctrl+R
M.updateGFX = updateGFX
M.proximaTela = proximaTela
return M
