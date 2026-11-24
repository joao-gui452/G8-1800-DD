# LEIA-ME: histórico do G8 1800 DD

Uma seção por mudança, da mais antiga para a mais nova: o que mudou, os números medidos antes e depois e o que ficou pendente. Seções novas entram no fim, antes de "Arquivos do projeto".

## 25/10 a 01/11/2026: conversão do Proton Bus Simulator

Primeira versão, gerada inteira por script a partir do mod *CDO Marcopolo Paradiso G8 1800 DD SCANIA EURO 6*:

- `build_mesh.py` (Blender) converteu o `.3ds` para `g8dd.dae`, dividindo a malha em partes da carroceria, rodas, volante e ponteiros. Também separou as faces pintadas em opacas e vidro tingido pela transparência da pintura.
- `gen_materials.py` gerou 80 materiais e 20 de pintura, e `gen_opacity.py` gerou os mapas de opacidade a partir do alfa dos PNG.
- `gen_jbeam.py` gerou a física: uma gaiola de 14 estações × 8 nós (213 nós no total, massa estimada de 16,7 t, CG a 1,29 m de altura), 3 eixos rígidos com uma mola e um amortecedor por lado (205, 200 e 105 kN/m), motor de 450 cv e 2.350 Nm, câmbio automático de 6 marchas com conversor de torque, diferencial 4,88 e tanque de 600 L.

## 11/11/2026: repositório no GitHub

- O repositório criado no GitHub Desktop estava numa subpasta vazia (`MARCOPOLO-G8-Beamng.Drive-mod/`). Ele passou para a raiz do mod, como no mi_v2.
- Foram criados `README.md`, `CLAUDE.md`, este LEIA-ME, `.gitignore` (deixa de fora o mod original do Proton e `_build/`) e `.gitattributes` (binários sem conversão de fim de linha e **sem LFS**: o `.dae` de 78 MB cabe no limite do GitHub).
- Problemas relatados em 11/11/2026, a corrigir: motor e câmbio diferentes do Scania real, suspensão ruim, vidros com defeito, cabine do motorista inutilizável e estrutura frágil "como papel".

## 12/11/2026: motor, câmbio e retarder do Scania K 450 6x2

O conjunto mecânico passou a seguir o Scania K 450 6x2 Euro 6. Os dados vêm da pesquisa de 12/11/2026 (ficha e gráfico oficiais da Scania), e tudo sai do `gen_jbeam.py`, na seção POWERTRAIN.

- **Motor DC13 164:** 450 cv (331 kW) e 2.350 Nm entre 900 e 1.340 rpm. A curva de 900 a 1.800 rpm é a oficial. Fora dessa faixa os valores são estimados, e a curva cai até 2.300 rpm. Marcha lenta em 600 rpm e corte suave em 2.200 rpm. O turbo agora existe de verdade, com pressão, atraso de enchimento e assobio. O gerador calcula a tabela antes do turbo a partir da curva alvo (`DC13_TORQUE`), descontando o atrito e o ganho do turbo. A curva antiga dava 470 cv a 1.500 rpm.
- **Câmbio Opticruise GRS895R:** 12 marchas (11,32 … 1,00) e duas rés (11,00 e 8,91). Tem embreagem e não tem conversor de torque, por isso o ônibus não anda sozinho parado. No modo **Arcade** ele troca sozinho, com corte de tração de 0,3 a 0,7 s por troca. Antes era um automático ZF de 6 marchas com conversor, que é câmbio de urbano.
- **Diferencial:** 2,92 (R660, sem redução nos cubos). Antes era 4,88.
- **Limitador de 100 km/h** (`topSpeedLimit` 27,8 m/s).
- **Retarder Scania R4100:** 4.100 Nm no cardã, limitado a cerca de 500 kW, com 5 estágios (20 a 100 %). Ele usa o dispositivo `hydrodynamicRetarder` do jogo, que já traz torque, som e aquecimento. Quem comanda é o controlador novo `lua/controller/g8_retarder.lua`, baseado no retarder do mi5. O **freio-motor de escape** (cerca de 960 Nm a 2.400 rpm) liga junto em qualquer estágio, como no Scania. Com ele ligado, o câmbio reduz mais cedo para manter a rotação alta. No modo automático, os primeiros 30 % do pedal de freio também acionam o retarder. O retarder desliga com o acelerador, abaixo de 3 km/h, com o ABS atuando e em ré. A alavanca fica na posição em que foi deixada.
- **Som:** eventos FMOD gravados do I6 de 12,8 L de 2014 (`i6dt_12800cc_stock_2014_01_mn`, o mesmo do percheron), com a EQ do mi5. Em **Tuning → Engine** há dois ajustes: "Volume do motor (DC13)", padrão −3 dB, e "Estouro do diesel (DC13)", padrão −4 dB. O assobio é o do turbo de fábrica, e o câmbio tem o zumbido de caixa manual de caminhão.
- `info_princesa.json`: "Princesa 6x2 Opticruise", câmbio "Automated Manual", 444 hp (450 cv), 2.350 Nm e velocidade máxima de 27,8 m/s.

**Comandos** (teclado, arquivo `inputmaps/keyboard.json`):

| Tecla | O que faz |
|---|---|
| Page Up | Retarder: sobe um estágio. Segurando, continua subindo |
| Page Down | Retarder: desce um estágio. Em 0, desliga |
| Alt+H | Retarder: alterna entre automático (pedal + alavanca) e manual (só alavanca) |

As ações de fábrica *Increase/Decrease Retarder Level* também funcionam e podem ser ligadas ao controle em Opções → Controles.

**Medido no jogo** (smallgrid, `princesa.pc`, vazio, 17,2 t):

| | Antes (ZF 6AT + 4,88) | Depois (Opticruise + 2,92) |
|---|---|---|
| 0–20 / 0–40 km/h | 2,3 s / 5,5 s | 5,3 s / 10,9 s |
| 0–60 / 0–80 km/h | 10,7 s / 20,5 s | 16,8 s / 27,5 s |
| 0–90 km/h | 37,4 s | 44,5 s |
| Rotação a 90 / 100 km/h | ~1.350 / ~1.500 rpm (6ª) | ~1.300 / ~1.450 rpm (12ª, medido 1.420 rpm a 98 km/h) |
| Torque medido em regime (rpm: Nm) | não medido | 1.000–1.300: 2.350 · 1.420: 2.221 · 1.600: 1.919 · 1.800: 1.734 · 1.900: 1.628 (alvo 2.350 / 2.230 / 1.975 / 1.755 / 1.640) |
| Freio-motor + retarder 5, de 87 a 8 km/h | — | 1,35 m/s² de média; o retarder dá 4.100 Nm no cardã entre 58 e 84 km/h e perde força abaixo de 50 km/h |
| Só freio-motor, de 87 a 40 km/h | — | 0,48 m/s² |
| Freio de serviço | 12,0 m a 45 km/h, 6,94 m/s² | 9,0 m a 40 km/h, 6,99 m/s² |
| `parado` | 0 vigas quebradas | 0 vigas quebradas, jitter 0,007 m/s |

- O limitador foi conferido no jogo: o valor 27,8 é carregado e, testado a 60 km/h, segura a velocidade.
- A 900 rpm o torque fica em cerca de 2.170 Nm, porque o turbo ainda está enchendo. Na arrancada, em 1ª, ele dá cerca de 1.000 Nm no primeiro segundo.

**Pendente / não testado:**
- **A velocidade máxima no plano fica em ~94 km/h, em 11ª, e não chega aos 100 km/h do limitador.** A causa não é o motor: em ponto morto, a 80 km/h, o ônibus perde 0,53 m/s². Isso dá cerca de 9 kN de resistência ao rolamento, quando um rodoviário real fica em ~2,5 kN, e acompanha o desvio lateral da `largada` (269 m em 600 m), que é da seção de suspensão e eixos. Quando essa resistência cair, o ônibus deve chegar aos 100 km/h em 12ª, a ~1.450 rpm.
- **O som não foi medido no jogo:** a captura de áudio da instância de teste saiu muda. Ficou sem comparação em dBA com o som antigo. O volume padrão é −3 dB, abaixo do antigo (0 dB), mas os eventos de som são outros.
- **Nível B do Opticruise** (shift logic própria: sair em 2ª ou 3ª quando vazio, pular marchas e usar +/− no automático) não foi feito. No modo Arcade o câmbio sai sempre em 1ª e sobe uma marcha por vez. No modo Realistic vira caixa manual com embreagem automática.
- O raio do pneu continua 0,535 m. Com o 295/80 R22,5 real (0,508 m), a 100 km/h a rotação sobe para ~1.525 rpm.
- ~~A térmica do motor (radiador, ventoinha, aquecimento pelo retarder) continua desligada.~~ Ligada em 20/11/2026 (veja "térmica do motor e motor afogando na água").
- Ideia: usar os sons do PBSR (ar da troca do Opticruise, alavanca, freio de mão) como camadas extras. Esses arquivos são de terceiros e não foram para o repositório. É preciso pedir licença antes.
- Não testei com passageiros (não há config carregada), com gamepad, nem em descida de serra de verdade (só no plano).
## 12/11/2026: vidros e cabine do motorista

**Vidros com "chuva" (pontinhos pretos):** eram duas causas, nenhuma delas textura.
- O modelo do Proton tem cada janela duas vezes (camada externa e interna no mesmo lugar). As duas camadas translúcidas brigavam no z-buffer e o para-brisa ficava pontilhado por fora. O novo `_conversao_scripts/fix_vidros_dae.py` deixa uma camada só nos materiais de vidro (`g8dd_paint_glass`, `g8dd_glass_glass`): 1.550 faces removidas. Como os materiais continuam `doubleSided`, a camada que sobra aparece dos dois lados.
- Por dentro, o pontilhado vinha do reflexo do *dynamic cubemap*, capturado dentro do ônibus. O `gen_materials.py` agora dá aos vidros um cubemap fixo (`global_cubemap_metalblurred`, `dynamicCubemap: false`, metálico 1, rugosidade 0,06, `pixelSpecular`), também nas 10 pinturas (`skin.materials.json`).
- Resultado: o para-brisa, antes pontilhado por fora, ficou com vidro escuro e limpo por fora e quase limpo por dentro.

**Painel de instrumentos branco:** não era branco, era um buraco. O `build_mesh.py` descarta todo objeto `_cockpit_` (luzes-espia), e isso levou junto o `_cockpit_panel_`, o mostrador. Pelo buraco se via o chão. O novo `_conversao_scripts/fix_painel_dae.py` devolve o objeto (673 faces) à malha `g8dd_body_06`, com a textura `instrumental_scania_euro_6` e os UVs do `.3ds`. O material também ficou `doubleSided`.

**Volante e ponteiros sumidos:** as malhas são locais (origem no pivô), e sem `baseTranslationGlobal` o jogo as desenhava na origem do veículo, embaixo do ônibus. O `gen_jbeam.py` agora põe `baseTranslationGlobal` nos três props. O volante aparece na coluna e gira para o lado certo: `multiplier -1`, porque o elétrico `steering` é negativo para a direita (±450°).

**Câmera do motorista:** passou de (0,60; −4,52; 1,72) para (0,61; −4,72; 1,64), mais à frente e mais baixa. Agora o volante e o painel aparecem.

Medido no jogo isolado: `parado` com 0 vigas quebradas, jitter de 0,008 m/s e deslocamento de 0 m; `test_configs` sem erro; nenhum erro de textura no log.

**Pendente:**
- Os ponteiros estão no lugar, mas não deu para vê-los. As malhas do Proton têm 3,6 cm e são escuras, e a calibração de ângulo (velocímetro 7,2°/(m/s) com offset −45, conta-giros 0,0956°/rpm com offset −53,5) não foi conferida na tela.
- O display central e a barra de cima do painel continuam como buracos claros. São outros objetos `_cockpit_`.
- A película das janelas laterais ficou mais clara com uma camada só. Dá para escurecer com `opacityFactor` no vidro da pintura.
- Por dentro ainda aparecem alguns pontinhos fracos no para-brisa.
- Os retrovisores externos não têm malha de espelho no modelo. Ficaram sem imagem (precisariam de malha, material e normais, como no `fix_espelhos.py` do mi_v2).
- A maçaneta branca e a área branca do guia não foram mexidas.

**Depois de rodar o `build_mesh.py` de novo**, rode `fix_vidros_dae.py` e `fix_painel_dae.py` sobre o `g8dd.dae` (o segundo também precisa do `.3ds` do mod original). Os dois podem rodar de novo sem estragar nada.
## 12–13/11/2026: estrutura e suspensão refeitas

A carroceria "de papel" e a suspensão ruim foram refeitas no `gen_jbeam.py` (seções BODY, AXLES e a nova MASS TRIM + AIR SUSPENSION). Dados reais usados: G8 1800 DD sobre Scania K 410/450 6x2 brasileiro, **terceiro eixo rígido e não esterçante**, 295/80 R22.5, suspensão a ar com nivelamento, 17,2 t vazio (eixos 6,0 / 7,2 / 4,0 t) e 21,5 t lotado (7,0 / 9,3 / 5,2 t), esterço de 52° na roda interna.

- **Carroceria:** 26 estações (as 14 originais mantêm os nomes `f/m/r00..13`; as novas são `00a`, `01a`...), espaçamento de 0,3 a 0,7 m. Longarinas em treliça de duas cordas (`f` embaixo, `k` em cima), soleira, parede com 5 fileiras (`k..ll`, `b` peitoril de baixo, `m` cinta/piso superior, `u` peitoril de cima, `r` borda do teto), piso superior (`m` + `n`) amarrado nas duas paredes, teto (`r` + `t`), diagonais em todas as faces, X mais fraco nos vãos de janela, vigas de rigidez (pulam uma estação) e anéis de contraventamento. A massa ficou no chassi (nós de 25–46 kg) e a pele é leve (7–23 kg); os pesos são escalados para dar 17,2 t e 6,0 t no eixo dianteiro. 641 nós (antes 213). Triângulos dos para-lamas não colidem (o pneu passa por eles).
- **Eixos:** 4 barras por eixo (2 inferiores + V superior); dianteiro e tração com as barras à frente, terceiro eixo atrás. Bolsas de ar `|PRESSURED` (1 por lado na frente e no terceiro eixo, 2 por lado na tração), um circuito por lado juntando tração e terceiro eixo (a carga se divide pela área das bolsas), nivelamento `pneumatics/autoLevelSuspension` com altura-alvo fixa = altura de projeto, compressor no motor e reservatório (parte nova `g8dd_air`). Amortecedores `|BOUNDED` com fases lenta/rápida (ζ ≈ 0,3, ~1 Hz), batentes progressivos de 3 estágios + batente rígido, limite de extensão e barras estabilizadoras (torsionbars) nos três eixos.
- **Direção:** caixa com braço Pitman (`torsionHydro`), barra de direção paralela e do mesmo comprimento das barras do eixo (sem esterço por bump/rolagem), cáster 5,5°, Ackermann 6,5°, 52°/45° de esterço com batentes calculados pelo gerador, volante 950°, convergência 0,2° e um ajuste fino da barra (`STEER_TRIM`) medido no jogo. As pontas do eixo dianteiro ganharam nós fora do plano do eixo: sem eles a frenagem torcia o eixo e esterçava as rodas 1,7° para a esquerda.
- **Configuração nova:** `princesa_lotado.pc` (parte `g8dd_carga_cheio`, +4,3 t de passageiros e bagagem). A suspensão volta à altura de projeto com a carga (60/51 psi).

| Teste (princesa.pc, smallgrid) | Antes | Depois |
|---|---|---|
| Parado: vigas quebradas / jitter | 0 / 0,006 m/s | 0 / 0,04 m/s (lotado igual) |
| Carga por eixo F / D / T | 5,74 / 7,45 / 4,00 t | 6,05 / 7,06 / 4,09 t; lotado 7,00 / 9,21 / 5,29 t |
| Reta, raio (pad / direto) a 40 km/h | — | 48 / 53 km |
| Reta, raio (pad / direto) a 50 km/h | 1,1 / 1,5 km | 11 / 16 km (lotado, pad: 55 km) |
| Reta, raio (pad / direto) a 60 km/h | — | 39 / 87 km |
| Largada, desvio lateral em 600 m | −273 m | 4 a 18 m (3 corridas: 17,7; 7,2; 4,1) |
| Troca de faixa 40 km/h, rumo final | −25,1° | −0,7° (lotado −1,3°) |
| Freio a partir de ~45–50 km/h: rumo / dano | 1,9° / 22,2 | −0,1° / 0 (lotado −0,5° / 0) |
| Círculo 25 km/h, volante 0,5 | R 23,9 m | R 19,7 m |
| Esterço total a 10 km/h (nó de referência) | — | R 9,0 m (dir.) / 8,3 m (esq.); diâmetro de giro ≈ 21–22 m |
| Rolagem em curva (transitória) | — | 4,8°/g |
| Desaceleração em ponto morto 80→70 km/h | 0,53 m/s² | 0,13 m/s² |
| Batida a ~22 km/h no "wall" (blocos soltos) | dano 2511, 9 vigas > 1 %, máx 6,2 % | dano 610–1980, 5–9 vigas > 1 % (de 6264), só na quina dianteira de baixo; longarinas ≤ 1,8 %; 0 quebradas |

Verificações: `jbeam_check` 0 erros, `selfcol_check` 0 nós perto de triângulos, `physcheck` 0,727 (vazio e lotado).

Pendente / não testado: só no smallgrid, sem lombadas nem estrada real (falta medir quebra-molas e o assentamento depois de buracos); batida contra outro carro não feita; `STEER_TRIM` e convergência foram medidos a 50 km/h vazio; o nivelamento a ar compensa a rolagem numa curva longa depois de 3 s (como no real), então a rolagem em regime é menor que a transitória.

## 14/11/2026: Opticruise simulado com o câmbio automático do jogo

O usuário reclamou que, no modo **Realista**, o câmbio virava manual. O Opticruise de verdade é automatizado e troca sozinho.

Houve uma primeira tentativa, que foi descartada:
- Uma lógica de troca própria (`shiftLogic-g8_opticruise.lua`), com embreagem, corte de torque e neutro em cada troca de 1,1 a 1,8 s.
- O usuário achou "horrível": demorava demais e não era suave. O 0–60 km/h foi para 26 s.
- O arquivo foi apagado.
- O câmbio de dupla embreagem do jogo (`dctGearbox`) também foi testado e descartado.

Ficou a sugestão do usuário: **usar o automático convencional e simular o automatizado** (`gen_jbeam.py`, parte `g8dd_transmission`).

- **Conversor de torque e caixa automática** (`torqueConverter` e `automaticGearbox`) com as 12 marchas do GRS895R.
  - O conversor é duro e multiplica pouco (`stallTorqueRatio` 1,6), por isso a arrancada é macia, como a embreagem do automatizado patinando.
  - Ele trava já na 1ª a partir de 750 rpm (`torqueConverterLockupMinGear` 1) e depois funciona ligado direto.
- **Trocas** de 0,4 a 0,8 s (`gearChangeTime`, `min/maxGearChangeTime`), com o acelerador a 50% durante a troca (`throttleCoefWhileShifting` 0,5). Imitam o corte de torque do Opticruise, mas sem tranco.
- **Seletor P R N D M**: troca sozinho em D nos modos Arcade e Realista. Em M as marchas são escolhidas uma a uma.
- **Ré:** só a R1 (11,00). O automático do jogo só usa uma ré, então a R2 (8,91) saiu.
- **Creep:** em D, sem acelerar, o ônibus anda devagar, a ~3–4 km/h, por causa do conversor. O Opticruise de verdade também tem esse modo de manobra.

| Medido no smallgrid | Opticruise anterior (Arcade) | Lógica própria (descartada) | Agora |
|---|---|---|---|
| 0–60 km/h, vazio, acelerador no fundo | 16,8 s | 25,9 s | 14,6 s (Realista e Arcade) |
| 0–60 km/h, lotado | — | 29,2 s | 16,6 s |
| 0–60 km/h, acelerador pela metade | — | 39,9 s | 23,2 s |
| Tempo de cada troca | 0,3 a 0,7 s, com neutro | 1,1 a 1,8 s, com neutro | 0,4 a 0,8 s, sem neutro |
| Queda de aceleração na troca, da 4ª à 11ª | — | — | 0 a 0,7 m/s² na maioria das trocas; a aceleração continua positiva |
| Modo Realista | caixa manual | automático | automático |

Também foi conferido no Realista: P, R (anda para trás), N, D, M1, creep em D e parada com freio em M2 sem o motor morrer.

Pendências:
- A medição da queda de aceleração é ruidosa: uma amostra a cada ~0,6 s, pelo MCP.
- Não pula marchas e não sai em 2ª.
- Não foi dirigido com o gamepad nem com o volante de verdade.
- Com 40% de acelerador em ré, o motor chega ao limitador (~2.250 rpm a 14 km/h). Isso já acontecia antes.

## 14/11/2026: interior (para-brisa, volante, ponteiros, câmera) e altura da suspensão

O usuário reclamou: "o interior tá horrível, meio que tremendo, o para-brisa branco e o volante ruim; a suspensão também, deve ter como ajustar a altura".

**Para-brisa branco** (`gen_materials.py`): numa estrada com sol (west_coast_usa), o para-brisa e as janelas, vistos do banco do motorista, ficavam leitosos e cheios de pontinhos pretos. Era o reflexo do céu: os vidros são metálicos e usavam o cubemap `global_cubemap_metalblurred`. Como sobrou uma camada só de vidro (`fix_vidros_dae.py`), com `doubleSided`, esse reflexo aparecia também por dentro. Agora os vidros usam `BlackSkyCubemap`, o mesmo que o citybus de fábrica usa nos vidros internos: sem reflexo do ambiente, o vidro fica só com a película escura da textura. O brilho do sol (`pixelSpecular`) continua. Por fora quase não muda, porque a película já é escura. O `.dae` não foi gerado de novo.

**Volante e ponteiros** (`gen_jbeam.py`, seção dos props):
- O jogo gira a malha local do prop assim: X local → `idX`, Z local → `idY` e Y local → Z × X. O gerador punha o `idY` no plano da face, e não na normal. Por isso o volante ficava inclinado 55° para o lado errado, com o topo virado para o motorista, e os ponteiros saíam para fora do mostrador. Agora o `idY` fica na normal da face, (0, sen t, cos t). O volante ficou a 35° da horizontal, com a frente mais alta, como no script do PBSU (`rotX = -35`), e alinhado com a coluna. A rotação é `z = -1` (`PROP_SPIN`), para que positivo continue sendo horário para o motorista.
- **Giro do volante:** gira no sentido horário com o esterço para a direita (conferido por captura a 47°). Antes ele girava ±950°, ou seja, 1.900° de batente a batente. O multiplicador do prop passou para −0,5, e ele agora gira ±475°, 950° de batente a batente, como o real. O `steeringWheelLock` do esterço continua 950: o jogo usa esse valor também para a velocidade do esterço no gamepad e no teclado (fator 450/lock). Com 475 o gamepad ficava duas vezes mais rápido, e a reta com `--filtro pad` piorou. O citybus e o semi de fábrica usam 900.
- **Ponteiros:** agora aparecem. A calibração estava 26° atrasada, porque a ponta da malha do PBSU não aponta para a esquerda, e sim 26 a 28° abaixo dela. O velocímetro mostrava 40 com o ônibus a 50 km/h. Os offsets passaram de −45/−53,5 para −17,2/−27,2. Conferido no jogo: 580 rpm parado em cima do 5 e 0 km/h no zero.

**Câmera "tremendo":** medi a pose da câmera do motorista quadro a quadro (30 qps), com um gravador no jogo de teste. O resultado: a câmera em si não treme.

| Câmera do motorista | giro (rms, sem a parte abaixo de 2 Hz) | aceleração (rms, idem) |
|---|---|---|
| smallgrid, parado em marcha lenta | 0,003 °/s | 0,004 m/s² |
| smallgrid, 50 km/h | 0,016 °/s | 0,010 m/s² |
| west_coast_usa, IA a 50 km/h, antes | 0,35 °/s | 0,43 m/s² |
| west_coast_usa, IA a 50 km/h, depois | 0,32 °/s | 0,42 m/s² |

- Em relação à carroceria, a câmera se desloca menos de 0,4 mm entre 5 e 15 Hz, a 50 e a 80 km/h. O balanço lento (0,3 a 2 Hz) é de cerca de 1 mm de lado nas curvas. A carroceria inteira vibra 0,3 a 0,45 m/s² entre 5 e 15 Hz, o que dá menos de 0,3 mm de amplitude e não se vê.
- Na mesma estrada, a arfagem e a rolagem do G8 ficaram parecidas com as do citybus de fábrica: arfagem 0,10°/0,08° rms (0,1–0,7 Hz / 0,7–2 Hz), contra 0,09°/0,06° do citybus; rolagem 0,18°/0,04°, contra 0,30°/0,03°.
- A tremedeira que se via era dos vidros: os pontinhos pretos do reflexo cintilavam com o movimento, em cima de um vidro branco. Isso saiu junto com o reflexo. Não mexi na física da câmera: as vigas dela (900/200, nó de 2 kg) são as mesmas da câmera antiga do citybus.

**Suspensão: altura, amortecedores, barras e ajoelhar** (parte `g8dd_air`; `gen_jbeam.py` e o novo `lua/controller/g8_nivel.lua`, mantido à mão):
- **Tuning → Suspension** ganhou três variáveis:
  - *Altura de rodagem* (`$alturaRodagem`), de −40 a +60 mm, em passos de 5 mm: muda a altura-alvo do nivelamento. Os batentes continuam presos ao eixo. Em +60 sobram 40 mm de curso de extensão, e em −40 a bolsa fica 10 mm acima do primeiro batente.
  - *Amortecedores* (`$amortecimento`), de 0,6 a 1,6: multiplica os quatro coeficientes dos amortecedores.
  - *Barras estabilizadoras* (`$barraEstab`), de 0,5 a 1,5.
- **Teclas novas** (`inputmaps/keyboard.json` e `g8_1800dd.interaction.json`; as ações estão liberadas no `actionsEnabled` da parte `g8dd_air`):

| Tecla | O que faz |
|---|---|
| Alt+I | Suspensão: sobe 20 mm, até +60 mm |
| Alt+M | Suspensão: desce 20 mm, até −40 mm |
| Alt+K | Ajoelhar: com o ônibus parado (< 5 km/h), abaixa só o eixo dianteiro em 70 mm (no máximo −80 mm). Levanta sozinho quando o ônibus passa de 5 km/h |

  Passando de 40 km/h, o subir/descer volta sozinho para a altura de rodagem do Tuning.
- **Defeito do jogo contornado:** no 0.40, o `reset()` do `pneumatics/autoLevelSuspension` grava `commitNewHeight = 0`, e 0 é verdadeiro em Lua. No primeiro passo depois do spawn, ele troca o alvo pelo comprimento que a bolsa tem naquele instante, e o `defaultTargetLength` se perde. O `g8_nivel` aplica o alvo de novo nos primeiros quadros depois de cada init/reset.
- **A direção acompanha a altura** (`STEER_TRIM_MM`, −0,000035 por mm na barra de direção): a reta é muito sensível à altura da frente. Sem essa correção, ±40 mm faziam o ônibus puxar com raio de 1,4 a 2,5 km. O valor foi medido no jogo e compensa só a altura escolhida no Tuning. O subir/descer pelas teclas é para manobra e volta sozinho acima de 40 km/h.
- **Altura de projeto + 4 mm** (`RIDE_TRIM`): por causa desse defeito, o ônibus sempre rodou cerca de 4 mm acima do projeto, e o `STEER_TRIM` e a convergência foram ajustados nessa altura. Com o alvo exato do projeto, o ônibus lotado puxou para a esquerda: raio de 8,4 km a 50 km/h com `--filtro pad`, em três repetições. Com +4 mm, foi para 13,7 km. Por isso o 0 da *Altura de rodagem* é a altura antiga.

Altura medida no jogo (west_coast_usa, parado, motor ligado; piso dianteiro `f01l`, cerca de 30 s para assentar):

| Comando | Piso dianteiro | Reservatório |
|---|---|---|
| Altura de rodagem +40 / −40 (Tuning) | +45 / −36 mm (piso − cubo) | — |
| Alt+I três vezes (+60) | +57 mm | 134 → 123 psi |
| Alt+M cinco vezes (−40) | −36 mm | — |
| Alt+K a partir de −40 | −87 mm na frente, traseira parada | — |

**Testes da skill** (smallgrid; antes = `main`, depois = esta branch com os valores padrão):

| Teste | princesa antes | princesa depois | lotado antes | lotado depois |
|---|---|---|---|---|
| parado: quebradas / jitter | 0 / 0,027 m/s | 0 / 0,029 m/s | 0 / 0,035 m/s | 0 / 0,061 m/s |
| reta 40 km/h, raio pad / direto | 27,2 / 42,7 km | 6,5 a 14,7 (3 corridas) / 10,5 km | 18,8 / 163,5 km | 9,4 e 10,3 / 15,9 km |
| reta 50 km/h, raio pad / direto | 11,2 / 12,9 km | 33,6 / 13,6 km | 11,2 / 11,0 km | 17,8 / 18,0 km |
| reta 60 km/h, raio pad / direto | 3.163 / 302 km | 12,7 / 23,2 km | 30,7 / 31,7 km | 26,4 / 19,3 km |
| círculo: raio / acel. lateral máx. | 22,6 m / 6,83 m/s² | 21,9 m / 5,96 m/s² | 25,8 m / 5,27 m/s² | 26,1 m / 5,08 m/s² |
| faixa: rumo final / guinada final | −1,3° / −0,002 rad/s | −0,1° / 0,0002 rad/s | 0,14° / 0,001 rad/s | −0,27° / 0,0007 rad/s |
| freio a ~25 km/h: distância / desacel. / rumo | 3,1 m / 6,4 m/s² / 0,02° | 3,1 m / 6,23 m/s² / −0,08° | 3,6 m / 5,23 m/s² / −0,03° | 3,6 m / 5,19 m/s² / 0,05° |

- **A reta a 40 km/h oscila muito de uma corrida para outra.** No smallgrid o Opticruise troca de marcha de 17 a 21 vezes nesse teste. Com a física padrão igual, três corridas no pad deram 6,5, 6,9 e 14,7 km, e o "antes" foi uma corrida só. A 50 e a 60 km/h, todas as corridas ficaram acima de 10 km.
- **Reta a 50 km/h com outra altura** (com `STEER_TRIM_MM`): vazio a +40 mm, 28,7 km (pad); vazio a −40 mm, 44,3 km (pad); lotado a +40 mm, 11,8 / 13,0 km (pad / direto). Sem a correção, o vazio a +40 mm puxava para a direita (raio de 1,4 / 1,8 km) e a −40 mm para a esquerda (2,0 / 2,5 km).

Verificações: `jbeam_check` 0 erros, `physcheck` 0,727 (igual) e `selfcol_check` 0 nós perto de triângulos.

**A suspensão "ruim":** nos testes de smallgrid e na estrada, os números ficaram parecidos com os do citybus de fábrica. Não achei um defeito para corrigir, e o padrão não mudou (ζ ≈ 0,3). Numa volta de estrada com *Amortecedores* 1,25, a arfagem entre 0,7 e 2 Hz caiu de 0,08° para 0,03°. A IA faz trajetos diferentes a cada volta, então essa comparação é ruidosa. Se o usuário sentir o ônibus "boiando", é o primeiro ajuste a tentar.

**Pendente / não testado:**
- O display central e a barra de cima do painel continuam sendo buracos claros, porque são objetos `_cockpit_` que o `build_mesh.py` descarta. Corrigir isso exige mexer no `.dae`.
- Sobraram 114 triângulos de vidro duplicados na cabine, e há 86 mil triângulos de `g8dd_crome` duplicados no modelo inteiro (mesmo material, então não pisca). Limpar exige gerar o `.dae` de novo.
- Os vidros não têm mais reflexo do céu por fora. O jeito do jogo de fábrica (camada externa com reflexo e camada interna com `BlackSkyCubemap`) precisaria das duas camadas no `.dae`, que o `fix_vidros_dae.py` tira.
- A correção da direção por altura (`STEER_TRIM_MM`) foi medida só a 50 km/h, em +40 e −40 mm. Não foi medida em +60 mm nem com o ônibus subido pelas teclas.
- A câmera só foi medida a 30 qps (o jogo de teste fica limitado sem foco). Não testei com gamepad nem volante reais, nem com lombadas.

## 14/11/2026: cockpit sem tremer, volante realista e trocas mais lentas

**Cockpit e para-brisa tremendo em estrada.** A câmera não era o problema: a frente da carroceria vibrava. A soleira do para-brisa (`t00`/`r00`/`n00`) e os cantos de baixo onde o painel se apoia (`f00`/`k00`) só tinham as vigas da casca. O `gen_jbeam.py` ganhou uma treliça no nariz: cada nó das estações 00 a 01a liga-se aos nós das duas estações seguintes a menos de 1,0 m, com 2,5 MN/m (161 vigas, sem mudar massa). Com 6 MN/m e 1,3 m o `physcheck` chegava a 0,96; com 2,5 MN/m fica em 0,73, igual ao `main`.

Medido no west_coast_usa, com a IA a 40–50 km/h, pela deformação dos nós da frente em relação a um corpo rígido, na faixa de 3 a 15 Hz (RMS):

| | antes | depois |
|---|---|---|
| para-brisa (`t00`/`r00`/`n00`), pior nó | 4,2–11 mm | 0,3 mm |
| painel (`f00`/`k00`), pior nó | 0,2–2,1 mm | 0,1 mm |
| teste `parado`, princesa e lotado | 0 vigas quebradas | 0 vigas quebradas |

**Volante.** O desenho do volante gira 1900° de batente a batente (~2,6 voltas por lado), como num ônibus de verdade (era 950°). O `steeringWheelLock` continua 950: a resposta ao teclado, gamepad e volante não mudou.

**Trocas mais lentas.** O usuário achou 0,4–0,8 s rápido demais. Agora: `gearChangeTime` 0,8, `minGearChangeTime` 0,8, `maxGearChangeTime` 1,2 e `throttleCoefWhileShifting` 0,35 (corte de torque mais forte, como o Opticruise). Continua o automático do jogo com conversor, sem embreagem.

| 0–60 km/h, aceleração total | 0,4–0,8 s | 0,8–1,2 s |
|---|---|---|
| vazio (princesa) | 14,6 s | 16,6 s |
| lotado | 16,6 s | 19,2 s |

Queda de aceleração nas trocas de 3ª a 12ª: 0,3–1,4 m/s², igual à de antes dentro do ruído da medida (amostra a 10 Hz). A troca de 1ª para 2ª deu um tranco de até 3 m/s² em duas de três medidas; com os tempos antigos ela deu 0,7.

Pendente: dirigir com o volante e o gamepad de verdade; ver se o tranco da 1ª para a 2ª incomoda.

## 15/11/2026: acelerador cortado a zero nas trocas

O usuário achou que, com `throttleCoefWhileShifting` 0,35, o ônibus parecia seguir acelerando "travado em 35%" durante a troca. Num automatizado de verdade, o motor corta o torque e o ônibus para de acelerar. Agora o valor é 0: durante a troca (0,8–1,2 s) o acelerador vai a zero e a aceleração cai para perto de zero (−0,4 a +0,4 m/s²). Depois volta ao que o pé pede.

| 0–60 km/h, aceleração total | corte a 35% | corte a zero |
|---|---|---|
| vazio | 16,6 s | 19,8 s |
| lotado | 19,2 s | 22,6 s |
| vazio, meio acelerador (arcade) | 27,9 s | 35,2 s |

Acelerador medido durante as trocas: 0,00. Teste `parado`: 0 vigas quebradas, nas duas configs. Nas trocas de 1ª, 2ª e 3ª a desaceleração chega a −1,3 a −2,2 m/s² por um instante (amostra a 10 Hz, medida ruidosa). Não foi testado com volante ou gamepad de verdade.

## 15/11/2026: trocas 25% mais curtas

A pedido do usuário, os tempos de troca caíram para 75% do anterior: `gearChangeTime` passou de 0,8 para 0,6, `minGearChangeTime` de 0,8 para 0,6 e `maxGearChangeTime` de 1,2 para 0,9. O acelerador continua cortado a zero durante a troca (medido: 0,00).

| 0–60 km/h | 0,8–1,2 s | 0,6–0,9 s |
|---|---|---|
| vazio, aceleração total | 19,8 s | 17,7 s |
| lotado, aceleração total | 22,6 s | 20,6 s |
| vazio, meio acelerador (arcade) | 35,2 s | 31,9 s |

Teste `parado`: 0 vigas quebradas, nas duas configs. Não foi testado com volante ou gamepad de verdade.

## 15/11/2026: câmbio pula marchas no plano e na descida

Antes, em baixa velocidade o câmbio trocava a cada ~1,3 s, uma marcha por vez. O automático do jogo só pula marchas na redução. Agora o mod usa a lógica própria `lua/controller/shiftLogic-g8_opticruise.lua` (`shiftLogicName` no `vehicleController`). É uma cópia da lógica automática do jogo; só os blocos `G8:` mudam.

- **Quando pula:** no plano ou na descida, ao subir de marcha, pula uma marcha (na descida, até duas). Exige que o motor fique a pelo menos 1050 rpm e 5% acima do ponto de redução da marcha nova, e que o ônibus ainda acelere pelo menos 0,25 m/s² nela.
- **Meio acelerador:** se dá para pular, o câmbio segura a marcha até no máximo 1700 rpm.
- **Subida:** com rampa acima de 1% (pela velocidade, suavizada em 0,5 s), troca uma a uma. Testado numa subida de 2–3% do west_coast_usa: a partir de ~2% de rampa, vazio e lotado trocaram uma a uma.
- **Pontos de redução com pé no fundo** (`_dn_hi`): baixaram de 1050–1300 para 950–1150 rpm, ainda na faixa de torque máximo do DC13. Sem isso, ele pulava e logo reduzia (7→9→8).

| plano (smallgrid) | antes | agora |
|---|---|---|
| vazio, pé no fundo | 1→2→3…→11, 0–60 em 17,7 s | 1→3→5→7→9→11, 0–60 em 13,9 s |
| lotado, pé no fundo | 0–60 em 20,6 s | 1→3→5→7→9→11, 0–60 em 17,2 s |
| vazio, meio acelerador | troca a cada ~1,3–2 s, 0–60 em 31,9 s | 1→3→5→7→9 a cada 2,5–5 s, 0–60 em 27,2 s |
| lotado, meio acelerador | – | 1→3→5→7→9→10→11, 0–60 em 33,9 s |

O roteiro completo de testes foi pulado: a mudança não mexe em estrutura nem em massa. Pendente: dirigir com volante e gamepad de verdade, e testar em serra longa com o ônibus lotado.

## 15/11/2026: retrovisores com imagem

Os dois retrovisores externos (os "orelha de ônibus", à frente do nariz) agora refletem o que está atrás e ao lado do ônibus. Não há retrovisor interno no modelo do Proton.

- **Malha:** o script novo `_conversao_scripts/gen_espelhos_dae.py` lê do `.3ds` original os vidros `_mirror1_anim001_off_` (esquerdo) e `_mirror2_anim001_off_` (direito), cada um com o painel principal e o pequeno de cima (grande angular), e grava um `.dae` separado e pequeno, `vehicles/g8_1800dd/g8dd_espelhos.dae` (20 KB), com as malhas `g8dd_mirror_L` e `g8dd_mirror_R`. O `g8dd.dae` não mudou: o vidro novo fica 4 mm à frente do vidro cromado antigo, que continua lá por baixo.
- **Material:** `mirror`, o material de espelho do jogo (`vehicles/common`), com cubemap dinâmico. Nenhum material novo no `main.materials.json`.
- **Normais:** feitas como no `fix_espelhos.py` do mi_v2. Cada painel é um espelho convexo apontado para que, do olho do motorista (câmera `driver`), o centro mostre a direção desejada: esquerdo principal 4° para fora e 4° para baixo (raio 1,6 m), grande angular 14° para fora e 12° para baixo (raio 0,6 m); direito principal 5° para fora (raio 1,2 m), grande angular 16° para fora (raio 0,5 m). Para mudar o que o espelho mostra, mude a tabela `MIRRORS` do script e gere de novo.
- **Física:** o `gen_jbeam.py` ganhou a seção MIRRORS (lê `_conversao_scripts/espelhos.json`): as duas malhas entram nos `flexbodies` do grupo `g8dd_body` e na seção `mirrors`, com a câmera do espelho presa aos nós `m00l`/`r00l`/`m00al` (direito: `m00r`/`r00r`/`m00ar`). Nenhum nó ou viga novo.
- No menu de espelhos do jogo aparecem como "Retrovisor esquerdo" e "Retrovisor direito".

Testado no jogo isolado (smallgrid), com um citybus, uma pickup e um ETK 800 atrás: os dois espelhos mostram os veículos, o chão e o céu, e o esquerdo aparece com imagem na câmera do motorista. `parado` com 0 vigas quebradas em `princesa.pc` e `princesa_lotado.pc`; log sem erros. Cada espelho é uma renderização a mais da cena por quadro (2 no total).

Pendente: o ângulo dos espelhos não foi ajustado dirigindo. O direito fica fora da tela na câmera padrão do motorista (é preciso virar a cabeça).
## 15/11/2026: painel Scania Euro 6 e computador de bordo

O usuário reclamou que o painel e o computador de bordo não funcionavam. O display central e a fileira de luzes-espia de cima eram buracos: pelo meio do painel se via o chão. Os buracos eram o objeto `_cockpit_battery_` do PBSU (display + as 5 luzes de cima) e as luzes `_cockpit_brake_`, `_cockpit_handbrake_` e `_cockpit_left/right_blinker_`, que o `build_mesh.py` descarta.

- **Malha nova, fora do `g8dd.dae`:** o `_conversao_scripts/gen_painel_dae.py` grava esses 5 objetos (29 faces, com os UVs do `.3ds`) em `vehicles/g8_1800dd/g8dd_painel.dae` (7 kB), malha `g8dd_painel_tela`. O `gen_jbeam.py` a põe como flexbody da carroceria. O `g8dd.dae` não mudou.
- **A face do painel inteira virou uma tela HTML:** o material `g8dd_instrumental_scania_euro_6` (mostrador, moldura e a malha nova) usa a textura `@g8dd_painel` (`gen_materials.py`). Quem desenha é `vehicles/g8_1800dd/painel/painel.html` (1024×512, 10 qps): a imagem antiga do painel vai de fundo, e o resto é desenhado por cima, nas coordenadas do UV. O controlador `lua/controller/g8_painel.lua` (parte `g8dd_body`, nome `painel`) manda os dados 10 vezes por segundo. Os dois arquivos são editados à mão. Os ponteiros continuam sendo os props de antes.
- **O que aparece:**
  - mostrador esquerdo: velocidade digital, hodômetro, trip e barra de diesel;
  - mostrador direito: relógio (hora do computador), temperatura externa (do mapa), altura da suspensão ou "AJOELHADO" e barra de temperatura da água;
  - caixa da direita (Opticruise): em cima o modo (A automático, M manual, R, N, P), embaixo a marcha engatada, em laranja durante a troca;
  - caixa da esquerda: farol baixo (verde) ou alto (azul) e o retarder (R1 a R5: azul quando atua, cinza quando a alavanca está posta mas ele não freia);
  - faixa de cima: diesel em %, autonomia e consumo instantâneo em l/h;
  - luzes-espia: setas, freio de estacionamento (P), pressão de ar baixa (!) e STOP (abaixo de 5,5 bar, ou freio de mão puxado andando), motor (motor desligado ou `checkengine`) e alerta amarelo (reserva de diesel ou ajoelhado). Ao ligar a chave, todas acendem por 2 s, com a tela "SCANIA";
  - **display central, 4 telas (Alt+O troca):** 1 consumo (l/100 km agora, ou l/h parado; média da viagem; autonomia), 2 pressão do ar (reservatório dos freios em bar, bolsas dianteiras/traseiras, altura, freio de estacionamento), 3 viagem (distância, tempo, velocidade média, diesel gasto) e 4 motor e freio (água, óleo, carga, rpm, retarder e freio-motor). Na linha de baixo ficam os avisos: vermelhos (freio de estacionamento andando, pressão de ar baixa) e amarelos (motor desligado, reserva de diesel, ajoelhamento, ABS).
- O consumo vem da queda do volume do tanque, filtrada em ~3 s. A viagem zera no spawn e no reset (Ctrl+R). Sem média ainda (menos de 0,5 km), a autonomia supõe 35 l/100 km.
- Tecla nova: **Alt+O**, ação `g8dd_painel_tela` (`g8_1800dd.interaction.json` e `inputmaps/keyboard.json`).

Testado no jogo isolado (smallgrid), com capturas da câmera do motorista e de uma câmera livre perto do painel. Parado: N N, 0 km/h, 2,5–3,0 l/h em marcha lenta, P aceso, seta piscando, farol alto em azul. Andando: 66 km/h em A 10, 81,9 l/100 km acelerando, trip contando. Também conferi as 4 telas, o aviso de reserva (tanque a 5%: 5%, 85 km, "RESERVA DE DIESEL") e o retarder (R3). O Alt+O foi testado pela ação, depois de reiniciar o jogo. `parado`: princesa com 0 vigas quebradas e jitter de 0,001 m/s; lotado com 0 e 0,043 m/s. `jbeam_check` com 0 erros. No log, nenhum erro de textura, HTML ou Lua.

Pendente / não testado:
- Do banco do motorista, o aro do volante cobre a parte de cima do painel (luzes-espia e velocidade digital). É a posição do volante e da câmera; não mexi.
- ~~O termômetro da água marca sempre 80 °C, porque a térmica do motor está desligada no mod.~~ Resolvido em 20/11/2026: o termômetro mostra a temperatura real.
- O hodômetro começa em 0 a cada spawn (é o `odometer` do jogo).
- As luzes do painel de botões à esquerda (`_cockpit_low_beam_`, 2.084 faces com a textura `instrumentos o500`) continuam fora. Não deixam buraco.
- A tela é emissiva (fator 0,8), e a moldura cinza do painel também brilha um pouco. Não vi à noite.
- A 1024×512, os textos pequenos do display ficam um pouco borrados de longe.

## 15/11/2026: chassi Scania e Mercedes-Benz

O G8 agora tem duas versões, escolhidas no slot novo **Chassi** (`g8dd_chassi`, no main): **Scania K 450 6x2** (padrão, sem mudança de comportamento) e **Mercedes-Benz O 500 RSD 2445 6x2**. Esta etapa é só física, mecânica e configs. Os 3D próprios do Mercedes (rodas e cubos, painel, logos) ainda vão chegar.

**Estrutura** (tudo no `gen_jbeam.py`, seção CHASSI; arquivo `g8dd_powertrain.jbeam`):

| Peça do slot Chassi | Slots que ela traz | `$relDif` |
|---|---|---|
| `g8dd_chassi_scania` (padrão) | `g8dd_engine` → `g8dd_engine` (DC13), `g8dd_transmission` → `g8dd_transmission` (Opticruise + R4100) | 2,92 |
| `g8dd_chassi_mercedes` | `g8dd_engine_mb` → `g8dd_engine_om460`, `g8dd_transmission_mb` → `g8dd_transmission_traxon` (TraXon + Intarder) | 2,846 |

- Os slots do Scania mantêm os nomes antigos, então configs salvas antes continuam valendo (caem no Scania).
- A relação do diferencial virou a variável `$relDif`, declarada pela peça de chassi e usada no eixo de tração. Ela aparece em **Tuning → Differentials** ("Relacao do diferencial", 2,4 a 3,6).
- Carroceria, estrutura, eixos, suspensão a ar, tanque, massas e cargas por eixo são comuns. Não achei dado de peso por eixo que separe os dois chassis com a carroceria G8 (o chassi Mercedes nu, versão DD, pesa 8.740 kg).
- As peças do Mercedes são cópias das do Scania (mesmos nós do motor e da caixa, mesmo turbo, conversor e controladores), com motor, câmbio, retarder e pontos de troca trocados.

**Mercedes-Benz O 500 RSD 2445 6x2 (BlueTec 6)** é a versão 6x2 da Mercedes para carrocerias High Deck e Double Deck. O "RSDD" é o de 4 eixos (8x2), que o mod não tem.

| Item | Dado real | No mod |
|---|---|---|
| Motor | OM 460 LA, 6 cilindros, 12,8 L; 449 cv a 1.600 rpm; 2.200 Nm a 1.100 rpm | curva líquida: 2.200 Nm de 1.100 a 1.400 rpm e 330 kW de 1.500 a 1.700 rpm; fora dos picos, estimada; corte em 2.150 rpm. Mesmo turbo e mesmo som do DC13 (I6 de 12,8 L), com sliders "(OM 460)" |
| Câmbio | ZF TraXon 12TX automatizado, overdrive: 12,92 – 9,98 – 7,69 – 5,94 – 4,57 – 3,53 – 2,83 – 2,19 – 1,68 – 1,30 – 1,00 – 0,77; ré 12,03 / 9,29 | igual, com a mesma simulação do Opticruise (automático do jogo + conversor duro, troca de 0,6–0,9 s com acelerador a zero, pula marchas pela `g8_opticruise`); só a R1 |
| Diferencial | 2,846 | `$relDif` 2,846 |
| Retarder | ZF Intarder (opcional), até 4.000 Nm e 600 kW | 4.000 Nm no cardã até 600 kW (~98 km/h), potência constante acima |
| Freio-motor | Top Brake, sem número oficial encontrado | estimado: ~300 kW a 2.300 rpm (1.250 Nm) |
| Pneus | 295/80 R22,5 nos três eixos | iguais ao Scania |
| Entre-eixos | 6.800 + 1.350 mm (versão DD) | geometria do modelo 3D, comum aos dois |
| Terceiro eixo | a ficha (Indonésia) diz "Active Steerable Tag Axle" | continua rígido, como no Scania (ver pendências) |
| Limitador | 100 km/h | 27,8 m/s |

Pontos de troca do TraXon: subida de 1.200–1.300 rpm (pouco acelerador) a 1.700–1.800 rpm (pé no fundo); redução de 750–900 / 950–1.050 rpm. A 12ª (0,77) roda a ~1.120 rpm a 100 km/h, então a redução dela ficou mais baixa (850 / 900 rpm), para não caçar marcha em cruzeiro.

Fontes:
- Ficha Mercedes-Benz O 500 RSD 2445 A/T (Indonésia, 05/2024, Euro 5): OM 460 LA, 12.816 cm³, 2.200 Nm a 1.100 rpm, ZF TraXon 12TX BO 12,92–0,77, eixo 2,846, 295/80 R22,5, DD 8.740 kg, entre-eixos 6.800 + 1.350 mm. https://www.mercedes-benz-bus.com/content/dam/mb/id/models/o-500-rsd-2445/O%20500%20RSD%202445.pdf
- Tribuna PR, 31/05/2024, "M.Benz amplia pacote de segurança de série para O 500 RSD de 450 cv": O 500 RSD 2445 6x2 para High Deck e Double Deck, OM 460 LA, 449 cv a 1.600 rpm, 2.200 Nm a 1.100 rpm, TraXon de 12 marchas de série, retarder opcional. https://www.tribunapr.com.br/noticias/automoveis/m-benz-amplia-pacote-de-seguranca-de-serie-para-o-500-rsd-de-450-cv/amp/
- Truck & Bus Builder, 12/10/2022: linha O 500 Euro 6 (RS, RSD, RSDD) com OM 460 e ZF TraXon de 12 marchas. https://truckandbusbuilder.com/article/2022/10/12/mercedes-benz-euro-6-o-500-chassis-range-launched-with-new-transmission-and-safety-technologies
- ZF, fichas do TraXon: relações do 12TX overdrive (12,92 … 0,77; ré 12,03 / 9,29) e Intarder até 4.000 Nm / 600 kW. https://www.zf.com/public/org/Product-data-sheet_TraXon-Torque_71520.pdf e https://www.zf.com/public/org/TransmissionE-MobilityDrivelineSystemsforTrucksVans_72596.pdf
- Diário do Transporte, 14/09/2021: Paradiso G8 1800 DD sobre Mercedes-Benz O 500 RSDD (4 eixos) na Águia Branca. https://diariodotransporte.com.br/2021/09/14/audio-levare-e-grupo-guanabara-tambem-compraram-g8-e-aguia-branca-confirma-mais-unidades-com-foco-em-dd/amp/

**Scania conferido de novo:** os dados do K 450 (DC13 450 cv, 2.350 Nm de 1.000 a 1.300 rpm, Opticruise de 12 marchas) batem com as fichas da Scania. Uma observação: na apresentação da nova geração no Brasil (Busworld Latin America, 19/08/2022, https://busworldlatinamerica.org/es/node/2654), a Scania diz que o 6x2 rodoviário vem com o **K 410** e que o K 450 é para o 8x2. Se a ideia for o 6x2 brasileiro mais comum, o certo seria o de 410 cv. Não mudei o Scania: esta tarefa não podia mudar os números dele.

**Configurações** (miniaturas por enquanto copiadas das do Scania):

| `.pc` | Nome no jogo |
|---|---|
| `princesa.pc` | Princesa Scania K 450 6x2 Opticruise |
| `princesa_lotado.pc` | Princesa Scania K 450 6x2 Opticruise (lotado) |
| `princesa_mercedes.pc` | Princesa Mercedes-Benz O 500 RSD 2445 6x2 TraXon |
| `princesa_mercedes_lotado.pc` | Princesa Mercedes-Benz O 500 RSD 2445 6x2 TraXon (lotado) |

O `info_princesa_lotado.json` também foi corrigido: dizia "Automatic", 450 hp e 33,3 m/s, diferente da config vazia.

**Medido no jogo isolado** (smallgrid; Scania antes = `main`, depois = esta branch):

| Teste | Scania vazio antes | Scania vazio depois | Scania lotado antes | Scania lotado depois | Mercedes vazio | Mercedes lotado |
|---|---|---|---|---|---|---|
| parado: quebradas / jitter | 0 / 0,001 m/s | 0 / 0,001 m/s | 0 / 0,043 m/s | 0 / 0,043 m/s | 0 / 0,001 m/s | 0 / 0,042 m/s |
| largada 0–20 / 0–40 / 0–60 km/h | 4,3 / 8,3 / 14,1 s | 4,3 / 8,3 / 14,1 s | 4,8 / 9,6 / 17,1 s | 4,8 / 9,6 / 17,1 s | 4,5 / 9,3 / 15,2 s | 5,9 / 11,5 / 19,7 s |
| largada 0–80 / 0–90 km/h | 22,1 / 26,9 s | 22,1 / 26,9 s | 27,2 / 33,3 s | 27,2 / 33,3 s | 23,5 / 28,0 s | 29,9 / 36,0 s |
| marchas na largada (pé no fundo) | 1-3-5-7-9-11 | 1-3-5-7-9-11 | 1-3-5-7-9-11 | 1-3-5-7-9-11 | 1-2-4-6-8-9-10-12 | 1-2-3-4-5-7-8-9-10-11 |
| largada: desvio lateral em 600 m | 16,6 m | 17,1 m | 21,2 e 22,1 m | 15,6 m | 14,0 m | 22,8 m |
| reta 50 km/h, raio pad / direto | 30,3 km / – | 29,4 / 21,2 km | 25,3 km / – | 18,6 km / – | 36,3 / 7,8 e 22,9 km (60 km/h direto: 151 km) | 41,4 km / – |
| freio a ~45 km/h: distância / desacel. / rumo | 11,9 m / 6,97 m/s² / −0,17° | 11,9 m / 6,97 m/s² / −0,30° | 10,3 m / 6,36 m/s² / −0,27° (de 42,8 km/h) | 10,4 m / 6,42 m/s² / −0,30° (de 43,2 km/h) | 10,4 m / 6,38 m/s² / −0,32° (de 43,4 km/h) | 8,3 m / 6,69 m/s² / −0,03° (de 38,5 km/h) |

- **Scania:** os tempos de largada e as marchas deram iguais ao décimo de segundo. O jbeam dele mudou só na forma (o diferencial passou a ler `$relDif` = 2,92 e os slots de motor e câmbio passaram para a peça de chassi). Desvio da largada, raio da reta e rumo do freio variam de uma corrida para outra no smallgrid (o lotado deu 21,2 e 22,1 m antes, em duas corridas).
- **Mercedes:** sai 1 s (vazio) a 2,6 s (lotado) mais devagar até 60 km/h que o Scania: tem 150 Nm a menos e o primeiro salto de marcha do TraXon é maior (12,92 → 9,98). Os degraus do TraXon (~1,29) são maiores que os do Opticruise (~1,24), então lotado ele pula menos marchas. A 100 km/h ele chega em 12ª (overdrive), a ~1.120 rpm.
- A primeira reta a 50 km/h com entrada direta no Mercedes deu 7,8 km; repetida, 22,9 km. Na mesma corrida ele trocava de marcha, o que deixa a medida ruidosa.
- `jbeam_check` 0 erros; `physcheck` 0,729, igual ao `main` (o `selfcol_check` não foi rodado: nenhum nó mudou). Log do jogo sem erros. Lido no jogo, com a config Mercedes: motor "Mercedes-Benz OM 460 LA" (torque máximo com turbo de 2.207 Nm), câmbio "TraXon" 12,92 … 0,77, diferencial 2,846, corte em 2.150 rpm.

**`g8dd.jbeam` do `main` corrigido:** o merge dos retrovisores com o painel foi resolvido à mão no arquivo gerado, e faltava uma vírgula na lista de `flexbodies` (o jogo aceitava). O `gen_jbeam.py` gera o arquivo certo; a única diferença é a posição da linha `g8dd_painel_tela`.

**Onde entram os 3D de cada chassi** (quando chegarem):
- **Rodas e cubos:** hoje as malhas `g8dd_wheel_FL/FR/RL/RR/TL/TR` estão nos `flexbodies` das peças de eixo (comuns), e a textura do cubo dianteiro (`aro_f`, do mod original) tem a estrela da Mercedes, o que fica errado no Scania. O plano: tirar essas malhas das peças de eixo e pôr nos `flexbodies` das peças `g8dd_chassi_scania` e `g8dd_chassi_mercedes` (os grupos `wheel_FL` etc. funcionam em qualquer peça), cada uma com a sua malha e o seu material (ex.: `g8dd_aro_f_scania` / `g8dd_aro_f_mb`), num `.dae` pequeno e separado, como o `g8dd_espelhos.dae`, sem mexer no `g8dd.dae`.
- **Painel e cluster:** a face do painel é a textura HTML `@g8dd_painel` (`painel/painel.html` + `g8_painel.lua`), com fundo `instrumental_scania_euro_6` e tela de boot "SCANIA". Para o Mercedes: outra malha e outro material de painel nos `flexbodies` da peça de chassi e um `painel_mb.html` (ou um parâmetro do controlador `painel`, declarado pela peça de chassi, que escolhe fundo e logotipo). Os ponteiros são `props` do `g8dd_body`; se o cluster do Mercedes tiver outra escala, eles passam para a peça de chassi.
- **Logos e emblemas:** malhas próprias num `.dae` separado, como `flexbodies` da peça de chassi.

**Pendente / não testado:**
- **Terceiro eixo direcional:** a ficha do O 500 RSD 2445 (Indonésia) traz terceiro eixo esterçante ativo. No Brasil não achei confirmação. Fazer isso exige mudar a geometria do eixo traseiro (manga, barra e controle) e ficou de fora.
- A curva do OM 460 fora dos picos, o freio-motor Top Brake e o Intarder (a curva, e ele ser opcional no real) são estimados. O retarder do Mercedes não foi medido no jogo.
- Som: o Mercedes usa o mesmo I6 de 12,8 L do Scania; o jogo não tem um som de OM 460.
- Não testei círculo, troca de faixa nem descida de serra com o Mercedes; não dirigi com volante ou gamepad de verdade; só no smallgrid.
- O painel continua o do Scania (boot "SCANIA", "Opticruise") nas configs Mercedes.

## 16/11/2026: faróis, DRL, lanternas, setas e ré

O usuário reclamou que "as luzes da lanterna e farol estão ruins", que "o farol de turno (DRL) não funciona" e que estava "tudo muito plástico". Olhando no jogo, de dia e de noite:

- **DRL (o "gancho" de LED do farol) nunca acendia.** No PBSU o DRL e a seta dianteira são *sprites* (`led direito/esquerdo`, `seta direita/esquerda`), não faces acesas. A malha do gancho existe (textura `foco`), mas o `build_mesh.py` a pôs no material do farol baixo e a imagem de brilho `focoN` tem os dois ganchos pintados de preto.
- **A seta dianteira não tinha lente acesa:** só a luz âmbar no chão. Atrás, a seta acendia âmbar sobre pedaços do chevron vermelho, cortados por região, e não na faixa branca de LED onde ela fica.
- **Ré:** a luz branca iluminava o chão, mas nenhuma lente acendia (não havia material de ré na malha).
- **Freio:** a faixa vermelha sob o vidro traseiro (z 2,44) só acendia como lanterna, nunca como freio. As lentes acesas usavam a própria `lanterna.png` como brilho, e o fundo cinza da lente brilhava rosado.
- **Lanternas laterais (delimitadoras âmbar, 5 por lado):** só existiam como sprite no PBSU; no BeamNG não havia nada.
- **"Plástico":** as lâmpadas tinham rugosidade 0,1, sem camada de verniz, e o brilho aceso era fraco (farol baixo 2.500 nits, lanterna 400) perto dos faróis de fábrica (`us_semi_lights`: 7.500 / 10.000 nits).
- Os faróis (spotlights) estão no lugar e iluminam a pista até longe, parecido com o citybus de fábrica, visto de lado. Não mexi neles.

**O que mudou:**
- Gerador novo, `_conversao_scripts/gen_luzes.py` (Blender, regra no `CLAUDE.md`). Ele copia do `g8dd.dae` as faces do gancho do DRL, das lanternas traseiras e da faixa de freio alta, afasta as cópias 1,5 a 4,5 mm para fora e grava `g8dd_luzes.dae` (290 kB; o `g8dd.dae` não foi tocado). Cada grupo tem um material invisível que o `glowMap` troca por um brilho aditivo, recortado pela forma do LED (máscaras `textures/luz_*.data.png`, feitas das texturas do mod):
  - DRL (`g8_drl_L/R`, como no vivace de fábrica): acende com o motor ligado, cai para luz de posição com o farol ligado e apaga do lado que está dando seta;
  - seta dianteira: o mesmo gancho em âmbar;
  - traseira: freio (chevron e faixa alta), ré (faixa branca) e seta (faixa em âmbar);
  - laterais: 5 lentes âmbar de 10 × 3,5 cm por lado, nas posições do PBSU; acendem fracas com a lanterna e fortes com a seta e o alerta.
- `gen_materials.py`: todas as lâmpadas ganharam verniz (`clearCoat` 1, rugosidade 0) e `pixelSpecular`; a lanterna traseira usa `lanternaon` (só as formas de LED) como brilho e ficou mais escura apagada; brilho do farol baixo 6.000 nits, alto 9.000, lanterna 1.200, freio 7.000, setas 14.000.
- `gen_jbeam.py`, na seção LIGHTS: lê `luzes.json` (flexbodies, `glowMap` e os elétricos do DRL).

**Medido no jogo** (smallgrid, `princesa.pc`): capturas antes/depois de dia e de noite, de frente, de trás, de lado e do teto, com farol baixo, alto, freio, ré e alerta. DRL, setas, ré e freio acendem nas lentes certas e só quando ligados. `parado` (luzes não mexem na física; só para conferir o spawn): Scania vazio 0 vigas quebradas / jitter 0,001 m/s, lotado 0 / 0,043, Mercedes vazio 0 / 0,001, lotado 0 / 0,042, iguais aos de antes. O DRL foi conferido também no Mercedes. `jbeam_check` 0 erros; log sem erros.

**Pendente / não testado:**
- A cor e o brilho foram ajustados a olho, só no smallgrid, sem estrada nem neblina. Não dirigi à noite.
- Os faróis continuam pequenos acesos (são os LEDs do modelo); não há lente de vidro na frente do farol, só o verniz.
- Não há luz de neblina no modelo; não foi criada.
- O sequencial da seta traseira (G8 real) não foi feito: a faixa toda acende junto.
## 16/11/2026: mapa na central multimídia

A tela escura à direita do painel (a central multimídia) agora mostra o mapa do jogo com a posição do ônibus, girando com ele, e a rota do GPS quando há um destino marcado.

- **Malha nova, fora do `g8dd.dae`:** a tela apagada é o `_key_off_` do PBSU, que continua no `g8dd.dae`. A cópia acesa (`_emissive_key_stage1_`, 16 faces) era descartada pelo `build_mesh.py`. O script novo `_conversao_scripts/gen_central_dae.py` grava essa cópia 2 mm à frente, com um UV limpo de 0 a 1 projetado no plano da tela (0,229 × 0,143 m), em `vehicles/g8_1800dd/g8dd_central.dae` (malha `g8dd_central_tela`). O `gen_jbeam.py` a põe como flexbody da carroceria. O `g8dd.dae` não mudou.
- **Material** `g8dd_central_tela` (`gen_materials.py`): fundo escuro e a imagem só como emissiva, com a textura HTML `@g8dd_central`, como as telas do Vivace e do ETK 800. Com a imagem também na cor base, a luz da cabine apagava o mapa.
- **O mapa é o do próprio jogo.** `vehicles/g8_1800dd/central/central.html` (800×500, 15 qps) usa o `navigator-class.js` do jogo, o mesmo das telas de navegação do ETK 800 e do Vivace. O controlador `lua/controller/g8_central.lua` (parte `g8dd_body`, nome `central`) faz o mesmo que o `beamNavigator` do jogo: pede ao GE o mapa do nível (`ui_uinavi.requestVehicleDashboardMap`) e manda posição, rumo e velocidade 15 vezes por segundo. Uma vez por segundo, ele também pede ao GE a rota do GPS (`core_groundMarkers`, a linha azul do mapa grande, tecla M) e a distância que falta. Funciona em qualquer mapa que tenha rede de estradas. Os dois arquivos são editados à mão.
- **Telas (Alt+G, ação `g8dd_central_tela`):** mapa perto (zoom 1,6), mapa longe (0,55) e início (relógio grande, data, temperatura externa, distância ao destino e velocidade). No mapa: hora e temperatura em cima, bússola, velocidade e "Destino x km ~n min" embaixo, ou "Sem rota" sem destino. Chave desligada: tela preta. Ao ligar a chave, aparece o logo G8 (a imagem `tela g8 on.png` do PBSU, em `central/g8_logo.png`) por 2,5 s.
- A camada de rota do jogo só redesenha o trecho que mudou. Se a rota chega antes do mapa, o canvas é limpo quando o mapa chega, e ela não desenhava mais nada. A página redesenha a rota inteira quando o tamanho do mapa muda.

Testado no jogo isolado em west_coast_usa, com capturas de perto e do olho do motorista olhando para a central. Parado e andando de 59 a 92 km/h pela rodovia, com o AI dirigindo pela rota: o mapa gira com o ônibus, a rota azul segue à frente e a distância cai (2,1 → 1,9 → 1,5 km). Também conferi o zoom longe, a tela de início, o logo ao ligar a chave e a tela sem rota. FPS: o jogo de teste rodava a ~21 qps, presos pela GPU (`FramePresent`), com e sem a central. O tempo de quadro ficou igual dentro do ruído (~48 ms nos dois casos), e o `UIpixelsToGPU` subiu ~0,1–0,2 ms. `parado` no smallgrid: princesa 0 vigas quebradas, jitter 0,001 m/s; lotado 0 e 0,043; Mercedes 0 e 0,001; Mercedes lotado 0 e 0,043. `jbeam_check` com 0 erros. No log, nenhum erro de HTML, JS, textura ou Lua.

Pendente / não testado:
- Na câmera padrão do motorista, a central aparece só em parte, no canto direito de baixo; para ler, é preciso virar a cabeça.
- Não testei à noite nem em mapas de mod sem rede de estradas (aí só aparecem o terreno e a grade).
- O traçado da rota é o centro da via do jogo, que pode ficar um pouco ao lado da seta em pistas largas.
- Não há rádio nem música: a "multimídia" é só o mapa e a tela de início.
## 20/11/2026: térmica do motor e motor afogando na água

Pedido do usuário: "o motor não para de funcionar na água e já aparece aquecido mesmo com isso desabilitado nas configs".

**Causas (confirmadas no código do jogo 0.40 e no jogo):**
- **Motor já quente:** a térmica do motor estava desligada (`thermalsEnabled: false`). Assim o `combustionEngineThermals.lua` do jogo sai antes de ler a opção "começar com o motor aquecido" (`startThermalsPreHeated`) e usa o valor interno, que é "ligado": água, óleo e bloco nasciam a 80 °C e ficavam ali. Com a opção desligada, medido antes: 80,0 °C no spawn, com 15 °C de ambiente.
- **Motor não afogava:** faltava a entrada de ar com detecção de água (`waterDamage`). Sem ela o jogo nunca afoga o motor. Medido antes: 40 s com 3,5 m de água, motor ligado, `canFlood = false`.

**O que mudou** (`gen_jbeam.py`, peça do motor; o OM 460 do Mercedes herda pelo `deepcopy`):
- Térmica ligada, com valores do us_semi e do citybus de fábrica ajustados para um diesel de 12,7–12,8 L de ônibus: bloco de ferro (os 8 nós do motor, 1.185 kg), 50 L de líquido de arrefecimento, 37 L de óleo, radiador de 1,0 m² com ventoinha mecânica (viscosa), termostato a 90 °C, radiador de óleo com termostato a 95 °C.
- Nós novos, leves e sem colisão, presos na carroceria: `in1` (tomada de ar, lateral esquerda da traseira, a ~2,6 m do chão), `rad1`/`rad2` (radiador, ao lado do motor) e `ex0`/`ex1` (escape saindo por baixo da traseira, lado direito). Os 15 kg desses nós saíram dos nós do motor (150 → 148,125 kg), para a massa e o centro de gravidade não mudarem; as massas da carroceria e as pressões das bolsas mudaram só na 2ª casa decimal.
- O escape precisa de ponta para a térmica funcionar. A ponta tem `exhaustAudioMufflingCoef: 0`, que mantém o som do escape tão abafado quanto antes (sem ponta, o jogo abafava por inteiro). A fumaça do diesel agora sai do escape.
- O retarder (Scania R4100 e Intarder do Mercedes) já jogava o calor da frenagem na água pelo próprio jogo (`coolantEnergyCoef`). Agora o `g8_retarder.lua` corta a força com a água quente, como os reais: 100 % até 100 °C, caindo até 25 % a 112 °C.
- O painel já lia `watertemp`/`oiltemp`; só mudou o comentário do `g8_painel.lua`. O termômetro agora mostra a temperatura real.

**Medido no jogo isolado (smallgrid, 15 °C de ambiente):**
- Opção "motor aquecido" desligada: Scania e Mercedes nascem com água a 15,2 °C (antes 80,0). Ligada: 80,1 °C (termostato − 10, como os de fábrica).
- Aquecimento a plena carga (lotado, acelerador 100 % segurando ~40 km/h no freio, como uma subida longa): água 15 → 47 °C em 105 s, 71 °C em 186 s, 88 °C em 248 s e 90,4 °C em 268 s. Depois fica em 90,5–90,8 °C (óleo 95 °C) por 7 min seguidos, sem ferver.
- Numa `largada` de 45 s, a água sobe de 15 para 26 °C.
- Água (WaterBlock criado no smallgrid, ônibus parado em marcha lenta): com 1,5 m e 2,5 m de água (1.004 dos 1.154 nós molhados, tomada de ar seca a 2,63 m) o motor segue funcionando por 40 s. Com 2,8 m (tomada submersa) o motor afoga e apaga em menos de 3 s, no Scania e no Mercedes. Em marcha lenta afoga em ~3,6 s; com giro alto, mais rápido.
- Retarder com a água forçada a 110 °C: força caiu para 91 % enquanto a água (filtrada no electrics) subia de 97 para 104 °C.
- Regressão, Scania vazio: `largada` 0–100 km/h em 42,0 s (antes 42,2), desvio 16,8 m em 600 m (antes 18,4); `freio` de 50 km/h igual ao antes (~1,7 s até parar, rumo −0,23°, antes −0,33°). `parado` nas 4 configs: 0 vigas quebradas, jitter 0,001 (vazio) e 0,045 m/s (lotado). `jbeam_check` 0 erros, `physcheck` e `selfcol_check` sem alerta novo.

**Efeitos colaterais:**
- O motor agora pode superaquecer e se estragar (radiador amassado numa batida traseira, falta de óleo etc.), como os de fábrica. Ver ponteiro e computador de bordo.
- Com a opção "motor aquecido" desligada, o ônibus nasce frio e leva ~4 min de carga pesada (mais no trânsito) para chegar a 90 °C.
- Na água acima de ~2,6 m o motor trava (calço hidráulico): só volta com reset/reparo (Ctrl+R), como nos de fábrica.

**Pendente / não testado:**
- Descida de serra longa com o retarder (o calor do retarder na água e o corte de força só foram vistos com a água forçada).
- Não dirigi em mapa com água de verdade; o teste de água foi com um WaterBlock criado no smallgrid.
- A posição da tomada de ar (lateral esquerda, ~2,6 m) e do escape são estimadas; confira com fotos do G8 1800 DD.
- O som da ventoinha (`Mechanical_01`) não foi ouvido.
## 20/11/2026: volante e painel Mercedes-Benz no chassi O 500 RSD

Pedido do usuário: "no mercedes, pega o volante do miV e o painel também, mas tenta deixar mais parecido com o chassi rodoviário da vida real". Até aqui, as configs Mercedes usavam o volante e o cluster do Scania.

**O que veio do `mi_v2` (Millenium V O 500 U)**, pelo script novo `_conversao_scripts/gen_cabine_mb.py` (Blender; só lê o `mi_v2`):
- volante Mercedes de 4 braços com os botões do multifuncional (`mi5_volante`, 4.995 faces) e a textura refeita no `mi_v2` (`volante_mi5` → `textures/mb_volante.color.png`);
- o cluster INS2010: face com velocímetro, conta-giros, combustível e pressão do ar (`mi5_painel_instr`), as janelas das luzes-espia, o display central e os 4 ponteiros laranja;
- a arte dos mostradores (`Painel_Instrumentos`, gerada no `mi_v2`), reduzida para 1024 px em `painel/painel_mb_fundo.png`.

Tudo num `.dae` pequeno e novo, `vehicles/g8_1800dd/g8dd_cabine_mb.dae` (2,3 MB). O `g8dd.dae` não mudou. O cluster foi girado do plano do mi5 (62° da horizontal) para o plano do cluster Scania (normal (0; 0,8; 0,6)), centrado entre os pivôs dos ponteiros Scania. Atrás dele fica uma placa escura (`g8dd_mb_fundo`) que tapa a abertura do painel.

**Como cada chassi pega o seu** (`gen_jbeam.py`, seção CABINE, no fim do arquivo):
- O volante e os ponteiros do Scania passaram do `g8dd_body` para a peça `g8dd_chassi_scania`, com as mesmas linhas. Nós e vigas não mudaram: as massas são as mesmas e o Scania fica igual.
- A peça `g8dd_chassi_mercedes` traz o volante Mercedes, na mesma moldura de nós do Scania (`sw0/swx/swy`), com o mesmo giro e multiplicador: ±475° no desenho, como o Scania. Traz também os 4 ponteiros, que usam a moldura `gs0/gsx/gsy` com o pivô em `baseTranslationGlobal`, e o cluster e a placa como flexbodies.
- O cluster Scania (material `g8dd_instrumental_scania_euro_6`: face, caixa e `g8dd_painel_tela`) fica fundido no `g8dd.dae`. No Mercedes ele some pelo `glowMap` da peça, que o troca pelo material invisível `g8dd_mb_oculto`. A electric `g8dd_chassi_mb` é ligada pelo `g8_painel.lua` quando a peça declara a seção `g8dd_painel_cfg`, e só a Mercedes declara. A moldura cinza (`g8dd_instrumentos_scania`), a coluna e as alavancas continuam as mesmas nos dois.
- Materiais novos num arquivo próprio, `cabine_mb.materials.json` (gerado pelo mesmo script). O `gen_materials.py` não mudou.

**Rodoviário, não urbano** (referência: manual de operação do O 500 RS/RSD, painel INS2010; ficha e notícias do O 500 RSD 2445 Euro 6):
- **Conta-giros do OM 460 LA:** saíram as faixas do urbano (verde 1.100–1.700, vermelha acima de 2.400). Entraram a verde econômica de 1.050 a 1.500 rpm (torque máximo de 1.100 a 1.400), a amarela do freio-motor de 1.500 a 2.150, a amarela e vermelha sobrepostas de 2.150 a 2.400 (risco de sobrerrotação, como no manual) e a vermelha acima de 2.400.
- **Indicador de combustível com ARLA 32** (o manual traz os dois no mesmo instrumento): 5 segmentos azuis, sempre cheios, porque o mod não simula ARLA.
- **Display central** (`painel/painel_mb_tela.html`, à mão): relógio, temperatura externa e a marcha do ZF TraXon. O câmbio do O 500 RSD 2445 é o "ZF TraXon de 12 marchas" nas notícias e na ficha; "PowerShift" não aparece, então o display escreve "TraXon", com A/M/R/N e a marcha, em laranja na troca. Mostra ainda os estágios do Intarder, 4 telas no Alt+O (consumo; ar comprimido com os circuitos 1 e 2, como o manômetro duplo do real; viagem; motor e freio, com Intarder e Top Brake), hodômetro, trip e os avisos. Ao ligar, mostra a estrela, "Mercedes-Benz" e "O 500 RSD 2445". Nada de "SCANIA" ou "Opticruise".
- **Luzes-espia** (`painel/painel_mb.html`, à mão), nas janelas da arte do mi5: setas, farol alto, freio de estacionamento, STOP, motor, freio auxiliar (retarder), pressão de ar baixa e ABS. Ao ligar a chave, todas acendem por 2 s.
- Ponteiros: velocidade de 0 a 130 km/h, rotação de 0 a 3.000 rpm, ar de 0 a 10 bar (`mainAirTank_pressureRelative`) e combustível. As escalas são as da arte do mi5.
- **O jogo lê textura HTML como linear**, sem decodificar sRGB. Na primeira tentativa, a face cinza-escura do mi5 saiu cinza-clara. O fundo agora é gravado já linearizado, e as cores desenhadas passam por um filtro sRGB → linear na própria página.
- Armadilha: o `max` de um prop limita **valor × multiplicador**, em graus, e não o valor da electric. Com `max` = 1, o ponteiro do diesel não se mexia; com 36,1, o velocímetro parava em 21 km/h.

**Testado no jogo isolado** (smallgrid):
- `parado`: 0 vigas quebradas nas 4 configs. O jitter é igual ao de antes: Scania vazio 0,001 m/s, lotado 0,043; Mercedes vazio 0,001, lotado 0,042.
- Captura da câmera do motorista no Scania: igual à de antes da mudança (volante, cluster e display).
- Volante Mercedes: ±475° no desenho, girando para os dois lados (entrada ±0,5).
- Andando, Mercedes a 63 km/h: velocímetro em 63, conta-giros em ~1.190 rpm, display em "A 10" e 67,9 l/100 km, combustível cheio e ar em 8,3 bar.
- Alt+O troca as telas. Setas, farol alto, freio de estacionamento e o aviso "FREIO ESTACIONAMENTO" andando acendem.
- `jbeam_check` com 0 erros e log do jogo sem erros. O gerador antigo reproduz o `g8dd.jbeam` do `main` byte a byte.

**Pendente / não testado:**
- A câmera do motorista não mudou. O aro do volante Mercedes (raio de 0,204 m, contra 0,219 do Scania) ainda cobre a parte de baixo do cluster, como no Scania.
- A coluna de direção e as alavancas ainda são as do Scania. O `mi_v2` tem a coluna do O 500 (`mi5_mat_022`), mas ela é feita para o volante a 20° do mi5.
- Econômetro (luzes de troca do manual) não foi feito. Não testei à noite de verdade (o `set_time_of_day` não escureceu o smallgrid), nem com volante ou gamepad de verdade.
- O ARLA 32 é decorativo. O display mostra "Circuito 1" e "Circuito 2" com a pressão do mesmo tanque.

## Arquivos do projeto

- `vehicles/g8_1800dd/`: o veículo que o jogo carrega.
- `_conversao_scripts/`: o pipeline de conversão. Os geradores e o que cada um produz estão no `CLAUDE.md`.
- `marcopolo-paradiso-g8-1800-dd-scania/`: o mod original do Proton, fora do git, usado só para gerar a malha de novo.
