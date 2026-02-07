import numpy as np
import pandas as pd
from PIL import Image

from core import (
    ImageAnalysis,
    analyze_image,
    build_style_memory,
    collect_reviews_from_table,
    generate_review,
    nearest_color_name,
)


def test_nearest_color_name_white():
    assert nearest_color_name(np.array([240, 240, 240])) == "白色"


def test_collect_reviews_from_table_reads_all_cells():
    df = pd.DataFrame({"a": ["短", "这是一条可用评价"], "b": ["   另一条评价文本   ", None]})
    reviews = collect_reviews_from_table(df)
    assert "这是一条可用评价" in reviews
    assert "另一条评价文本" in reviews
    assert "短" not in reviews


def test_generate_review_contains_only_analysis_fields():
    analysis = ImageAnalysis("跑鞋", "蓝色", "运动休闲", "户外路面", "鞋面细节清晰，穿搭风格统一")
    text = generate_review(analysis, {"starter": "这张图里", "ending": "整体观感自然。"}, sku="A100", shoe_model="轻跑")
    assert "跑鞋" in text
    assert "蓝色" in text
    assert "户外路面" in text


def test_analyze_image_keyword_from_filename():
    img = Image.new("RGB", (16, 16), color=(80, 130, 210))
    analysis = analyze_image("夏季篮球街拍.png", img)
    assert analysis.shoe_type == "篮球鞋"
