-- G8 1800 DD: painel Scania Euro 6 e computador de bordo (15/11/2026). Mantido a mao.
-- A face do painel inteira (mostrador, display central e luzes-espia) e uma textura HTML, '@g8dd_painel',
-- desenhada por vehicles/g8_1800dd/painel/painel.html por cima da imagem instrumental_scania_euro_6.
-- O material g8dd_instrumental_scania_euro_6 usa essa textura (gen_materials.py); as malhas que tapam os buracos
-- do display e das luzes estao em g8dd_painel.dae (gen_painel_dae.py). Os ponteiros sao props (gen_jbeam.py).
-- Carregado pela parte g8dd_body (gen_jbeam.py) com o nome "painel":
--   controller.getControllerSafe('painel').proximaTela()   troca a tela do computador de bordo (Alt+O)
-- Dados: electrics do jogo, tanques (mainTank, mainAirTank), g8_retarder (electrics retarder_*), g8_nivel (getLevel).
-- Agua e oleo: electrics watertemp/oiltemp da termica do motor (ligada em 20/11/2026 na tarefa da termica; antes ficava fixa em 80).
-- Chassi Mercedes-Benz (20/11/2026): a peca g8dd_chassi_mercedes declara a secao "g8dd_painel_cfg" (gen_jbeam.py,
-- CABINE). Com ela, os mesmos dados vao para o cluster Mercedes: painel/painel_mb.html (face, @g8dd_painel_mb) e
-- painel/painel_mb_tela.html (display central, @g8dd_painel_mb_tela); a electric g8dd_chassi_mb = 1 faz o glowMap da
-- peca esconder o cluster Scania. Sem a secao (Scania), nada muda.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1200

local htmlTexture = require("htmlTexture")
local TEX = "@g8dd_painel"
local W, H = 1024, 512            -- a textura original e 2048x1024; metade basta para ler do banco

local abs, max, min = math.abs, math.max, math.min
local timer = 0
local page, pages = 0, 4
local fuelTank, airTank
local lastFuel, fuelRate = nil, 0            -- litros/s, filtrado
local tripFuel, tripTime, tripDist = 0, 0, 0 -- desde o spawn/reset
local lastOdo
local MB = false                             -- chassi Mercedes (g8dd_painel_cfg)
local TEX_MB, TEX_MB_TELA = "@g8dd_painel_mb", "@g8dd_painel_mb_tela"

local function clock()
  local ok, s = pcall(os.date, "%H:%M")
  return ok and s or "--:--"
end

-- pressao media das bolsas de ar de um eixo (bar relativo); electrics do pneumatics/actuators
local function bag(e, axle)
  local l, r = e["airbags_" .. axle .. "Left_pressure_avg"], e["airbags_" .. axle .. "Right_pressure_avg"]
  if not l or not r then return 0 end
  return max(0, (l + r) / 2 - 101325) / 1e5
end

local function proximaTela()
  page = (page + 1) % pages
end

local function resetTrip()
  lastFuel, fuelRate = nil, 0
  tripFuel, tripTime, tripDist = 0, 0, 0
  lastOdo = nil
  timer = 0
end

local function init()
  page = 0
  resetTrip()
  fuelTank = energyStorage.getStorage("mainTank")
  airTank = energyStorage.getStorage("mainAirTank")
  local cfg = v.data.g8dd_painel_cfg
  MB = type(cfg) == "table" and cfg.marca == "mercedes"
  if MB then
    htmlTexture.create(TEX_MB, "local://local/vehicles/g8_1800dd/painel/painel_mb.html", 1024, 1024, 10, "automatic")
    htmlTexture.create(TEX_MB_TELA, "local://local/vehicles/g8_1800dd/painel/painel_mb_tela.html", 256, 384, 10, "automatic")
  else
    htmlTexture.create(TEX, "local://local/vehicles/g8_1800dd/painel/painel.html", W, H, 10, "automatic")
  end
end

local function updateGFX(dt)
  local e = electrics.values
  local ws = abs(e.wheelspeed or 0)
  if MB then e.g8dd_chassi_mb = 1 end        -- glowMap da peca Mercedes: esconde o cluster Scania

  -- consumo: diferenca do volume do tanque, filtrada (~3 s)
  local vol = fuelTank and fuelTank.remainingVolume
  if vol and dt > 0 then
    if lastFuel then
      local used = max(0, lastFuel - vol)
      if used < 1 then                         -- reabastecido ou trocado: ignora
        fuelRate = fuelRate + (used / dt - fuelRate) * min(1, dt / 3)
        tripFuel = tripFuel + used
      end
    end
    lastFuel = vol
  end
  local odo = e.odometer or 0
  if lastOdo then tripDist = tripDist + max(0, odo - lastOdo) end
  lastOdo = odo
  if (e.ignitionLevel or 0) > 0 then tripTime = tripTime + dt end

  timer = timer + dt
  if timer < 0.1 then return end
  timer = 0

  local nivel = controller.getController("nivel")
  local level, kneel = 0, false
  if nivel and nivel.getLevel then level, kneel = nivel.getLevel() end
  local air = airTank and max(0, (airTank.currentPressure or 101325) - 101325) / 1e5 or 0   -- bar relativo
  local envK = obj.getEnvTemperature and obj:getEnvTemperature() or 293.15

  local d = {
    ign = e.ignitionLevel or 0, run = (e.engineRunning or 0) > 0 and 1 or 0,
    speed = ws * 3.6, rpm = e.rpm or 0,
    gear = tostring(e.gear or "N"), gearIndex = e.gearIndex or 0, shifting = e.isShifting and 1 or 0,
    fuel = e.fuel or 0, fuelL = vol or 0, fuelCap = e.fuelCapacity or 600,
    lph = fuelRate * 3600, tripL = tripFuel, tripKm = tripDist / 1000, tripH = tripTime / 3600,
    odo = odo / 1000, trip = (e.trip or 0) / 1000,
    water = e.watertemp or 0, oil = e.oiltemp or 0, load = e.engineLoad or 0,
    air = air, bagF = bag(e, "front"), bagR = bag(e, "rear"), outT = envK - 273.15, clock = clock(),
    sigL = e.signal_L or 0, sigR = e.signal_R or 0, hazard = e.hazard_enabled or 0,
    low = e.lowbeam or 0, high = e.highbeam or 0, park = e.parkingbrake or 0,
    check = (e.checkengine == true or e.checkengine == 1) and 1 or 0,
    ret = e.retarder_stage or 0, retLever = e.retarder_levelIndex or 0, retAuto = e.retarder_auto or 0,
    exhaust = e.exhaustBrake or 0, level = level * 1000, kneel = kneel and 1 or 0,
    abs = (e.absActive == true or (tonumber(e.absActive) or 0) > 0) and 1 or 0, page = page
  }
  if MB then
    htmlTexture.call(TEX_MB, "update", d)
    htmlTexture.call(TEX_MB_TELA, "update", d)
  else
    htmlTexture.call(TEX, "update", d)
  end
end

M.init = init
M.reset = resetTrip
M.updateGFX = updateGFX
M.proximaTela = proximaTela
return M
