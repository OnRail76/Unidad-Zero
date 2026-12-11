#!/bin/sh
# Instrucciones y atlas en PDF (desde la raíz del banco, con los cuatro juegos ya compilados).
# Uso: sh tools/docs/hacer_docs.sh ruta/de/la/caratula.png
set -e
mkdir -p build/docs/shots build/docs/img
python3 tools/docs/shots.py
python3 - <<'PY'
from PIL import Image
im=Image.open('build/galeria_zx.png').convert('RGB')
X=[16,544,1072]; Y=[44,468,892]
for i,n in enumerate(['title','ph1','ph2','ph3','ph4','ph5','boss1','boss5','victory']):
    im.crop((X[i%3],Y[i//3],X[i%3]+512,Y[i//3]+384)).save('build/docs/shots/zx_%s.png'%n)
PY
python3 tools/docs/art.py
python3 -c "from PIL import Image; Image.open('$1').convert('RGB').save('build/docs/caratula.jpg', quality=90)"
python3 tools/docs/manual.py build/docs/caratula.jpg build/docs/UnidadZero_Instrucciones.pdf
python3 tools/docs/atlas.py build/docs/UnidadZero_Atlas.pdf build/docs/caratula.jpg
