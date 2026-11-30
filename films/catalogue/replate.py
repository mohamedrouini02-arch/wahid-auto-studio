"""Put a WAHID AUTO plate over each dealer / registration plate.
python replate.py  -> reads plate_quads.json (corners as fractions of the photo), writes ../../catalogue-wa/<car>/<n>.jpg
(every photo of every listed car is copied there, so jobs can point at one folder) and crops to check in $CHECK."""
import json, os, glob, shutil, cv2, numpy as np
from PIL import Image, ImageDraw, ImageFont
HERE = os.path.dirname(os.path.abspath(__file__)); SRC = os.environ.get('SRC', os.path.join(HERE, '../../catalogue')); DST = os.environ.get('DST', os.path.join(HERE, '../../catalogue-wa'))
Q = json.load(open(os.path.join(HERE, os.environ.get('QUADS', 'plate_quads.json')))); CHECK = os.environ.get('CHECK')
def plate(w=1040, h=220):
    im = Image.new('RGB', (w, h), (246, 247, 245)); d = ImageDraw.Draw(im)
    d.rounded_rectangle([6, 6, w - 7, h - 7], 22, outline=(20, 24, 22), width=10)
    f = ImageFont.truetype(os.path.join(HERE, 'assets/jost.woff2'), 132); f.set_variation_by_axes([600])
    t = 'WAHID AUTO'; bb = d.textbbox((0, 0), t, font=f); tw, th = bb[2] - bb[0], bb[3] - bb[1]
    d.text(((w - tw) / 2 - bb[0] + 30, (h - th) / 2 - bb[1]), t, font=f, fill=(14, 18, 16))
    d.rectangle([34, 40, 74, h - 40], fill=(63, 156, 127))   # green band on the left like a Korean plate's flag
    return cv2.cvtColor(np.array(im), cv2.COLOR_RGB2BGR)
P = plate()
cars = sorted({k.split('/')[0] for k in Q} | ({os.path.basename(p)[:-5] for p in glob.glob(os.path.join(HERE, 'jobs/*.json'))} if 'QUADS' not in os.environ else set()))
for car in cars:
    os.makedirs(os.path.join(DST, car), exist_ok=True)
    for f in sorted(glob.glob(os.path.join(SRC, car, '*.jpg'))):
        n = os.path.basename(f)[:-4]; key = f'{car}/{n}'; out = os.path.join(DST, car, n + '.jpg')
        if key not in Q: shutil.copy(f, out); continue
        im = cv2.imread(f); H, W = im.shape[:2]
        q = np.float32([[x * W, y * H] for x, y in Q[key]])
        c = q.mean(0); q = c + (q - c) * float(os.environ.get("GROW", "1.12"))                    # cover a little past the edge
        h, w = P.shape[:2]; M = cv2.getPerspectiveTransform(np.float32([[0, 0], [w, 0], [w, h], [0, h]]), q)
        warp = cv2.warpPerspective(P, M, (W, H), flags=cv2.INTER_AREA)
        mask = cv2.warpPerspective(np.full((h, w), 255, np.uint8), M, (W, H))
        k = max(1, int(np.linalg.norm(q[1] - q[0]) / 220)) * 2 + 1
        warp = cv2.GaussianBlur(warp, (k, k), 0); mask = cv2.GaussianBlur(mask, (3, 3), 0)
        # match the light on the old plate
        x0, y0, x1, y1 = *q.min(0).astype(int), *q.max(0).astype(int)
        old = im[max(0, y0):y1, max(0, x0):x1].reshape(-1, 3).astype(np.float32)
        gain = np.clip(np.percentile(old, 92, 0) / 246, 0.45, 1.05)
        warp = np.clip(warp * gain, 0, 255)
        a = mask[..., None] / 255.0; res = (im * (1 - a) + warp * a).astype(np.uint8)
        cv2.imwrite(out, res, [cv2.IMWRITE_JPEG_QUALITY, 93])
        if CHECK:
            pad = int((x1 - x0) * 0.9); cv2.imwrite(os.path.join(CHECK, key.replace('/', '_') + '.jpg'),
                res[max(0, y0 - pad):y1 + pad, max(0, x0 - pad):x1 + pad])
print('ok', len(Q))
