import io
from typing import Dict, List

import pandas as pd
from PIL import Image
import streamlit as st

from core import analyze_image, build_style_memory, collect_reviews_from_table, generate_review


st.set_page_config(page_title="买家秀评价生成器", layout="wide")


def read_table_file(uploaded_file) -> pd.DataFrame:
    suffix = uploaded_file.name.split(".")[-1].lower()
    if suffix in ["xlsx", "xls"]:
        return pd.read_excel(uploaded_file)
    return pd.read_csv(uploaded_file)


st.title("批量模特上脚图买家秀评价生成器")
st.caption("仅基于图片可见信息进行描述，可附带 SKU/鞋款信息，并支持评价资料库风格学习。")

with st.sidebar:
    st.subheader("① 上传评价资料库")
    typed_reviews = st.text_area("手动输入评价（每行一条）", placeholder="鞋面线条清晰，搭配牛仔裤很协调。", height=140)
    review_table = st.file_uploader("拖拽上传评价表格（CSV/XLSX）", type=["csv", "xlsx", "xls"])

    all_reviews: List[str] = []
    if typed_reviews.strip():
        all_reviews.extend([line.strip() for line in typed_reviews.splitlines() if len(line.strip()) >= 6])

    if review_table is not None:
        try:
            review_df = read_table_file(review_table)
            extracted = collect_reviews_from_table(review_df)
            all_reviews.extend(extracted)
            st.success(f"已从表格提取 {len(extracted)} 条可用文本。")
            with st.expander("查看表格预览"):
                st.dataframe(review_df.head(30), use_container_width=True)
        except Exception as e:
            st.error(f"表格读取失败：{e}")

    st.info(f"当前资料库样本数：{len(all_reviews)}")

st.subheader("② 上传上脚图与可选商品信息")
images = st.file_uploader("拖拽上传多张图片", type=["jpg", "jpeg", "png", "webp"], accept_multiple_files=True)
meta_table_file = st.file_uploader("可选：上传图片对应 SKU/鞋款表（CSV/XLSX，需包含 filename 列）", type=["csv", "xlsx", "xls"])

meta_map: Dict[str, Dict[str, str]] = {}
if meta_table_file is not None:
    try:
        meta_df = read_table_file(meta_table_file).fillna("")
        if "filename" not in meta_df.columns:
            st.warning("商品信息表缺少 filename 列，已忽略该表。")
        else:
            for _, row in meta_df.iterrows():
                key = str(row.get("filename", "")).strip()
                if key:
                    meta_map[key] = {
                        "sku": str(row.get("sku", "")).strip(),
                        "shoe_model": str(row.get("shoe_model", "")).strip(),
                    }
            st.success(f"已建立 {len(meta_map)} 条图片与商品信息映射。")
    except Exception as e:
        st.error(f"商品信息表读取失败：{e}")

if st.button("③ 生成买家秀评价", type="primary", disabled=not images):
    style_memory = build_style_memory(all_reviews)
    rows = []

    for img_file in images:
        try:
            img = Image.open(io.BytesIO(img_file.read()))
            item_meta = meta_map.get(img_file.name, {})
            sku = item_meta.get("sku", "")
            shoe_model = item_meta.get("shoe_model", "")

            analysis = analyze_image(img_file.name, img, sku=sku, shoe_model=shoe_model)
            review = generate_review(analysis, style_memory, sku=sku, shoe_model=shoe_model)

            rows.append(
                {
                    "filename": img_file.name,
                    "sku": sku,
                    "shoe_model": shoe_model,
                    "鞋型": analysis.shoe_type,
                    "颜色": analysis.color,
                    "穿搭风格": analysis.style,
                    "场景": analysis.scene,
                    "亮点": analysis.highlight,
                    "买家秀评价": review,
                }
            )
        except Exception as e:
            st.error(f"处理图片 {img_file.name} 失败：{e}")

    if rows:
        result_df = pd.DataFrame(rows)
        st.success(f"已生成 {len(result_df)} 条评价。")
        st.dataframe(result_df, use_container_width=True)
        st.download_button(
            "下载结果 CSV",
            data=result_df.to_csv(index=False).encode("utf-8-sig"),
            file_name="buyer_reviews_result.csv",
            mime="text/csv",
        )

st.markdown("---")
st.caption("说明：本应用通过可见信息生成文案模板，避免加入图片中不可见的功能性结论。")
