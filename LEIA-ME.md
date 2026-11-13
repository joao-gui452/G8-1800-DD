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

## Arquivos do projeto

- `vehicles/g8_1800dd/`: o veículo que o jogo carrega.
- `_conversao_scripts/`: o pipeline de conversão. Os geradores e o que cada um produz estão no `CLAUDE.md`.
- `marcopolo-paradiso-g8-1800-dd-scania/`: o mod original do Proton, fora do git, usado só para gerar a malha de novo.
