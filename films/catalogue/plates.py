"""Find licence plates in catalogue photos: bright (or grey) rectangles about 4-5x wider than tall.
python plates.py photo.jpg ... -> prints json {photo: [[x,y,w,h], ...]}"""
import sys, json, cv2, numpy as np
def find(path):
    im = cv2.imread(path); H, W = im.shape[:2]; g = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    hsv = cv2.cvtColor(im, cv2.COLOR_BGR2HSV); out = []
    for thr in (170, 140, 115):
        m = ((g > thr) & (hsv[..., 1] < 60)).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_RECT, (max(3, W // 120), 3)))
        for c in cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)[0]:
            r = cv2.minAreaRect(c); (cx, cy), (a, b), ang = r
            w, h = max(a, b), min(a, b)
            if h < 8 or not (3.2 < w / h < 6.2) or not (0.06 * W < w < 0.42 * W): continue
            if cv2.contourArea(c) / (w * h) < 0.72: continue
            x, y, bw, bh = cv2.boundingRect(c)
            roi = g[y:y + bh, x:x + bw]
            dark = (roi < roi.mean() - 40).mean()          # plates carry dark characters
            if not (0.06 < dark < 0.45): continue
            if any(abs(x - o[0]) < bw / 2 and abs(y - o[1]) < bh for o in out): continue
            out.append([int(x), int(y), int(bw), int(bh)])
    return out
print(json.dumps({p: find(p) for p in sys.argv[1:]}))
