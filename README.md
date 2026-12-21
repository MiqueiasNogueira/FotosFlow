# FotosFlow

Aplicativo simples para editar fotos em massa no notebook: você seleciona a
pasta, ele corrige iluminação, balanço de branco, contraste, cor e nitidez
de todas as fotos de uma vez e salva o resultado em uma subpasta `editadas/`.
Os arquivos originais nunca são alterados.

Sem IA paga e sem internet: é matemática de imagem (histograma), roda
offline e de graça.

## Como rodar

Pré-requisito: Python 3.11 ou mais novo.

```bash
git clone https://github.com/MiqueiasNogueira/FotosFlow.git
cd FotosFlow
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python fotosflow.py
```

Isso abre a telinha: **Selecionar pasta** → ajuste a **intensidade**
(1.0 é o padrão) → **Editar fotos**. O resultado aparece em
`<sua pasta>/editadas/`, em JPEG, separado em duas pastas:

- `editadas/fotos prontas/` — fotos editadas e nítidas, prontas para usar.
- `editadas/para revisar/` — fotos detectadas como borradas/sem foco.
  Elas também são editadas e recebem uma nitidez extra para parecerem
  menos borradas, mas ficam separadas para você conferir uma a uma.

Também dá para rodar direto no terminal, sem janela:

```bash
python fotosflow.py --pasta ~/Fotos/evento --intensidade 1.0
```

## Preset do Lightroom em lote

Na janela, use **Selecionar preset (.xmp)** e escolha um preset do
Lightroom: ele é aplicado em todas as fotos da pasta de uma vez, sem
copiar e colar foto por foto. No terminal:

```bash
python fotosflow.py --pasta ~/Fotos/culto --preset ~/presets/meu-estilo.xmp
```

Use `--forca-preset 0.7` para aplicar o preset mais suave (0 a 1).
São lidos os ajustes principais: exposição, contraste, realces, sombras,
brancos, pretos, temperatura, matiz, vibração, saturação, claridade,
textura, nitidez e curva de tons. É uma aproximação fiel do preset, não
o motor da Adobe: ajustes locais (máscara, pincel) são ignorados, e o
resultado pode variar um pouco em relação ao Lightroom. Presets em
formato `.dng` não são lidos aqui; use a versão `.xmp` do pack.

## Formatos

- JPEG, PNG, WebP, BMP, TIFF: funciona direto.
- RAW (CR2, CR3, NEF, ARW, DNG etc.): instale o suporte opcional com
  `pip install rawpy` dentro do mesmo ambiente virtual.

## Dicas

- Agrupe fotos da mesma luz/evento na mesma pasta: o ajuste automático
  acerta mais quando as fotos são parecidas.
- Intensidade menor (0.5) = edição mais suave; maior (1.5) = mais forte.
- Confira o resultado antes de apagar qualquer original.
- Foto tirada com a câmera de lado (retrato): o FotosFlow lê a orientação
  gravada pela câmera (EXIF) e já entrega a foto em pé, sem perda de
  qualidade. Se a câmera estiver com a rotação automática desligada, a
  foto vem sem essa marcação e o programa não tem como adivinhar o lado
  certo — nesse caso, ative a rotação automática no menu da câmera.

## Estrutura

- `fotosflow.py` — janela (Tkinter) e modo terminal
- `editor.py` — núcleo da edição automática
- `preset.py` — leitura e aplicação de preset .xmp em lote
- `PROMPT_ANTIGRAVITY.md` — prompt pronto para refinar o projeto no Antigravity
