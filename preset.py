"""Leitura e aplicacao de presets do Lightroom (.xmp) em lote.

O FotosFlow le os ajustes principais do arquivo .xmp do preset e aplica
em todas as fotos da pasta de uma vez - sem colar foto por foto.

Ajustes suportados (aproximacao fiel, nao e o motor da Adobe):
exposicao, contraste, realces, sombras, brancos, pretos, temperatura,
matiz, vibracao, saturacao, claridade, textura, nitidez e curva de tons.
Ajustes locais (mascara, pincel, HSL fino) sao ignorados.
"""
from __future__ import annotations

import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
from PIL import Image, ImageEnhance, ImageFilter

NS_CRS = "{http://ns.adobe.com/camera-raw-settings/1.0/}"


@dataclass
class Preset:
    nome: str = ""
    valores: dict[str, float] = field(default_factory=dict)
    curva: list[tuple[float, float]] = field(default_factory=list)

    def get(self, chave: str, padrao: float = 0.0) -> float:
        return self.valores.get(chave, padrao)


def ler_preset(caminho: Path) -> Preset:
    texto = caminho.read_text(encoding="utf-8", errors="ignore")
    preset = Preset(nome=caminho.stem)
    raiz = ET.fromstring(texto)
    for elem in raiz.iter():
        for chave, valor in elem.attrib.items():
            nome = chave.replace(NS_CRS, "")
            try:
                preset.valores[nome] = float(valor)
            except ValueError:
                pass
        if elem.tag == f"{NS_CRS}ToneCurvePV2012":
            for item in elem:
                if item.text and "," in item.text:
                    x, y = item.text.split(",", 1)
                    preset.curva.append((float(x), float(y)))
    # alguns packs guardam valores como elementos, nao atributos
    for nome in ("Exposure2012", "Contrast2012", "Highlights2012", "Shadows2012",
                 "Whites2012", "Blacks2012", "Temperature", "Tint",
                 "Vibrance", "Saturation", "Clarity2012", "Texture", "Sharpness"):
        if nome not in preset.valores:
            achado = re.search(rf"crs:{nome}[=>]\s*\"?([+-]?[\d.]+)", texto)
            if achado:
                preset.valores[nome] = float(achado.group(1))
    return preset


def _curva_tons(arr: np.ndarray, preset: Preset) -> np.ndarray:
    """Realces/sombras/brancos/pretos + curva do preset, via LUT."""
    x = np.linspace(0, 1, 256)
    y = x.copy()
    sombras = preset.get("Shadows2012") / 100.0
    realces = preset.get("Highlights2012") / 100.0
    pretos = preset.get("Blacks2012") / 100.0
    brancos = preset.get("Whites2012") / 100.0
    y += sombras * 0.35 * (1 - x) ** 2 * x * 4 * 0.25
    y += realces * 0.35 * x ** 2 * (1 - x) * 4 * 0.25
    y += pretos * 0.15 * (1 - x) ** 3
    y += brancos * 0.15 * x ** 3
    if len(preset.curva) >= 2:
        xs = np.array([p[0] for p in preset.curva]) / 255.0
        ys = np.array([p[1] for p in preset.curva]) / 255.0
        y = np.interp(y, xs, ys)
    lut = np.clip(y, 0, 1) * 255
    return lut[np.clip(arr, 0, 255).astype(np.uint8)]


def aplicar_preset(img: Image.Image, preset: Preset, forca: float = 1.0) -> Image.Image:
    """Aplica o preset com forca de 0 a 1 (1 = preset inteiro)."""
    original = np.asarray(img).astype(np.float32)
    arr = original.copy()

    # temperatura/matiz: desloca canais de forma suave
    temp = preset.get("Temperature")
    if temp:  # Kelvin absoluto nos presets; 5500 e neutro aproximado
        desvio = np.clip((temp - 5500) / 5500, -0.4, 0.4)
        arr[..., 0] *= 1 + desvio * 0.5
        arr[..., 2] *= 1 - desvio * 0.5
    matiz = preset.get("Tint") / 150.0
    arr[..., 1] *= 1 - matiz * 0.15

    # exposicao em EV
    arr *= 2 ** preset.get("Exposure2012")
    arr = np.clip(arr, 0, 255)
    arr = _curva_tons(arr, preset)

    resultado = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    contraste = 1 + preset.get("Contrast2012") / 100.0 * 0.6
    resultado = ImageEnhance.Contrast(resultado).enhance(contraste)
    cor = 1 + (preset.get("Saturation") / 100.0 * 0.8
               + preset.get("Vibrance") / 100.0 * 0.5)
    resultado = ImageEnhance.Color(resultado).enhance(max(cor, 0.0))

    claridade = preset.get("Clarity2012") + preset.get("Texture") * 0.5
    if claridade:
        resultado = resultado.filter(
            ImageFilter.UnsharpMask(radius=8, percent=int(claridade * 1.2), threshold=0))
    nitidez = preset.get("Sharpness")
    if nitidez:
        resultado = resultado.filter(
            ImageFilter.UnsharpMask(radius=2, percent=int(nitidez * 1.5), threshold=2))

    if forca < 1.0:
        misturado = original * (1 - forca) + np.asarray(resultado).astype(np.float32) * forca
        resultado = Image.fromarray(np.clip(misturado, 0, 255).astype(np.uint8))
    return resultado
