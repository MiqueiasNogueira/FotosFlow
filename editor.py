"""FotosFlow - nucleo de edicao automatica em massa.

Ajustes simples e seguros, sem IA paga:
- exposicao automatica pelo histograma (percentis)
- balanco de branco (gray-world suave)
- contraste e cor suaves
- nitidez leve
Nunca sobrescreve o original: salva em uma pasta de saida.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

EXTENSOES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
EXTENSOES_RAW = {".cr2", ".cr3", ".nef", ".arw", ".dng", ".orf", ".rw2", ".raf"}


PASTA_PRONTAS = "fotos prontas"      # editadas e nitidas
PASTA_REVISAR = "para revisar"       # editadas, mas detectadas como borradas


@dataclass
class Ajustes:
    intensidade: float = 1.0   # 0.0 a 2.0 - quanto o programa mexe
    cor: float = 1.08          # saturacao
    contraste: float = 1.05
    nitidez: float = 1.15
    qualidade_jpeg: int = 92
    limite_nitidez: float = 80.0  # abaixo disso a foto e considerada borrada
    preset: object = None         # Preset do Lightroom (.xmp) ou None
    forca_preset: float = 1.0     # 0 a 1


def listar_fotos(pasta: Path, incluir_raw: bool = True) -> list[Path]:
    exts = EXTENSOES | (EXTENSOES_RAW if incluir_raw else set())
    return sorted(p for p in pasta.iterdir() if p.is_file() and p.suffix.lower() in exts)


def abrir_imagem(caminho: Path) -> Image.Image:
    if caminho.suffix.lower() in EXTENSOES_RAW:
        import rawpy  # opcional: pip install rawpy

        with rawpy.imread(str(caminho)) as raw:
            rgb = raw.postprocess(use_camera_wb=True, no_auto_bright=False)
        return Image.fromarray(rgb)
    img = Image.open(caminho)
    img = ImageOps.exif_transpose(img)
    return img.convert("RGB")


def _exposicao_automatica(img: Image.Image, intensidade: float) -> Image.Image:
    arr = np.asarray(img).astype(np.float32)
    cinza = arr.mean(axis=2)
    baixo, alto = np.percentile(cinza, [1, 99])
    if alto - baixo < 10:
        return img
    # estica a faixa util de luz, com forca controlada pela intensidade
    alvo_baixo = baixo * (1 - 0.7 * intensidade)
    alvo_alto = 255 - (255 - alto) * (1 - 0.7 * intensidade)
    escala = (alvo_alto - alvo_baixo) / max(alto - baixo, 1.0)
    arr = (arr - baixo) * escala + alvo_baixo
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def _balanco_de_branco(img: Image.Image, intensidade: float) -> Image.Image:
    arr = np.asarray(img).astype(np.float32)
    medias = arr.reshape(-1, 3).mean(axis=0)
    media_geral = medias.mean()
    if media_geral <= 0:
        return img
    ganhos = 1 + (media_geral / np.maximum(medias, 1.0) - 1) * 0.6 * intensidade
    ganhos = np.clip(ganhos, 0.8, 1.25)  # correcao suave, sem exagero
    arr = arr * ganhos
    return Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))


def medir_nitidez(img: Image.Image) -> float:
    """Mede o detalhe fino (bordas) da foto. Maior = mais focada.

    Variancia do laplaciano numa copia reduzida, para a medida nao
    depender do tamanho original da foto.
    """
    copia = img.convert("L")
    if copia.width > 800:
        copia = copia.resize((800, max(1, int(copia.height * 800 / copia.width))))
    a = np.asarray(copia).astype(np.float32)
    if a.shape[0] < 3 or a.shape[1] < 3:
        return 0.0
    lap = -4 * a[1:-1, 1:-1] + a[:-2, 1:-1] + a[2:, 1:-1] + a[1:-1, :-2] + a[1:-1, 2:]
    return float(lap.var())


def editar(img: Image.Image, ajustes: Ajustes, borrada: bool = False) -> Image.Image:
    if ajustes.preset is not None:
        from preset import aplicar_preset

        img = aplicar_preset(img, ajustes.preset, ajustes.forca_preset)
    img = _balanco_de_branco(img, ajustes.intensidade)
    img = _exposicao_automatica(img, ajustes.intensidade)
    img = ImageEnhance.Contrast(img).enhance(ajustes.contraste)
    img = ImageEnhance.Color(img).enhance(ajustes.cor)
    if borrada:
        # tentativa de resgate sem IA: nitidez bem mais forte nas bordas
        # que sobraram. Ajuda foto levemente tremida; nao inventa detalhe.
        img = img.filter(ImageFilter.UnsharpMask(radius=3, percent=180, threshold=1))
        img = img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=90, threshold=2))
    else:
        img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=int(60 * ajustes.nitidez), threshold=3))
    return img


def processar_pasta(pasta: Path, ajustes: Ajustes, progresso=None) -> tuple[int, int, list[str]]:
    """Edita todas as fotos da pasta.

    Nitidas vao para <pasta>/editadas/fotos prontas; as detectadas como
    borradas recebem nitidez extra e vao para <pasta>/editadas/para revisar.
    Retorna (prontas, para_revisar, erros).
    """
    fotos = listar_fotos(pasta)
    prontas_dir = pasta / "editadas" / PASTA_PRONTAS
    revisar_dir = pasta / "editadas" / PASTA_REVISAR
    prontas_dir.mkdir(parents=True, exist_ok=True)
    revisar_dir.mkdir(parents=True, exist_ok=True)
    erros: list[str] = []
    prontas = revisar = 0
    for i, foto in enumerate(fotos, 1):
        try:
            original = abrir_imagem(foto)
            borrada = medir_nitidez(original) < ajustes.limite_nitidez
            img = editar(original, ajustes, borrada=borrada)
            destino = (revisar_dir if borrada else prontas_dir) / (foto.stem + ".jpg")
            img.save(destino, "JPEG", quality=ajustes.qualidade_jpeg)
            if borrada:
                revisar += 1
            else:
                prontas += 1
        except Exception as exc:  # nao para o lote por causa de uma foto
            erros.append(f"{foto.name}: {exc}")
        if progresso:
            progresso(i, len(fotos), foto.name)
    return prontas, revisar, erros
