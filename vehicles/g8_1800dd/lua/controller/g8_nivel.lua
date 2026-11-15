-- G8 1800 DD: ajoelhar (kneeling) e subir/descer a suspensao a ar.
-- Comanda o nivelamento de fabrica (pneumatics/autoLevelSuspension, instancia "airSuspension") mudando a
-- altura-alvo de cada grupo de bolsas. Mantido a mao; carregado pela parte g8dd_air (gen_jbeam.py).
--   altura de rodagem: variavel $alturaRodagem do menu Tuning (rideOffset, em m, relativo a altura de projeto)
--   subir/descer: muda a altura do onibus inteiro em passos de 20 mm, de minOffset a maxOffset (em relacao ao
--     projeto). Acima de returnSpeed (40 km/h) volta sozinho para a altura de rodagem, como nos sistemas reais.
--   ajoelhar: abaixa so o eixo dianteiro em kneelDrop (70 mm) para o embarque. So parado (< 5 km/h);
--     levanta sozinho quando o onibus passa de 5 km/h.
-- Instancia chamada "nivel": controller.getControllerSafe('nivel').subir() / descer() / ajoelhar()
-- Por que este controlador reaplica o alvo depois de cada reset: no jogo 0.40 o reset() do autoLevelSuspension poe
-- commitNewHeight = 0, que em Lua e verdadeiro, e no passo seguinte ele troca o alvo pelo comprimento atual da
-- bolsa. Sem isso o defaultTargetLength (e a $alturaRodagem) se perdia no spawn: o alvo virava a altura do momento.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 90           -- depois do airSuspension (80)

local abs, min, max = math.abs, math.min, math.max

local GROUPS = {"frontLeft", "frontRight", "rearLeft", "rearRight"}
local FRONT = {frontLeft = true, frontRight = true}

local als
local design = {}             -- comprimento de projeto de cada bolsa de controle (altura 0)
local rideOffset, level = 0, 0
local minOffset, maxOffset, step = -0.04, 0.06, 0.02
local kneelDrop, kneelMin, kneelSpeed, returnSpeed = 0.07, -0.08, 5 / 3.6, 40 / 3.6
local kneeling = false
local pending = 0             -- quadros em que o alvo ainda precisa ser reaplicado (depois de init/reset)

local function mm(x) return string.format("%+d mm", math.floor(x * 1000 + (x >= 0 and 0.5 or -0.5))) end

local function apply()
  if not als then return end
  for _, g in ipairs(GROUPS) do
    if design[g] then
      local off = level
      if kneeling and FRONT[g] then off = max(kneelMin, level - kneelDrop) end
      als.setTargetLength(g, design[g] + off, true)
    end
  end
end

local function show(txt)
  guihooks.message(txt, 3, "g8_nivel")
end

local function speed() return abs(electrics.values.wheelspeed or 0) end

local function subir()
  local n = min(maxOffset, level + step)
  if n == level then show("Suspensao: ja esta no maximo (" .. mm(level) .. ")") return end
  level = n
  apply()
  show("Suspensao: " .. mm(level) .. (abs(level - rideOffset) > 0.001 and " (volta a altura de rodagem acima de 40 km/h)" or ""))
end

local function descer()
  local n = max(minOffset, level - step)
  if n == level then show("Suspensao: ja esta no minimo (" .. mm(level) .. ")") return end
  level = n
  apply()
  show("Suspensao: " .. mm(level) .. (abs(level - rideOffset) > 0.001 and " (volta a altura de rodagem acima de 40 km/h)" or ""))
end

local function ajoelhar()
  if not kneeling and speed() > kneelSpeed then
    show("Ajoelhar: so com o onibus parado")
    return
  end
  kneeling = not kneeling
  apply()
  show(kneeling and "Ajoelhando: frente abaixa para o embarque" or "Levantando a frente")
end

local function updateGFX(dt)
  if not als then return end
  if pending > 0 then
    pending = pending - 1
    apply()
  end
  local v = speed()
  if kneeling and v > kneelSpeed then
    kneeling = false
    apply()
    show("Ajoelhar desligado: o onibus andou")
  end
  if abs(level - rideOffset) > 0.001 and v > returnSpeed then
    level = rideOffset
    apply()
    show("Suspensao: voltou a altura de rodagem (" .. mm(level) .. ")")
  end
end

local function reset()
  kneeling = false
  level = rideOffset
  pending = 3
end

local function init(jbeamData)
  rideOffset = tonumber(jbeamData.rideOffset) or 0
  minOffset = tonumber(jbeamData.minOffset) or minOffset
  maxOffset = tonumber(jbeamData.maxOffset) or maxOffset
  step = tonumber(jbeamData.step) or step
  kneelDrop = tonumber(jbeamData.kneelDrop) or kneelDrop
  kneelMin = tonumber(jbeamData.kneelMin) or kneelMin
  level = rideOffset
  kneeling = false
  pending = 3
end

local function initSecondStage(jbeamData)
  als = controller.getController(jbeamData.levelController or "airSuspension")
  if not als then
    log("E", "g8_nivel", "controlador airSuspension nao encontrado")
    M.updateGFX = nop
    return
  end
  -- comprimento de projeto = defaultTargetLength da tabela do nivelamento (ja com a $alturaRodagem) - rideOffset
  local rows = v.data[jbeamData.levelGroups or "airSuspensionData"] or {}
  for _, r in pairs(rows) do
    local g = r.controlGroupName or r.controlBeamName
    if g and tonumber(r.defaultTargetLength) then design[g] = tonumber(r.defaultTargetLength) - rideOffset end
  end
end

M.init = init
M.initSecondStage = initSecondStage
M.reset = reset
M.updateGFX = updateGFX
M.subir = subir
M.descer = descer
M.ajoelhar = ajoelhar
M.getLevel = function() return level, kneeling end

return M
