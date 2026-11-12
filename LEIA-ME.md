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

## Arquivos do projeto

- `vehicles/g8_1800dd/`: o veículo que o jogo carrega.
- `_conversao_scripts/`: o pipeline de conversão. Os geradores e o que cada um produz estão no `CLAUDE.md`.
- `marcopolo-paradiso-g8-1800-dd-scania/`: o mod original do Proton, fora do git, usado só para gerar a malha de novo.
