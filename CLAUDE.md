# G8 1800 DD: regras para o Claude Code

Mod do Marcopolo Paradiso G8 1800 DD 6x2, com chassi Scania ou Mercedes-Benz, para o BeamNG.drive. A raiz do repositório é a pasta do mod, `mods/unpacked/G8 1800 DD`. O remoto é `github.com/joao-gui452/G8-1800-DD`, na branch `main`. O README explica o repo para quem chega. Este arquivo tem só as regras de trabalho.

## Fluxo e git
- Use a skill `beamng-mod` em qualquer alteração: worktree e branch `tarefa/<id>` em `C:\tmp\mt`, teste no jogo isolado e entrega por commit na branch. O usuário revisa e mescla no `main`. Ninguém commita no `main` nem faz push.
- Sem Git LFS, de propósito (veja o `.gitattributes`). O `g8dd.dae` tem ~78 MB, e cada versão nova custa ~17 MB comprimida no histórico. Não regenere o `.dae` sem necessidade. Se ele passar de 100 MB, o GitHub recusa o push.
- Fora do git: `marcopolo-paradiso-g8-1800-dd-scania/` (o mod original do Proton, de terceiros, fonte do `.dae`) e `_build/` (saídas do Blender). Num worktree, essas pastas só existem se forem trazidas com `--ligar`/`--incluir`.

## Arquivos gerados: mude o gerador, não o arquivo
Todos ficam em `_conversao_scripts/`. Rode da raiz, com o Python do Blender (`PY="C:/Program Files/Blender Foundation/Blender 4.5/4.5/python/bin/python.exe"`; o `python` do sistema é um atalho da Store):

| Saída em `vehicles/g8_1800dd/` | Comando |
|---|---|
| `g8dd.jbeam`, `g8dd_suspension.jbeam`, `g8dd_powertrain.jbeam`, `g8dd_skins.jbeam` | `"$PY" -I _conversao_scripts/gen_jbeam.py _conversao_scripts/mesh_meta.json _conversao_scripts/opacity_jobs_glow.json vehicles/g8_1800dd g8_1800dd` |
| `main.materials.json`, `skin.materials.json` (+ `_conversao_scripts/opacity_jobs*.json`) | `"$PY" -I _conversao_scripts/gen_materials.py _conversao_scripts/mesh_meta.json vehicles/g8_1800dd g8_1800dd _conversao_scripts/opacity_jobs.json` |
| `g8dd_cabine_mb.dae` (volante, ponteiros e cluster Mercedes), `cabine_mb.materials.json`, `painel/painel_mb_fundo.png`, `painel/painel_mb_geo.js`, `textures/mb_volante.color.png` + `_conversao_scripts/cabine_mb.json` (lido pelo `gen_jbeam.py`, rode antes dele) | `blender -b --factory-startup --python _conversao_scripts/gen_cabine_mb.py -- <pasta do mi_v2> vehicles/g8_1800dd` (só lê o `mi_v2`; sem o Blender, `"$PY" -I` refaz tudo menos as duas texturas) |
| `g8dd.dae`, `mesh_meta.json`, build `.blend` | `blender -b --factory-startup --python _conversao_scripts/build_mesh.py -- _conversao_scripts/build_cfg.json` |
| `g8dd_espelhos.dae` (vidro dos retrovisores) + `_conversao_scripts/espelhos.json` (lido pelo `gen_jbeam.py`, rode antes dele) | `"$PY" -I _conversao_scripts/gen_espelhos_dae.py "marcopolo-paradiso-g8-1800-dd-scania/CDO Marcopolo Paradiso G8 1800 DD SCANIA EURO 6/modelo/G8 Scania Princesa.3ds" vehicles/g8_1800dd` |
| `g8dd_luzes.dae` (DRL, setas, ré, freio e laterais que o PBSU só desenhava como sprite), `luzes.materials.json`, `textures/luz_*.data.png` + `_conversao_scripts/luzes.json` (lido pelo `gen_jbeam.py`, rode antes dele) | `blender -b --factory-startup --python _conversao_scripts/gen_luzes.py -- vehicles/g8_1800dd` (lê as faces das lanternas do `g8dd.dae`) |
| `textures/*_o.data.png` | `blender -b --python _conversao_scripts/gen_opacity.py -- <jobs.json>` |
| `g8dd_painel.dae` (display e luzes-espia que faltam no painel) | `"$PY" -I _conversao_scripts/gen_painel_dae.py "marcopolo-paradiso-g8-1800-dd-scania/CDO Marcopolo Paradiso G8 1800 DD SCANIA EURO 6/modelo/G8 Scania Princesa.3ds" vehicles/g8_1800dd/g8dd_painel.dae` (precisa do mod original) |
| `g8dd_central.dae` (tela da central multimídia) | `"$PY" -I _conversao_scripts/gen_central_dae.py "marcopolo-paradiso-g8-1800-dd-scania/CDO Marcopolo Paradiso G8 1800 DD SCANIA EURO 6/modelo/G8 Scania Princesa.3ds" vehicles/g8_1800dd/g8dd_central.dae` (precisa do mod original) |

No `gen_jbeam.py`, os dados reais (massas-alvo, cargas por eixo, áreas das bolsas, barras estabilizadoras, esterço, `STEER_TRIM`) são constantes no topo; pesos dos nós da carroceria e pressões das bolsas são calculados no fim (MASS TRIM). Depois de mexer em massa, eixo ou direção, meça de novo a reta nos dois filtros e o freio: `STEER_TRIM` e `$toe_F` foram ajustados no jogo.

Os controladores em `vehicles/g8_1800dd/lua/controller/`, o `g8_1800dd.interaction.json` e o `inputmaps/keyboard.json` são editados à mão, não gerados:
- `g8_nivel.lua`: altura da suspensão e ajoelhar;
- `g8_retarder.lua`;
- `g8_painel.lua`: computador de bordo; manda os dados para `vehicles/g8_1800dd/painel/painel.html`, também editado à mão. Essa página é a textura `@g8dd_painel` da face inteira do painel (material `g8dd_instrumental_scania_euro_6`) e desenha nas coordenadas do UV da imagem 2048×1024 do painel;
- `g8_central.lua`: central multimídia; mapa do jogo (o navegador `navigator-class.js` das telas do ETK 800/Vivace), posição, rumo e rota do GPS para `vehicles/g8_1800dd/central/central.html` (textura `@g8dd_central`, 800×500), também editado à mão;
- `shiftLogic-g8_opticruise.lua`: cópia da lógica automática do jogo (BeamNG 0.40) com o pulo de marchas, nos blocos marcados `G8:`. Se o jogo mudar o `shiftLogic/automaticGearbox.lua` original, refaça a cópia e reaplique esses blocos.

## Dois chassis (slot `g8dd_chassi`)
O main tem o slot `g8dd_chassi`, com as peças `g8dd_chassi_scania` (padrão) e `g8dd_chassi_mercedes`, geradas na seção CHASSI do `gen_jbeam.py`. Cada peça traz os slots de motor e câmbio do seu chassi e a variável `$relDif` (relação do diferencial, usada no eixo de tração). Os slots do Scania mantêm os nomes antigos (`g8dd_engine`, `g8dd_transmission`); os do Mercedes são `g8dd_engine_mb`/`g8dd_transmission_mb`. As peças do Mercedes são cópias das do Scania (`copy.deepcopy`) com os dados trocados: mudou motor, câmbio, retarder ou vehicleController do Scania, confira se o Mercedes deve acompanhar. Carroceria, eixos, suspensão, tanque e massas são comuns; as configs do Scania não podem mudar de comportamento com mudanças só do Mercedes. Volante e ponteiros de cada chassi são `props` da peça de chassi (seção CABINE do `gen_jbeam.py`, com os nós `sw`/`gs`/`gr` do body). A peça Mercedes traz o volante e o cluster do `mi_v2` e esconde o cluster Scania pelo `glowMap` (electric `g8dd_chassi_mb`, ligada pelo `g8_painel.lua` quando a peça declara a seção `g8dd_painel_cfg`). No Mercedes o `g8_painel.lua` manda os dados para `painel/painel_mb.html` (face do cluster, `@g8dd_painel_mb`) e `painel/painel_mb_tela.html` (display, `@g8dd_painel_mb_tela`), editados à mão; o jogo lê textura HTML como linear, por isso essas páginas passam as cores por um filtro sRGB → linear. Rodas e logos de cada chassi ainda não existem; o plano está no LEIA-ME ("Chassi Scania e Mercedes-Benz").

Em 15/11/2026 o `gen_materials.py` reproduzia byte a byte os materiais, e o `gen_jbeam.py` reproduzia o `g8dd.jbeam` do `main` só depois de corrigir um merge feito à mão (faltava uma vírgula nos flexbodies). Confira isso de novo antes de mexer: se não reproduzir mais, alguém editou à mão.

## Caminhos quebrados
- `build_cfg.json` tem caminhos absolutos. Os de `model`, `tex_dir`, `skin_dir` e `lights_script` apontam para o mod original, e `veh_dir` aponta para o **mod real**. Já `alpha_json`, `meta_out` e `blend_out` apontam para a scratchpad de uma sessão antiga, que não existe mais. Antes de rodar o `build_mesh.py`, faça uma cópia do cfg com `veh_dir` no worktree, `alpha_json` = `_conversao_scripts/tex_alpha.json`, `meta_out` = `_conversao_scripts/mesh_meta.json` e `blend_out` em `_build/`.
- O `.blend` de build da conversão original se perdeu junto com a scratchpad. Para editar a malha, gere de novo pelo `build_mesh.py`.

## Verificação
`jbeam_check.py` da skill, `_conversao_scripts/physcheck.py vehicles/g8_1800dd g8_1800dd` (estabilidade a 2000 Hz) e `selfcol_check.py vehicles/g8_1800dd`. No jogo, os testes da skill. Mudança no jbeam vale para todas as configs.
