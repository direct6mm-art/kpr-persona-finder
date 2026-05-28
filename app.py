"""
KPR 페르소나 파인더
Streamlit 웹앱 · NVIDIA Nemotron-Personas-Korea 데이터셋 기반
실행: streamlit run app.py
"""
import streamlit as st
from persona_generator import generate_persona, suggest_criteria_from_brief
import dataset_tools

# ── 페이지 설정 ──────────────────────────────────────────────────────
st.set_page_config(
    page_title="KPR 페르소나 파인더",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ── 데이터셋 캐싱 ────────────────────────────────────────────────────
@st.cache_resource(
    show_spinner="Nemotron-Personas-Korea 데이터셋 로딩 중… 최초 실행 시 2~3분 소요됩니다."
)
def _load_df_cached():
    return dataset_tools._load_from_source()

_loaded_df = _load_df_cached()
dataset_tools.set_df(_loaded_df)
_df_size = len(_loaded_df) if _loaded_df is not None else 0

# ── CSS ──────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Sans+KR:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Sans KR', -apple-system, sans-serif;
}

/* ─ 헤더 ─ */
.kpr-hero {
    background: linear-gradient(135deg, #060b27 0%, #0a1744 40%, #0d2060 100%);
    border-radius: 20px;
    padding: 36px 40px 30px;
    margin-bottom: 28px;
    position: relative;
    overflow: hidden;
}
.kpr-hero::before {
    content: '';
    position: absolute;
    top: -80px; right: -80px;
    width: 300px; height: 300px;
    background: radial-gradient(circle, rgba(59,130,246,0.15) 0%, transparent 70%);
    pointer-events: none;
}
.kpr-logo-row { display: flex; align-items: center; gap: 14px; margin-bottom: 8px; }
.kpr-logo {
    background: linear-gradient(135deg, #3b82f6, #60a5fa);
    color: white; font-weight: 800; font-size: 1.1rem;
    padding: 6px 14px; border-radius: 8px; letter-spacing: 1px;
}
.kpr-title {
    font-size: 2rem; font-weight: 800; color: #f0f6ff;
    letter-spacing: -0.5px; line-height: 1.2; margin: 0;
}
.kpr-subtitle {
    color: #94a3b8; font-size: 0.95rem; margin-top: 6px;
    font-weight: 400;
}
.badge-row { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 20px; }
.badge {
    display: inline-flex; align-items: center; gap: 6px;
    font-size: 0.78rem; font-weight: 600;
    padding: 5px 13px; border-radius: 20px;
    white-space: nowrap;
}
.badge-nvidia {
    background: rgba(118,185,0,0.12);
    border: 1.5px solid rgba(118,185,0,0.6);
    color: #a3d977;
}
.badge-data {
    background: rgba(59,130,246,0.12);
    border: 1.5px solid rgba(59,130,246,0.5);
    color: #93c5fd;
}
.badge-region {
    background: rgba(168,85,247,0.1);
    border: 1.5px solid rgba(168,85,247,0.4);
    color: #c4b5fd;
}

/* ─ 섹션 타이틀 ─ */
.section-title {
    font-size: 1rem; font-weight: 700; color: #1e293b;
    display: flex; align-items: center; gap: 8px;
    margin: 0 0 16px;
}
.section-divider { border: none; border-top: 1.5px solid #e2e8f0; margin: 24px 0; }

/* ─ 브리프 ─ */
.brief-wrap {
    background: #f8fafc;
    border: 1.5px solid #e2e8f0;
    border-radius: 14px;
    padding: 20px 22px;
}

/* ─ 세그먼트 카드 ─ */
.seg-card {
    background: white;
    border-radius: 14px;
    border: 1.5px solid #e2e8f0;
    padding: 20px;
    height: 100%;
    transition: box-shadow .2s;
}
.seg-card:hover { box-shadow: 0 4px 16px rgba(0,0,0,0.08); }
.seg-title {
    font-size: .9rem; font-weight: 700;
    padding: 4px 0 14px;
    border-bottom: 2px solid;
    margin-bottom: 14px;
}

/* ─ 결과 카드 ─ */
.result-wrap {
    background: white;
    border-radius: 18px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06), 0 8px 32px rgba(0,0,0,0.04);
    overflow: hidden;
    border: 1px solid #e2e8f0;
    margin-bottom: 12px;
}
.result-header {
    padding: 18px 24px;
    display: flex; justify-content: space-between; align-items: center;
}
.result-header-title { font-size: 1.15rem; font-weight: 800; color: white; }
.result-header-badge {
    background: rgba(255,255,255,0.18);
    color: white;
    font-size: .78rem; font-weight: 600;
    padding: 4px 12px; border-radius: 20px;
    border: 1px solid rgba(255,255,255,0.3);
}
.result-body { padding: 24px; }
.stat-block { margin-bottom: 14px; }
.stat-label {
    font-size: .72rem; font-weight: 600; color: #94a3b8;
    text-transform: uppercase; letter-spacing: .5px; margin-bottom: 4px;
}
.stat-value { font-size: .9rem; font-weight: 600; color: #1e293b; }
.tags-wrap { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 4px; }
.tag-hobby {
    background: #f0fdf4; color: #166534;
    border: 1px solid #bbf7d0;
    padding: 3px 10px; border-radius: 12px; font-size: .78rem; font-weight: 500;
}
.tag-skill {
    background: #eff6ff; color: #1d4ed8;
    border: 1px solid #bfdbfe;
    padding: 3px 10px; border-radius: 12px; font-size: .78rem; font-weight: 500;
}
.tag-channel {
    background: #faf5ff; color: #6d28d9;
    border: 1px solid #ddd6fe;
    padding: 3px 10px; border-radius: 12px; font-size: .78rem; font-weight: 500;
}
.tag-keyword {
    background: #fff7ed; color: #c2410c;
    border: 1px solid #fed7aa;
    padding: 3px 10px; border-radius: 12px; font-size: .78rem; font-weight: 500;
}
.quote-box {
    background: #f8fafc;
    border-left: 3px solid #cbd5e1;
    padding: 10px 14px; margin: 8px 0;
    border-radius: 0 8px 8px 0;
    font-size: .85rem; color: #475569; line-height: 1.6;
}
.quote-meta { font-size: .72rem; color: #94a3b8; margin-bottom: 4px; }
.strategy-item {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 10px;
    padding: 12px 14px;
    margin-bottom: 10px;
}
.strategy-label { font-size: .72rem; font-weight: 700; color: #64748b; margin-bottom: 5px; }
.strategy-value { font-size: .88rem; color: #1e293b; }
.col-divider {
    border: none; border-left: 1.5px solid #f1f5f9;
    margin: 0 4px;
}

/* ─ CTA 버튼 오버라이드 ─ */
div[data-testid="stButton"] button[kind="primary"] {
    background: linear-gradient(135deg, #1d4ed8, #3b82f6) !important;
    border: none !important;
    border-radius: 10px !important;
    font-size: 1rem !important;
    font-weight: 700 !important;
    padding: 14px 0 !important;
    transition: opacity .2s !important;
}
div[data-testid="stButton"] button[kind="primary"]:hover {
    opacity: .9 !important;
}

/* ─ 탭 스타일 ─ */
button[data-baseweb="tab"] {
    font-weight: 600 !important;
    font-size: .9rem !important;
}

/* ─ 푸터 ─ */
.footer {
    text-align: center;
    color: #94a3b8;
    font-size: .78rem;
    padding: 24px 0 8px;
    border-top: 1px solid #e2e8f0;
    margin-top: 40px;
}
</style>
""", unsafe_allow_html=True)

# ── 상수 ────────────────────────────────────────────────────────────
ALL_PROVINCES = [
    "서울", "경기", "인천", "부산", "대구", "광주", "대전",
    "울산", "세종", "강원", "충북", "충남", "전북", "전남",
    "경북", "경남", "제주",
]
ALL_EDUCATION = [
    "초등학교", "중학교", "고등학교", "2~3년제 전문대학",
    "4년제 대학교", "대학원", "해당없음",
]
SEGMENT_COLORS = [
    ("🔵", "#1d4ed8", "#3b82f6", "linear-gradient(135deg,#1d4ed8,#3b82f6)"),
    ("🟢", "#047857", "#10b981", "linear-gradient(135deg,#047857,#10b981)"),
    ("🟠", "#b45309", "#f59e0b", "linear-gradient(135deg,#b45309,#f59e0b)"),
    ("🟣", "#6d28d9", "#8b5cf6", "linear-gradient(135deg,#6d28d9,#8b5cf6)"),
]

# ── 세션 상태 ──────────────────────────────────────────────────────
if "segments" not in st.session_state:
    st.session_state.segments = [
        {"name": "세그먼트 A", "age_min": 25, "age_max": 39, "sex": "여자",
         "provinces": [], "education_levels": [], "occupation_keywords": [], "hobby_keywords": []},
        {"name": "세그먼트 B", "age_min": 35, "age_max": 55, "sex": "모두",
         "provinces": [], "education_levels": [], "occupation_keywords": [], "hobby_keywords": []},
    ]
if "results" not in st.session_state:
    st.session_state.results = []

# ── 헤더 ─────────────────────────────────────────────────────────
st.markdown("""
<div class="kpr-hero">
  <div class="kpr-logo-row">
    <span class="kpr-logo">KPR</span>
  </div>
  <h1 class="kpr-title">페르소나 파인더</h1>
  <p class="kpr-subtitle">실제 한국인 데이터 기반 마케팅 캠페인 타깃 인텔리전스</p>
  <div class="badge-row">
    <span class="badge badge-nvidia">▶ NVIDIA Nemotron-Personas-Korea</span>
    <span class="badge badge-data">📊 한국인 페르소나 100만 개</span>
    <span class="badge badge-region">📍 전국 17개 광역시·도 · 252개 지역구</span>
    <span class="badge badge-data">🧬 15개 페르소나 속성 필드</span>
  </div>
</div>
""", unsafe_allow_html=True)

# ── 캠페인 브리프 ────────────────────────────────────────────────
st.markdown('<p class="section-title">📋 캠페인 브리프</p>', unsafe_allow_html=True)

# rerun 후에도 성공 메시지가 유지되도록 세션 플래그 사용
if st.session_state.get("_auto_applied"):
    st.session_state["_auto_applied"] = False
    detected = st.session_state.get("_detected_labels", "")
    st.success(f"✅ 세그먼트 A에 자동 적용됐습니다.  감지된 조건: {detected}")

col_brief, col_btn = st.columns([4, 1])
with col_brief:
    brief = st.text_area(
        label="brief",
        label_visibility="collapsed",
        placeholder=(
            "캠페인 배경과 타깃 힌트를 자유롭게 입력하세요.\n"
            "예) 30~40대 직장 여성을 위한 프리미엄 스킨케어 론칭 캠페인. "
            "피부 노화 고민을 가진 성분 중시 소비자를 타깃으로 합니다."
        ),
        height=96,
        key="brief_input",
    )
with col_btn:
    st.write("")
    st.write("")
    if st.button("🔍 타깃 자동 분석", use_container_width=True):
        if brief.strip():
            sug = suggest_criteria_from_brief(brief)
            if sug:
                seg = st.session_state.segments[0]

                # 세션 상태 dict + 위젯 내부 state 동시 업데이트
                if "age_min" in sug:
                    seg["age_min"] = sug["age_min"]
                    st.session_state["amin_0"] = sug["age_min"]
                if "age_max" in sug:
                    seg["age_max"] = sug["age_max"]
                    st.session_state["amax_0"] = sug["age_max"]
                if "sex" in sug:
                    seg["sex"] = sug["sex"]
                    st.session_state["sex_0"] = sug["sex"]
                if "provinces" in sug:
                    seg["provinces"] = sug["provinces"]
                    st.session_state["prov_0"] = sug["provinces"]
                if "education_levels" in sug:
                    seg["education_levels"] = sug["education_levels"]
                    st.session_state["edu_0"] = sug["education_levels"]
                if "hobby_keywords" in sug:
                    seg["hobby_keywords"] = sug["hobby_keywords"]
                    st.session_state["hob_0"] = ", ".join(sug["hobby_keywords"])
                if "occupation_keywords" in sug:
                    seg["occupation_keywords"] = sug["occupation_keywords"]
                    st.session_state["occ_0"] = ", ".join(sug["occupation_keywords"])

                # 감지된 항목 요약 레이블 생성
                labels = []
                if "age_min" in sug:
                    labels.append(f"나이 {sug['age_min']}~{sug.get('age_max', 99)}세")
                if "sex" in sug:
                    labels.append(sug["sex"])
                if "provinces" in sug:
                    labels.append(" · ".join(sug["provinces"][:3]))
                if "education_levels" in sug:
                    labels.append(" / ".join(sug["education_levels"][:2]))
                if "hobby_keywords" in sug:
                    labels.append("취미: " + ", ".join(sug["hobby_keywords"][:3]))
                if "occupation_keywords" in sug:
                    labels.append("직업: " + ", ".join(sug["occupation_keywords"][:2]))

                st.session_state["_detected_labels"] = " | ".join(labels)
                st.session_state["_auto_applied"] = True
                st.rerun()
            else:
                st.info(
                    "브리프에서 자동 감지된 키워드가 없습니다.\n\n"
                    "**아래 유형의 단어를 포함하면 자동 설정됩니다:**\n"
                    "- 나이: `20대`, `30대`, `40대`, `MZ세대`, `시니어`, `중장년`, `3040`\n"
                    "- 성별: `여성`, `남성`, `주부`, `워킹맘`\n"
                    "- 제품: `스킨케어`, `뷰티`, `헬스`, `여행`, `육아`, `게임`, `금융`, `부동산`\n"
                    "- 직업: `직장인`, `전문직`, `자영업`, `프리랜서`\n"
                    "- 지역: `서울`, `수도권`, `부산`, `제주`\n\n"
                    "또는 아래 세그먼트 조건을 직접 설정해주세요."
                )
        else:
            st.warning("브리프를 먼저 입력해주세요.")

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

# ── 세그먼트 설정 ────────────────────────────────────────────────
hdr_col, add_col, del_col = st.columns([3, 1, 1])
with hdr_col:
    st.markdown('<p class="section-title">📌 타깃 세그먼트 설정</p>', unsafe_allow_html=True)
with add_col:
    if len(st.session_state.segments) < 4:
        if st.button("＋ 세그먼트 추가", use_container_width=True):
            i = len(st.session_state.segments)
            st.session_state.segments.append({
                "name": f"세그먼트 {chr(65+i)}", "age_min": 25, "age_max": 45,
                "sex": "모두", "provinces": [], "education_levels": [],
                "occupation_keywords": [], "hobby_keywords": [],
            })
            st.rerun()
with del_col:
    if len(st.session_state.segments) > 1:
        if st.button("－ 마지막 삭제", use_container_width=True):
            st.session_state.segments.pop()
            st.rerun()

seg_cols = st.columns(len(st.session_state.segments))
for i, (col, seg) in enumerate(zip(seg_cols, st.session_state.segments)):
    _, dark, light, grad = SEGMENT_COLORS[i]
    with col:
        with st.container(border=True):
            seg["name"] = st.text_input(
                "세그먼트 이름",
                value=seg["name"],
                key=f"name_{i}",
            )

            c1, c2 = st.columns(2)
            with c1:
                seg["age_min"] = st.number_input(
                    "최소 나이", min_value=19, max_value=98,
                    value=seg["age_min"], key=f"amin_{i}",
                )
            with c2:
                seg["age_max"] = st.number_input(
                    "최대 나이", min_value=20, max_value=99,
                    value=seg["age_max"], key=f"amax_{i}",
                )

            seg["sex"] = st.selectbox(
                "성별",
                ["모두", "여자", "남자"],
                index=["모두", "여자", "남자"].index(seg.get("sex", "모두")),
                key=f"sex_{i}",
            )

            with st.expander("지역 (기본: 전국)"):
                seg["provinces"] = st.multiselect(
                    "지역", ALL_PROVINCES,
                    default=seg.get("provinces", []),
                    key=f"prov_{i}",
                )

            with st.expander("학력 (기본: 전체)"):
                seg["education_levels"] = st.multiselect(
                    "학력", ALL_EDUCATION,
                    default=seg.get("education_levels", []),
                    key=f"edu_{i}",
                )

            with st.expander("직업 · 취미 키워드"):
                occ_raw = st.text_input(
                    "직업 키워드 (쉼표 구분)",
                    value=", ".join(seg.get("occupation_keywords", [])),
                    placeholder="예: 개발, IT, 교사",
                    key=f"occ_{i}",
                )
                seg["occupation_keywords"] = [k.strip() for k in occ_raw.split(",") if k.strip()]

                hob_raw = st.text_input(
                    "취미 키워드 (쉼표 구분)",
                    value=", ".join(seg.get("hobby_keywords", [])),
                    placeholder="예: 운동, 독서, 요리",
                    key=f"hob_{i}",
                )
                seg["hobby_keywords"] = [k.strip() for k in hob_raw.split(",") if k.strip()]

st.markdown('<hr class="section-divider">', unsafe_allow_html=True)

# ── 생성 버튼 ─────────────────────────────────────────────────────
if _df_size == 0:
    st.error("⚠️ 데이터셋 로딩에 실패했습니다. 페이지를 새로고침(F5)해주세요.")
elif _df_size < 500:
    st.warning(f"⚠️ 데이터가 {_df_size:,}개만 로드됐습니다. 새로고침 후 재시도해주세요.")
else:
    st.caption(f"📦 로드된 페르소나 데이터: {_df_size:,}개")

if st.button("✨  페르소나 생성하기", type="primary", use_container_width=True):
    if _df_size == 0:
        st.error("데이터셋이 로드되지 않았습니다. 페이지를 새로고침해주세요.")
    else:
        results = []
        bar = st.progress(0, text="분석 준비 중...")
        n = len(st.session_state.segments)

        for idx, seg in enumerate(st.session_state.segments):
            bar.progress(int(idx / n * 100), text=f"[{idx+1}/{n}] {seg['name']} 분석 중…")
            fp = {"age_min": seg["age_min"], "age_max": seg["age_max"]}
            if seg["sex"] != "모두":
                fp["sex"] = seg["sex"]
            for k in ("provinces", "education_levels", "occupation_keywords", "hobby_keywords"):
                if seg.get(k):
                    fp[k] = seg[k]

            # 디버그: 필터 파라미터 표시
            with st.expander(f"🔍 [{seg['name']}] 적용된 필터 조건", expanded=False):
                st.json(fp)

            results.append(generate_persona(seg["name"], fp))

        bar.progress(100, text="완료!")
        bar.empty()
        st.session_state.results = results

# ── 결과 출력 ─────────────────────────────────────────────────────

def _tags(items: list, css: str) -> str:
    return "".join(f'<span class="{css}">{x}</span>' for x in items if x)

def _pct(v: int, total: int) -> str:
    return f"{v/total*100:.0f}%" if total else "0%"

def render_card(result: dict, idx: int) -> None:
    if "error" in result:
        st.error(result["error"])
        return

    _, dark, light, grad = SEGMENT_COLORS[idx]
    seg_name   = result["segment_name"]
    total      = result["total_matching"]
    stats      = result["stats"]
    avg_age    = result.get("avg_age", 35)
    top_hobbies = result.get("top_hobbies", [])
    top_skills  = result.get("top_skills", [])
    texts       = result.get("text_samples", [])
    strategy    = result["strategy"]

    age_dist   = stats.get("age", {}).get("distribution", {})
    sex_dist   = stats.get("sex", {})
    provinces  = stats.get("top_provinces", {})
    occupations = stats.get("top_occupations", {})
    education  = stats.get("education", {})
    housing    = stats.get("housing_type", {})
    marital    = stats.get("marital_status", {})

    # 카드 시작
    st.markdown(f"""
    <div class="result-wrap">
      <div class="result-header" style="background:{grad}">
        <span class="result-header-title">{seg_name}</span>
        <span class="result-header-badge">데이터 기준 {total:,}명 · 평균 {avg_age:.0f}세</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

    c1, c2, c3 = st.columns([1, 1, 1])

    # 1열: 인구통계
    with c1:
        st.markdown("**📊 인구통계**")

        if age_dist:
            age_top = [f"{k} {_pct(v, total)}" for k, v in age_dist.items() if v > 0]
            st.markdown(
                f'<div class="stat-block"><div class="stat-label">나이 분포</div>'
                f'<div class="stat-value">{" · ".join(age_top)}</div></div>',
                unsafe_allow_html=True)

        if sex_dist:
            sex_str = " · ".join(f"{k} {_pct(v, total)}" for k, v in sex_dist.items())
            st.markdown(
                f'<div class="stat-block"><div class="stat-label">성별</div>'
                f'<div class="stat-value">{sex_str}</div></div>',
                unsafe_allow_html=True)

        if provinces:
            p3 = list(provinces.keys())[:4]
            st.markdown(
                f'<div class="stat-block"><div class="stat-label">주요 지역</div>'
                f'<div class="stat-value">{" · ".join(p3)}</div></div>',
                unsafe_allow_html=True)

        if education:
            e3 = list(education.keys())[:3]
            st.markdown(
                f'<div class="stat-block"><div class="stat-label">학력</div>'
                f'<div class="stat-value">{" / ".join(e3)}</div></div>',
                unsafe_allow_html=True)

        if marital:
            m2 = list(marital.keys())[:2]
            st.markdown(
                f'<div class="stat-block"><div class="stat-label">결혼 상태</div>'
                f'<div class="stat-value">{" · ".join(m2)}</div></div>',
                unsafe_allow_html=True)

        if housing:
            h2 = list(housing.keys())[:2]
            st.markdown(
                f'<div class="stat-block"><div class="stat-label">주거 형태</div>'
                f'<div class="stat-value">{" · ".join(h2)}</div></div>',
                unsafe_allow_html=True)

        if occupations:
            st.markdown(
                f'<div class="stat-block"><div class="stat-label">주요 직업군</div>'
                + _tags(list(occupations.keys())[:5], "tag-skill")
                + "</div>",
                unsafe_allow_html=True)

    # 2열: 라이프스타일 + 생활상
    with c2:
        st.markdown("**🎨 라이프스타일**")

        if top_hobbies:
            st.markdown(
                '<div class="stat-block"><div class="stat-label">취미 · 관심사</div>'
                + _tags(top_hobbies[:8], "tag-hobby") + "</div>",
                unsafe_allow_html=True)

        if top_skills:
            st.markdown(
                '<div class="stat-block" style="margin-top:10px"><div class="stat-label">보유 스킬</div>'
                + _tags(top_skills, "tag-skill") + "</div>",
                unsafe_allow_html=True)

        if texts:
            st.markdown(
                '<div class="stat-label" style="margin-top:16px;margin-bottom:6px">'
                '실제 생활상 (데이터 발췌)</div>',
                unsafe_allow_html=True)
            shown = 0
            field_map = [
                ("professional_persona", "직업"),
                ("hobbies_and_interests", "일상"),
                ("family_persona", "가족"),
            ]
            for sample in texts:
                if shown >= 2:
                    break
                for field, label in field_map:
                    text = sample.get(field, "")
                    if text and len(text) > 30:
                        snippet = text[:150].strip()
                        if len(text) > 150:
                            snippet += "…"
                        meta = f"{sample.get('age','')}세 {sample.get('sex','')} · {sample.get('occupation','')}"
                        st.markdown(
                            f'<div class="quote-box">'
                            f'<div class="quote-meta">{label} | {meta}</div>'
                            f'{snippet}</div>',
                            unsafe_allow_html=True)
                        shown += 1
                        break

    # 3열: 마케팅 전략
    with c3:
        st.markdown("**📣 마케팅 전략**")

        st.markdown(
            '<div class="strategy-item">'
            '<div class="strategy-label">추천 채널</div>'
            '<div class="strategy-value">'
            + _tags(strategy["channels"], "tag-channel")
            + "</div></div>",
            unsafe_allow_html=True)

        st.markdown(
            f'<div class="strategy-item">'
            f'<div class="strategy-label">최적 노출 시간</div>'
            f'<div class="strategy-value">{strategy["timing"]}</div></div>',
            unsafe_allow_html=True)

        st.markdown(
            f'<div class="strategy-item">'
            f'<div class="strategy-label">톤앤매너</div>'
            f'<div class="strategy-value">{strategy["tone"]}</div>'
            f'<div style="margin-top:8px"><div class="strategy-label">콘텐츠 형식</div>'
            f'<div class="strategy-value">{strategy["format"]}</div></div>'
            f'</div>',
            unsafe_allow_html=True)

        st.markdown(
            '<div class="strategy-item">'
            '<div class="strategy-label">핵심 키워드</div>'
            + _tags(strategy["keyword"].split(" / "), "tag-keyword")
            + '<div style="margin-top:10px"><div class="strategy-label">인플루언서 유형</div>'
            f'<div class="strategy-value">{strategy["influencer"]}</div></div>'
            + "</div>",
            unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)


if st.session_state.results:
    st.markdown('<p class="section-title">📋 페르소나 분석 결과</p>', unsafe_allow_html=True)

    if len(st.session_state.results) == 1:
        render_card(st.session_state.results[0], 0)
    else:
        tab_labels = [
            f"{SEGMENT_COLORS[i][0]} {r.get('segment_name', f'세그먼트 {i+1}')}"
            for i, r in enumerate(st.session_state.results)
        ]
        tabs = st.tabs(tab_labels)
        for tab, (i, result) in zip(tabs, enumerate(st.session_state.results)):
            with tab:
                render_card(result, i)

    # 내보내기
    st.markdown('<hr class="section-divider">', unsafe_allow_html=True)
    if st.button("📥 마크다운 보고서 내보내기", use_container_width=False):
        lines = ["# KPR 페르소나 파인더 — 분석 보고서\n\n"]
        if brief:
            lines.append(f"**캠페인 브리프:** {brief}\n\n---\n\n")
        for r in st.session_state.results:
            if "error" in r:
                continue
            lines.append(f"## {r['segment_name']}\n\n")
            lines.append(f"- **데이터 기준 해당 인구:** {r['total_matching']:,}명\n")
            lines.append(f"- **평균 나이:** {r['avg_age']:.1f}세\n")
            s = r["stats"]
            if s.get("sex"):
                lines.append(f"- **성별:** {s['sex']}\n")
            if s.get("top_provinces"):
                lines.append(f"- **주요 지역:** {', '.join(list(s['top_provinces'].keys())[:4])}\n")
            if s.get("top_occupations"):
                lines.append(f"- **주요 직업:** {', '.join(list(s['top_occupations'].keys())[:5])}\n")
            if r.get("top_hobbies"):
                lines.append(f"- **취미/관심사:** {', '.join(r['top_hobbies'][:8])}\n")
            st_ = r["strategy"]
            lines.append(f"\n### 마케팅 전략\n\n")
            lines.append(f"- **추천 채널:** {', '.join(st_['channels'])}\n")
            lines.append(f"- **최적 시간:** {st_['timing']}\n")
            lines.append(f"- **톤앤매너:** {st_['tone']}\n")
            lines.append(f"- **콘텐츠 형식:** {st_['format']}\n")
            lines.append(f"- **핵심 키워드:** {st_['keyword']}\n\n---\n\n")
        st.download_button(
            "💾 다운로드",
            data="".join(lines).encode("utf-8"),
            file_name="kpr_persona_report.md",
            mime="text/markdown",
        )

# ── 푸터 ─────────────────────────────────────────────────────────
st.markdown("""
<div class="footer">
  Powered by
  <strong>NVIDIA Nemotron-Personas-Korea</strong> ·
  한국인 페르소나 100만 개 ·
  KPR 마케팅 인텔리전스
</div>
""", unsafe_allow_html=True)
