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

## Arquivos do projeto

- `vehicles/g8_1800dd/`: o veículo que o jogo carrega.
- `_conversao_scripts/`: o pipeline de conversão. Os geradores e o que cada um produz estão no `CLAUDE.md`.
- `marcopolo-paradiso-g8-1800-dd-scania/`: o mod original do Proton, fora do git, usado só para gerar a malha de novo.
