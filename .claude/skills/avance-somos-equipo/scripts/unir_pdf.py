#!/usr/bin/env python3
"""Une las fichas JPG/PNG de estaciones en un solo PDF (una por página, en orden de nombre de archivo).
Uso: python3 unir_pdf.py <salida.pdf> <img1> <img2> ...
"""
import sys
from PIL import Image
out, imgs = sys.argv[1], sorted(sys.argv[2:])
pages = [Image.open(p).convert('RGB') for p in imgs]
pages[0].save(out, save_all=True, append_images=pages[1:], resolution=150)
print(out, len(pages), 'páginas')
