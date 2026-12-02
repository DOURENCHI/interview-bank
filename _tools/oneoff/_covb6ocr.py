import json, urllib.request
from pathlib import Path
ROOT = Path(r"D:\工程\面试题库")
w = json.loads((ROOT/"_cover_inov.json").read_text(encoding="utf-8"))
url = w["cover"]
data = urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent":"Mozilla/5.0"}), timeout=20).read()
p = ROOT/"_cover_inov.jpg"
p.write_bytes(data)
print("bytes:", len(data))
from rapidocr_onnxruntime import RapidOCR
ocr = RapidOCR()
res, _ = ocr(str(p))
txt = " | ".join(r[1] for r in (res or []))
(ROOT/"_cover_inov_ocr.txt").write_text(txt, encoding="utf-8")
print("OCR:", txt[:300])