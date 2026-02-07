import re
import random
from dataclasses import dataclass
from typing import Dict, List

import numpy as np
import pandas as pd
from PIL import Image


COLOR_BUCKETS = {
    "黑色": np.array([40, 40, 40]),
    "白色": np.array([220, 220, 220]),
    "灰色": np.array([130, 130, 130]),
    "红色": np.array([200, 70, 70]),
    "橙色": np.array([220, 140, 60]),
    "黄色": np.array([220, 200, 80]),
    "绿色": np.array([80, 170, 90]),
    "蓝色": np.array([80, 130, 210]),
    "紫色": np.array([140, 100, 170]),
    "棕色": np.array([130, 90, 60]),
    "米色": np.array([210, 190, 150]),
    "粉色": np.array([230, 170, 190]),
}

SHOE_KEYWORDS = {
    "跑": "跑鞋",
    "篮球": "篮球鞋",
    "板鞋": "板鞋",
    "休闲": "休闲鞋",
    "靴": "靴子",
    "凉鞋": "凉鞋",
    "高跟": "高跟鞋",
    "帆布": "帆布鞋",
    "老爹": "老爹鞋",
    "运动": "运动鞋",
}

STYLE_KEYWORDS = {
    "牛仔": "休闲街头",
    "西装": "通勤简约",
    "裙": "轻熟优雅",
    "运动": "运动休闲",
    "卫衣": "潮流日常",
    "大衣": "秋冬层次",
    "海边": "度假轻松",
    "商场": "都市日常",
    "校园": "青春日常",
}

SCENE_KEYWORDS = {
    "街": "街景",
    "路": "户外路面",
    "草": "户外自然",
    "沙": "沙地/海边",
    "商场": "商场室内",
    "地铁": "公共交通场景",
    "木地板": "室内木地板",
}


@dataclass
class ImageAnalysis:
    shoe_type: str
    color: str
    style: str
    scene: str
    highlight: str


def nearest_color_name(rgb: np.ndarray) -> str:
    best_name = "综合色"
    best_dist = 1e18
    for name, base_rgb in COLOR_BUCKETS.items():
        dist = float(np.linalg.norm(rgb - base_rgb))
        if dist < best_dist:
            best_dist = dist
            best_name = name
    return best_name


def infer_keyword_label(text: str, mapping: Dict[str, str], default: str) -> str:
    lower_text = text.lower()
    for k, v in mapping.items():
        if k.lower() in lower_text:
            return v
    return default


def analyze_image(file_name: str, image: Image.Image, sku: str = "", shoe_model: str = "") -> ImageAnalysis:
    arr = np.array(image.convert("RGB"))
    small = arr.reshape(-1, 3)
    avg_rgb = small.mean(axis=0)
    brightness = float(avg_rgb.mean())
    saturation = float(np.std(small, axis=0).mean())

    ref_text = f"{file_name} {sku} {shoe_model}"
    shoe_type = infer_keyword_label(ref_text, SHOE_KEYWORDS, "运动休闲鞋")
    style = infer_keyword_label(ref_text, STYLE_KEYWORDS, "日常休闲")

    if brightness > 170:
        scene_by_light = "明亮室内/户外"
    elif brightness < 90:
        scene_by_light = "夜景或暗光环境"
    else:
        scene_by_light = "自然光场景"

    scene = infer_keyword_label(ref_text, SCENE_KEYWORDS, scene_by_light)
    color = nearest_color_name(avg_rgb)

    if saturation > 55:
        highlight = "配色对比明显，画面有层次"
    elif brightness < 95:
        highlight = "整体氛围偏暗，鞋面轮廓更突出"
    else:
        highlight = "鞋面细节清晰，穿搭风格统一"

    return ImageAnalysis(shoe_type=shoe_type, color=color, style=style, scene=scene, highlight=highlight)


def collect_reviews_from_table(df: pd.DataFrame) -> List[str]:
    values: List[str] = []
    for val in df.fillna("").astype(str).values.flatten().tolist():
        clean = val.strip()
        if len(clean) >= 6:
            values.append(clean)
    return values


def build_style_memory(reviews: List[str]) -> Dict[str, str]:
    if not reviews:
        return {"starter": "这组上脚图里", "ending": "整体观感自然。"}

    starter_candidates = []
    ending_candidates = []
    for item in reviews:
        parts = re.split(r"[，。！？!?,]", item)
        parts = [p.strip() for p in parts if p.strip()]
        if parts:
            starter_candidates.append(parts[0])
            ending_candidates.append(parts[-1])

    return {
        "starter": random.choice(starter_candidates) if starter_candidates else "这张图里",
        "ending": random.choice(ending_candidates) if ending_candidates else "视觉效果干净。",
    }


def generate_review(analysis: ImageAnalysis, style_memory: Dict[str, str], sku: str = "", shoe_model: str = "") -> str:
    tags = []
    if sku:
        tags.append(f"SKU {sku}")
    if shoe_model:
        tags.append(shoe_model)

    product_prefix = f"（{' / '.join(tags)}）" if tags else ""
    starter = style_memory.get("starter", "这张上脚图")
    ending = style_memory.get("ending", "整体观感自然。")

    return (
        f"{starter}{product_prefix}可见{analysis.shoe_type}以{analysis.color}为主，"
        f"搭配风格偏{analysis.style}，拍摄场景是{analysis.scene}。"
        f"画面亮点是：{analysis.highlight}。{ending}"
    )
