-- G8 1800 DD: alavanca do retarder Scania (R4100) com freio-motor de escape.
-- Comanda o dispositivo de fabrica "hydrodynamicRetarder" (torque, som e calor vem dele) e o freio de escape
-- do motor (torqueCompressionBrake). Logica de estagios e pedal baseada no mi5_retarder do mi_v2
-- (que por sua vez veio do capsule_retarder de CYCJoseph).
--   alavanca 0..5: 0 = desligado; 1..5 = 20/40/60/80/100 % do retarder; o freio de escape atua em todos.
--   modo automatico: os primeiros 30 % do pedal de freio acionam os estagios 1..5 (o maior entre pedal e alavanca vale).
--   desliga com acelerador, abaixo de 3 km/h, com ABS atuando e em re. A alavanca fica onde foi posta.
-- Instancia chamada "retarderControl", para as acoes de fabrica increase/decreaseRetarderLevel funcionarem.
-- NAO carregar junto com braking/retarderControl nem com compressionBrake: os tres mandam no mesmo hardware.

local M = {}
M.type = "auxiliary"
M.defaultOrder = 1050

local min, max, ceil, abs = math.min, math.max, math.ceil, math.abs

local retarder, engine
local stages, pedalRange, minSpeed, exhaustFromStage = 5, 0.3, 3 / 3.6, 1
local derateStart, derateRange = 100, 12    -- graus C: retarder com forca cheia ate 100, 25 % a 112
local leverStage, stage, autoMode = 0, 0, true
local leverInput, leverTimer = 0, 0
local repeatTime, repeatDelay = 0.3, 0.5   -- segurar: primeiro passo extra apos 0,5 s, depois a cada 0,3 s
local lastCoef, lastExhaust = -1, -1
local aggressionOverride = false

local function showLever()
  guihooks.message("Retarder: " .. (leverStage > 0 and ("estagio " .. leverStage .. "/" .. stages) or "desligado"), 2, "g8_retarder")
end

local function setLever(s)
  s = clamp(s, 0, stages)
  if s ~= leverStage then
    leverStage = s
    showLever()
  end
end

-- acao de segurar (onChange): VALUE 1 ao apertar e 0 ao soltar; segurando, repete
local function retarderInput(v)
  v = v or 0
  if v ~= 0 and (leverInput == 0 or (v > 0) ~= (leverInput > 0)) then
    setLever(leverStage + (v > 0 and 1 or -1))
    leverTimer = repeatTime - repeatDelay
  end
  leverInput = v
end

local function changeRetarderSettingIndex(d) setLever(leverStage + (d or 0)) end
local function setRetarderSettingIndex(i) setLever((i or 1) - 1) end
local function setRetarderStage(s) setLever(s or 0) end
local function setRetarderMode(mode)
  if mode == "off" then setLever(0) elseif mode == "auto" then autoMode = true end
end

local function toggleMode()
  autoMode = not autoMode
  guihooks.message("Retarder: " .. (autoMode and "automatico (pedal de freio + alavanca)" or "manual (so alavanca)"), 3, "g8_retarder")
end

local function updateGFX(dt)
  if not retarder then return end
  local e = electrics.values

  if leverInput ~= 0 then
    leverTimer = leverTimer + dt
    if leverTimer >= repeatTime then
      leverTimer = 0
      setLever(leverStage + (leverInput > 0 and 1 or -1))
    end
  end

  local ws = abs(e.wheelspeed or 0)
  local thr = e.throttle_input or 0
  local brake = e.brake_input or 0
  local reverse = (e.gearIndex or 0) < 0

  local pedal = 0
  if autoMode and brake > 0.02 then
    pedal = clamp(ceil(min(brake, pedalRange) / pedalRange * stages), 1, stages)
  end
  stage = max(leverStage, pedal)

  local absActive = e.absActive
  absActive = absActive == true or (type(absActive) == "number" and absActive > 0)
  if thr > 0.02 or ws < minSpeed or absActive or reverse then
    stage = 0
  end

  -- protecao termica (como o R4100/Intarder reais): o calor do retarder vai para a agua do motor; acima de
  -- 100 graus a forca cai, ate 25 % a 112 graus (20/11/2026)
  local coef = stage / stages * clamp(1 - ((e.watertemp or 0) - derateStart) / derateRange * 0.75, 0.25, 1)
  if coef ~= lastCoef then
    retarder:setRetarderCoef(coef)
    lastCoef = coef
  end

  -- freio de escape: so com a embreagem fechada (como o compressionBrake de fabrica)
  local exhaust = 0
  if engine and stage >= exhaustFromStage and (e.clutchRatio or 1) >= 1 then exhaust = 1 end
  if engine and exhaust ~= lastExhaust then
    engine:setCompressionBrakeCoef(exhaust)
    lastExhaust = exhaust
  end
  -- com o freio de escape ligado o Opticruise reduz mais cedo, para manter a rotacao alta na descida
  if exhaust > 0 then
    controller.mainController.setAggressionOverride(1)
    aggressionOverride = true
  elseif aggressionOverride then
    controller.mainController.setAggressionOverride(nil)
    aggressionOverride = false
  end

  e.retarder = coef
  e.retarder_actual = coef
  e.retarder_isEnabled = stage > 0
  e.retarder_levelIndex = leverStage
  e.retarder_stage = stage
  e.retarder_auto = autoMode and 1 or 0
  e.exhaustBrake = exhaust
  if stage >= 2 then e.brakelights = 1 end
end

local function reset()
  leverStage, stage, leverInput, leverTimer = 0, 0, 0, 0
  lastCoef, lastExhaust = -1, -1
  if aggressionOverride then
    controller.mainController.setAggressionOverride(nil)
    aggressionOverride = false
  end
end

local function init(jbeamData)
  stages = jbeamData.stages or 5
  pedalRange = jbeamData.brakePedalRange or 0.3
  minSpeed = (jbeamData.minSpeed or 3) / 3.6
  exhaustFromStage = jbeamData.exhaustBrakeFromStage or 1
  retarder = powertrain.getDevice(jbeamData.controlledRetarder or "retarder")
  if not retarder or type(retarder.setRetarderCoef) ~= "function" then
    log("E", "g8_retarder.init", "hydrodynamicRetarder 'retarder' nao encontrado; retarder desativado")
    retarder = nil
  end
  engine = powertrain.getDevice(jbeamData.controlledEngine or "mainEngine")
  if engine and type(engine.setCompressionBrakeCoef) ~= "function" then engine = nil end
  autoMode = jbeamData.autoMode ~= false
  reset()
end

M.init = init
M.reset = reset
M.updateGFX = updateGFX
M.retarderInput = retarderInput
M.changeRetarderSettingIndex = changeRetarderSettingIndex
M.setRetarderSettingIndex = setRetarderSettingIndex
M.setRetarderStage = setRetarderStage
M.setRetarderMode = setRetarderMode
M.toggleMode = toggleMode

return M
