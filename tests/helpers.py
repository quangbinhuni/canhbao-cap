import json
from pathlib import Path

HERE = Path(__file__).parent
SAMPLES = HERE.parent / "samples"


def load(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))["bulletins"]


def as_text(b):
    """Puts the stored sections back under the headings that the PDFs use."""
    risk = b.get("risk", "tại nhiều xã/phường (Chi tiết được đính kèm trong Phụ lục 1).")
    return f"""Số: {b['number']}
Hà Nội, ngày {b['date']}
{b['title']}
1. Tình hình mưa đã qua:
{b['past']}
2. Cảnh báo mưa trong thời gian tiếp theo:
{b['rain']}
3. Cảnh báo nguy cơ:
Trong 06 giờ tới, nguy cơ xảy ra lũ quét trên các sông, suối nhỏ, sạt lở đất trên
sườn dốc, {risk}
4. Cảnh báo cấp độ rủi ro thiên tai do lũ quét, sạt lở đất, sụt lún đất do
mưa lũ hoặc dòng chảy: {b['level']}
5. Cảnh báo tác động của lũ quét, sạt lở, sụt lún đất do mưa lũ hoặc dòng chảy:
Lũ quét, sạt lở đất có thể gây tác động rất xấu đến môi trường.
Tin phát lúc: {b['closing']}
"""
