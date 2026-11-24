# Marcopolo Paradiso G8 1800 DD (Scania e Mercedes-Benz) para BeamNG.drive

Mod do ônibus rodoviário de dois andares **Marcopolo Paradiso G8 1800 DD** com chassi **Scania K 450 6x2** ou **Mercedes-Benz O 500 RSD 2445 6x2** (slot **Chassi**), para o BeamNG.drive 0.39 ou mais novo. É uma conversão não oficial do mod do Proton Bus Simulator (créditos no fim desta página). Modelo 3D, texturas e pinturas vieram desse mod. A física (jbeam), os materiais e o pipeline de conversão foram feitos neste projeto.

No jogo, o ônibus aparece em **Marcopolo → Paradiso G8 1800 DD**.

| Config (`.pc`) | Nome no jogo | Resumo |
|---|---|---|
| `princesa.pc` | Princesa Scania K 450 6x2 Opticruise | Scania DC13, 450 cv / 2.350 Nm, câmbio Opticruise automatizado de 12 marchas, retarder, pintura Princesa |
| `princesa_lotado.pc` | Princesa Scania K 450 6x2 Opticruise (lotado) | A mesma, com passageiros e bagagem (21,5 t) |
| `princesa_mercedes.pc` | Princesa Mercedes-Benz O 500 RSD 2445 6x2 TraXon | Mercedes-Benz OM 460 LA, 449 cv / 2.200 Nm, câmbio ZF TraXon automatizado de 12 marchas, Intarder |
| `princesa_mercedes_lotado.pc` | Princesa Mercedes-Benz O 500 RSD 2445 6x2 TraXon (lotado) | A mesma, com passageiros e bagagem (21,5 t) |

Por enquanto os dois chassis usam o mesmo modelo 3D (rodas, cubos e painel são os do Scania do mod original). Os 3D próprios do Mercedes ainda vão chegar.

Há 10 pinturas (9 da Princesa e a `base 6x2`), que podem ser trocadas no slot **Pintura**.

## Situação: em reforma

Esta é a primeira conversão automática, e ela ainda tem problemas sérios:

- **Motor e câmbio:** os números não batem com o Scania real.
- **Vidros:** têm defeitos visuais.
- **Cabine do motorista:** não dá para dirigir pela visão interna.

Cada correção chega ao `main` por uma branch própria. O que mudou e os números medidos antes e depois ficam no [LEIA-ME.md](LEIA-ME.md).

## Instalar a partir do GitHub

O repositório **não usa Git LFS**: o maior arquivo, `g8dd.dae` (~78 MB), cabe no limite de 100 MB do GitHub. Funciona tanto o clone quanto o *Code → Download ZIP*.

```
cd "%LOCALAPPDATA%\BeamNG\BeamNG.drive\current\mods\unpacked"
git clone https://github.com/joao-gui452/MARCOPOLO-G8-Beamng.Drive-mod.git "G8 1800 DD"
```

Pelo ZIP, extraia a pasta para dentro de `mods\unpacked\` e renomeie para `G8 1800 DD`. O jogo carrega o mod com qualquer nome de pasta, mas os scripts de conversão esperam esse nome. Abra o jogo e, se precisar, ative o mod no Gerenciador de Mods.

## O que tem neste repositório

```
G8 1800 DD/                          ← a raiz do repositório É a pasta do mod
├── vehicles/g8_1800dd/              ← o que o jogo carrega
│   ├── g8dd.jbeam                   main, carroceria, câmeras, luzes       (GERADO)
│   ├── g8dd_suspension.jbeam        eixos, rodas, diferencial              (GERADO)
│   ├── g8dd_powertrain.jbeam        motor, câmbio, tanque                  (GERADO)
│   ├── g8dd_skins.jbeam             pinturas                               (GERADO)
│   ├── g8dd.dae                     modelo 3D                              (GERADO no Blender)
│   ├── main.materials.json, skin.materials.json                            (GERADOS)
│   ├── textures/                    texturas (potência de 2) e mapas de opacidade
│   └── princesa.pc, info*.json, *.jpg   configuração e miniaturas
├── _conversao_scripts/              ← pipeline de conversão (Python; alguns rodam no Blender)
├── LEIA-ME.md                       histórico de cada mudança, com os números medidos
├── CLAUDE.md                        regras que o Claude Code lê em toda sessão
├── .gitattributes                   binários sem conversão de fim de linha
└── .gitignore
```

**Fica fora do git**, só no disco de quem trabalha no mod: `marcopolo-paradiso-g8-1800-dd-scania/`, o mod original do Proton (modelo `.3ds`, texturas, sons e scripts, ~70 MB, de terceiros), e `_build/`, com as saídas intermediárias do Blender. O mod roda sem eles. Só a regeneração do `.dae` precisa do mod original.

## Como o mod é editado

Quase tudo em `vehicles/g8_1800dd/` sai dos scripts de `_conversao_scripts/`. **Mudou um arquivo gerado? Mude o gerador e gere de novo.** A próxima execução apaga qualquer edição feita à mão.

| Arquivo | Gerador |
|---|---|
| os 4 `.jbeam` | `gen_jbeam.py` (Python puro) |
| `main.materials.json`, `skin.materials.json`, `opacity_jobs*.json` | `gen_materials.py` (Python puro) |
| `g8dd.dae`, `mesh_meta.json` | `build_mesh.py` (Blender, lê o `.3ds` do mod original) |
| `textures/*_o.data.png` | `gen_opacity.py` (Blender) |
| texturas fora de potência de 2 | `resize_pot.py` (Blender) |
| `default.jpg`, `princesa.jpg` | `render_thumb.py` (Blender) |
| `g8dd_cabine_mb.dae`, `cabine_mb.materials.json`, `painel/painel_mb_fundo.png`, `painel/painel_mb_geo.js`, `textures/mb_volante.color.png` (volante e painel do chassi Mercedes) | `gen_cabine_mb.py` (Blender, lê o mod `mi_v2`) |

Gerar o jbeam de novo, a partir da raiz do repositório:

```
"C:\Program Files\Blender Foundation\Blender 4.5\4.5\python\bin\python.exe" -I _conversao_scripts\gen_jbeam.py _conversao_scripts\mesh_meta.json _conversao_scripts\opacity_jobs_glow.json vehicles\g8_1800dd g8_1800dd
```

O `python` do Windows nesta máquina é um atalho da Microsoft Store, por isso o comando usa o Python do Blender. Os scripts que importam `bpy` rodam com `blender.exe -b --factory-startup --python <script> -- <argumentos>`.

### Verificação
- `physcheck.py <pasta do veículo> g8_1800dd`: estabilidade numérica de nós e vigas (a física do jogo roda a 2000 Hz).
- `selfcol_check.py <pasta do veículo>`: nós colidindo com triângulos já no spawn.
- `validate.py <pasta do veículo> <common.zip do jogo>`: malhas, materiais, texturas e slots referenciados.
- No jogo: spawn sem vigas quebradas, e depois os testes de reta, curva, troca de faixa e freio da skill `beamng-mod`.

## Trabalho com o Claude Code

O [`CLAUDE.md`](CLAUDE.md) traz as regras que o Claude Code lê em toda sessão: o que é gerado, os comandos, os caminhos que estão quebrados e as regras do git. Cada tarefa é feita numa branch `tarefa/<id>`, e quem mescla no `main` é o dono do repositório.

## Créditos

Do mod original do Proton Bus Simulator, *CDO Marcopolo Paradiso G8 1800 DD SCANIA EURO 6*:

- Modelagem geral: **Possato Jr**
- Conversão, remodelagem, retexturização e otimização 3D: **DOIDIN MODS**
- Edição 6x2 e conversão: **Lucca Oliveira (LC3D Mods)**
- Chassi (rodas, volante, botões etc.): **EdsonV12**
- Sons: **Carlos Reis (CR3D)** e **Edson Antônio (EdsonV12)**
- Pinturas: **Pedro Fernandes (Skins PBSU/R)**

Volante e painel do chassi Mercedes-Benz: copiados do mod **Millenium V O 500 U** (`mi_v2`) do mesmo autor deste repositório. Naquele mod, o modelo veio de um `.blend` de terceiros cujos caminhos de textura citam **P3D Edits** e **LFD**; a textura do volante (com a estrela recortada de uma foto do volante Mercedes do OMSI) e a arte dos mostradores foram refeitas no projeto `mi_v2`.

O modelo 3D, as texturas e as pinturas continuam sendo dos autores acima. Este repositório é uma conversão de fã, sem fins comerciais.
