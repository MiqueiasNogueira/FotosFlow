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


@dataclass
class Ajustes:
    intensidade: float = 1.0   # 0.0 a 2.0 - quanto o programa mexe
    cor: float = 1.08          # saturacao
    contraste: float = 1.05
    nitidez: float = 1.15
    qualidade_jpeg: int = 92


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


def editar(img: Image.Image, ajustes: Ajustes) -> Image.Image:
    img = _balanco_de_branco(img, ajustes.intensidade)
    img = _exposicao_automatica(img, ajustes.intensidade)
    img = ImageEnhance.Contrast(img).enhance(ajustes.contraste)
    img = ImageEnhance.Color(img).enhance(ajustes.cor)
    img = img.filter(ImageFilter.UnsharpMask(radius=2, percent=int(60 * ajustes.nitidez), threshold=3))
    return img


def processar_pasta(pasta: Path, ajustes: Ajustes, progresso=None) -> tuple[int, list[str]]:
    """Edita todas as fotos da pasta para <pasta>/editadas. Retorna (ok, erros)."""
    fotos = listar_fotos(pasta)
    saida = pasta / "editadas"
    saida.mkdir(exist_ok=True)
    erros: list[str] = []
    ok = 0
    for i, foto in enumerate(fotos, 1):
        try:
            img = editar(abrir_imagem(foto), ajustes)
            destino = saida / (foto.stem + ".jpg")
            img.save(destino, "JPEG", quality=ajustes.qualidade_jpeg)
            ok += 1
        except Exception as exc:  # nao para o lote por causa de uma foto
            erros.append(f"{foto.name}: {exc}")
        if progresso:
            progresso(i, len(fotos), foto.name)
    return ok, erros
