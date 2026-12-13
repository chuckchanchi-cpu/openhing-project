"""
🗞️ 時事面試訓練 — 每日新聞速學卡（中英雙語）
資料來源：2026-27下學期/Guidance/*時事面試速學*.md
用法：每日 5 分鐘睇一輪 → 快閃自測 → 面試用 P-R-E-P 答
"""

import re
from pathlib import Path
from datetime import date

import streamlit as st

st.set_page_config(
    page_title="🗞️ 時事面試訓練",
    page_icon="🗞️",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
<style>
    section[data-testid="stSidebar"] {display:none !important;}
    .stButton > button {width:100%; min-height:52px; font-size:17px !important;
        border-radius:12px; margin:4px 0;}
    .card {border:1px solid rgba(128,128,128,.35); border-radius:14px;
        padding:14px 16px; margin:10px 0;}
    .card h4 {margin:0 0 8px 0; font-size:19px;}
    .en {color:#7a7a7a; font-style:italic;}
    .kw {font-size:13px; opacity:.85;}
    .q {font-weight:600;}
</style>
""",
    unsafe_allow_html=True,
)

GUIDANCE_DIR = Path(__file__).resolve().parent.parent / "2026-27下學期" / "Guidance"
CARD_GLOB = "*時事面試速學*.md"


# ---------- 解析 ----------
LABELS = ("概括", "面試問法", "答題")


def field(stripped: str) -> str:
    """' - 📌 概括：xxx' -> 'xxx'；去掉 bullet、emoji、中英標籤。"""
    s = re.sub(r"^-\s*", "", stripped)
    s = re.sub(r"^[^\w\u4e00-\u9fff]+\s*", "", s)  # 去掉 emoji / 標點前綴
    for lab in LABELS:
        if s.startswith(lab):
            s = s[len(lab):]
            break
    return s.lstrip("：: ").strip()


def parse_card(text: str) -> dict:
    """把一張速學卡 md 拆成 {date, sections:[{name, items:[...]}], gold:[...]}"""
    card = {"title": "", "sections": [], "gold": []}
    lines = text.splitlines()
    cur_section = None
    cur_item = None
    i = 0
    while i < len(lines):
        raw = lines[i]
        line = raw.rstrip()
        stripped = line.strip()

        if line.startswith("# ") and not card["title"]:
            card["title"] = stripped[2:].strip()
            i += 1
            continue

        if line.startswith("## "):
            name = stripped[3:].strip()
            if "🎯" in name or "金句" in name:
                cur_section = {"name": "金句", "items": []}
            elif "🌍" in name or "國際" in name or "World" in name:
                cur_section = {"name": "國際", "items": []}
            elif "🇭🇰" in name or "香港" in name or "Hong Kong" in name:
                cur_section = {"name": "香港", "items": []}
            else:
                cur_section = {"name": name, "items": []}
            card["sections"].append(cur_section)
            cur_item = None
            i += 1
            continue

        if line.startswith("### "):
            title = stripped[4:].strip()
            title = re.sub(r"^\d+\.\s*", "", title)
            cur_item = {
                "title": title,
                "summary": "",
                "summary_en": "",
                "question": "",
                "question_en": "",
                "answer": "",
                "answer_en": "",
                "keywords": "",
            }
            if cur_section is None:
                cur_section = {"name": "其他", "items": []}
                card["sections"].append(cur_section)
            cur_section["items"].append(cur_item)
            i += 1
            continue

        if cur_section is not None and cur_section["name"] == "金句":
            m = re.match(r"^\s*\d+\.\s*(.+)$", line)
            if m:
                card["gold"].append(m.group(1).strip())
            i += 1
            continue

        if cur_item is not None:
            if stripped.startswith("- 📌"):
                cur_item["summary"] = field(stripped)
            elif stripped.startswith("- 🗣"):
                cur_item["question"] = field(stripped)
            elif stripped.startswith("- 💡"):
                cur_item["answer"] = field(stripped)
            elif stripped.startswith("- keywords"):
                cur_item["keywords"] = re.sub(r"^-\s*keywords", "", stripped).lstrip("：: ").strip()
            elif stripped.startswith("*") and stripped.endswith("*"):
                body = stripped.strip("*").strip()
                if body.startswith("Key sentence"):
                    cur_item["answer_en"] = body
                elif not cur_item["summary_en"] and cur_item["summary"]:
                    cur_item["summary_en"] = body
                elif not cur_item["question_en"] and cur_item["question"]:
                    cur_item["question_en"] = body
        i += 1

    return card


@st.cache_data(ttl=300)
def load_cards() -> list:
    if not GUIDANCE_DIR.exists():
        return []
    out = []
    for p in sorted(GUIDANCE_DIR.glob(CARD_GLOB), reverse=True):
        try:
            txt = p.read_text(encoding="utf-8")
        except Exception:
            continue
        c = parse_card(txt)
        m = re.match(r"(\d{4}-\d{2}-\d{2})", p.name)
        c["date"] = m.group(1) if m else p.stem
        c["path"] = p.name
        out.append(c)
    out.sort(key=lambda c: c["date"], reverse=True)
    return out


def kw_pairs(kw: str) -> list:
    """'fare increase 加價｜public transport 公共交通' -> [(en, zh), ...]"""
    pairs = []
    for part in re.split(r"[｜|]", kw):
        part = part.strip()
        if not part:
            continue
        m = re.match(r"^([A-Za-z0-9'’\-\.\(\) ]+?)\s+([\u4e00-\u9fff].*)$", part)
        if m:
            pairs.append((m.group(1).strip(), m.group(2).strip()))
        else:
            pairs.append((part, part))
    return pairs


def esc(s: str) -> str:
    return (s or "").replace("$", "\\$")


# ---------- 載入 ----------
cards = load_cards()

st.title("🗞️ 時事面試訓練")
if not cards:
    st.warning("未搵到速學卡。檔案應放喺 `2026-27下學期/Guidance/*時事面試速學*.md`。")
    st.stop()

labels = [f"#{len(cards)-idx}　{c['date']}" for idx, c in enumerate(cards)]
pick = st.selectbox("揀一日嘅速學卡", range(len(cards)), format_func=lambda i: labels[i])
card = cards[pick]

hk = next((s for s in card["sections"] if s["name"] == "香港"), None)
world = next((s for s in card["sections"] if s["name"] == "國際"), None)
all_items = [it for s in card["sections"] if s["name"] in ("香港", "國際") for it in s["items"]]

tab1, tab2, tab3, tab4 = st.tabs(["📖 今日速學", "⚡ 快閃自測", "🎯 金句", "🗂️ 關鍵詞"])

# ---------- 1. 速學 ----------
with tab1:
    st.caption(f"{card['title']}　·　共 {len(all_items)} 則")
    for sec, icon in ((hk, "🇭🇰 香港"), (world, "🌍 國際")):
        if not sec or not sec["items"]:
            continue
        st.subheader(icon)
        for idx, it in enumerate(sec["items"], 1):
            st.markdown(
                f"""<div class="card">
                    <h4>{idx}. {esc(it['title'])}</h4>
                    <div>📌 {esc(it['summary'])}</div>
                    <div class="en">{esc(it['summary_en'])}</div>
                    <div class="q" style="margin-top:8px">🗣️ {esc(it['question'])}</div>
                    <div class="en">{esc(it['question_en'])}</div>
                    <div style="margin-top:8px">💡 {esc(it['answer'])}</div>
                    <div class="en">{esc(it['answer_en'])}</div>
                    <div class="kw" style="margin-top:8px">🔑 {esc(it['keywords'])}</div>
                </div>""",
                unsafe_allow_html=True,
            )

# ---------- 2. 快閃自測 ----------
with tab2:
    st.caption("看題目 → 心入面用 P-R-E-P 答一次（表態 → 原因 → 例子 → 總結）→ 撳開對照")
    mode = st.radio("模式", ["🎲 抽一則（隨機）", "📋 逐則順序"], horizontal=True)
    if "quiz_idx" not in st.session_state:
        st.session_state.quiz_idx = 0
    if "quiz_seed" not in st.session_state:
        st.session_state.quiz_seed = 0

    if not all_items:
        st.info("呢張卡未有題目。")
    else:
        if st.button("🔄 換一題"):
            st.session_state.quiz_seed += 1
            st.session_state.quiz_idx = (st.session_state.quiz_idx + 1) % len(all_items)
        if mode.startswith("🎲"):
            idx = (st.session_state.quiz_idx + st.session_state.quiz_seed * 7) % len(all_items)
        else:
            idx = st.session_state.quiz_idx % len(all_items)
        it = all_items[idx]
        st.markdown(f"**Q{idx+1}.** {esc(it['question'])}")
        st.caption(it["question_en"])
        with st.expander("✅ 睇答題要點 + 關鍵詞"):
            st.write(it["answer"])
            st.caption(it["answer_en"])
            st.write("🔑 " + it["keywords"])
        st.progress((idx + 1) / len(all_items), text=f"{idx+1} / {len(all_items)}")

# ---------- 3. 金句 ----------
with tab3:
    if card["gold"]:
        for g in card["gold"]:
            st.markdown(f"- {esc(g)}")
    else:
        st.info("呢張卡未列金句。")
    st.markdown("---")
    st.caption("P-R-E-P 框架：**P**oint 表態 → **R**eason 原因 → **E**xample 例子 → **P**oint 總結")

# ---------- 4. 關鍵詞 ----------
with tab4:
    st.caption("中英對照；面試講到英文 keyword 會加分")
    seen = set()
    for it in all_items:
        for en, zh in kw_pairs(it["keywords"]):
            key = (en.lower(), zh)
            if key in seen:
                continue
            seen.add(key)
            st.markdown(f"- **{esc(en)}** — {esc(zh)}")
