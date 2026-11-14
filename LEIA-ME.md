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
- A térmica do motor (radiador, ventoinha, aquecimento pelo retarder) continua desligada.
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

## Arquivos do projeto

- `vehicles/g8_1800dd/`: o veículo que o jogo carrega.
- `_conversao_scripts/`: o pipeline de conversão. Os geradores e o que cada um produz estão no `CLAUDE.md`.
- `marcopolo-paradiso-g8-1800-dd-scania/`: o mod original do Proton, fora do git, usado só para gerar a malha de novo.
