"""
Nemotron-Personas-Korea 데이터셋 쿼리 도구
- 로컬: 최초 실행 시 50K 샘플 스트리밍 → personas_cache.parquet 저장
- Streamlit Cloud: set_df()로 외부 주입된 DataFrame 사용
"""
import json
from pathlib import Path

import pandas as pd

CACHE_PATH = Path(__file__).parent / "personas_cache.parquet"
SAMPLE_SIZE = 50_000

_df: pd.DataFrame | None = None


# ── DataFrame 공급 ────────────────────────────────────────────────

def set_df(df: pd.DataFrame) -> None:
    """외부(Streamlit cache_resource 등)에서 DataFrame을 주입합니다."""
    global _df
    _df = df


def get_df() -> pd.DataFrame:
    """현재 로드된 DataFrame을 반환합니다. 없으면 로드합니다."""
    global _df
    if _df is None:
        _df = _load_from_source()
    return _df


def _load_from_source(n: int = SAMPLE_SIZE) -> pd.DataFrame:
    """로컬 캐시 또는 HuggingFace 스트리밍에서 DataFrame을 생성합니다."""
    if CACHE_PATH.exists():
        print("[데이터] 로컬 캐시 로딩 중...")
        df = pd.read_parquet(CACHE_PATH)
        print(f"[데이터] {len(df):,}개 페르소나 로드 완료")
        return df

    print(f"[데이터] HuggingFace 스트리밍 중... ({n:,}개, 최초 1회)")
    try:
        from datasets import load_dataset
    except ImportError:
        raise ImportError("pip install datasets 를 먼저 실행하세요.")

    dataset = load_dataset(
        "nvidia/Nemotron-Personas-Korea",
        split="train",
        streaming=True,
        trust_remote_code=True,
    )
    rows = []
    for i, row in enumerate(dataset):
        if i >= n:
            break
        rows.append(row)
        if (i + 1) % 5_000 == 0:
            print(f"  {i + 1:,} / {n:,} 로드...")

    df = pd.DataFrame(rows)
    try:
        df.to_parquet(CACHE_PATH, index=False)
        print(f"[데이터] 캐시 저장 완료: {CACHE_PATH}")
    except Exception:
        pass  # Cloud 환경에서 저장 불가 시 무시
    return df


# ── 필터 마스크 ────────────────────────────────────────────────────

def _build_mask(
    df: pd.DataFrame,
    age_min: int = 19,
    age_max: int = 99,
    sex: str = "모두",
    provinces: list[str] | None = None,
    education_levels: list[str] | None = None,
    occupation_keywords: list[str] | None = None,
    hobby_keywords: list[str] | None = None,
) -> pd.Series:
    mask = (df["age"] >= age_min) & (df["age"] <= age_max)

    if sex and sex != "모두":
        mask &= df["sex"] == sex

    if provinces:
        mask &= df["province"].isin(provinces)

    if education_levels:
        mask &= df["education_level"].isin(education_levels)

    if occupation_keywords:
        occ = pd.Series(False, index=df.index)
        for kw in occupation_keywords:
            occ |= df["occupation"].str.contains(kw, na=False, case=False)
        mask &= occ

    if hobby_keywords:
        hob = pd.Series(False, index=df.index)
        for kw in hobby_keywords:
            hob |= df["hobbies_and_interests"].str.contains(kw, na=False, case=False)
        mask &= hob

    return mask


# ── 공개 쿼리 함수 ────────────────────────────────────────────────

def filter_personas(
    age_min: int = 19,
    age_max: int = 99,
    sex: str = "모두",
    provinces: list[str] | None = None,
    education_levels: list[str] | None = None,
    occupation_keywords: list[str] | None = None,
    hobby_keywords: list[str] | None = None,
    sample_size: int = 30,
) -> dict:
    df = get_df()
    mask = _build_mask(df, age_min, age_max, sex, provinces,
                       education_levels, occupation_keywords, hobby_keywords)
    filtered = df[mask]
    total = len(filtered)

    if total == 0:
        return {"total_matching": 0, "personas": []}

    sample = filtered.sample(min(sample_size, total), random_state=42)
    keep = [
        "age", "sex", "province", "district", "occupation",
        "education_level", "marital_status", "family_type",
        "housing_type", "hobbies_and_interests_list", "skills_and_expertise_list",
    ]
    records = sample[[c for c in keep if c in sample.columns]].to_dict("records")
    for rec in records:
        for key in ("hobbies_and_interests_list", "skills_and_expertise_list"):
            if key in rec and isinstance(rec[key], str):
                try:
                    rec[key] = json.loads(rec[key])
                except Exception:
                    pass

    return {"total_matching": total, "sample_size": len(records), "personas": records}


def get_persona_statistics(filter_params: dict) -> dict:
    df = get_df()
    mask = _build_mask(df, **filter_params)
    filtered = df[mask]
    total = len(filtered)
    if total == 0:
        return {"total_matching": 0}

    stats: dict = {"total_matching": total}
    stats["age"] = {
        "mean": round(float(filtered["age"].mean()), 1),
        "median": int(filtered["age"].median()),
        "distribution": {
            "20대": int(((filtered["age"] >= 20) & (filtered["age"] < 30)).sum()),
            "30대": int(((filtered["age"] >= 30) & (filtered["age"] < 40)).sum()),
            "40대": int(((filtered["age"] >= 40) & (filtered["age"] < 50)).sum()),
            "50대": int(((filtered["age"] >= 50) & (filtered["age"] < 60)).sum()),
            "60대+": int((filtered["age"] >= 60).sum()),
        },
    }
    if "sex" in filtered.columns:
        stats["sex"] = filtered["sex"].value_counts().to_dict()
    if "province" in filtered.columns:
        stats["top_provinces"] = filtered["province"].value_counts().head(5).to_dict()
    if "education_level" in filtered.columns:
        stats["education"] = filtered["education_level"].value_counts().to_dict()
    if "occupation" in filtered.columns:
        stats["top_occupations"] = filtered["occupation"].value_counts().head(10).to_dict()
    if "housing_type" in filtered.columns:
        stats["housing_type"] = filtered["housing_type"].value_counts().to_dict()
    if "marital_status" in filtered.columns:
        stats["marital_status"] = filtered["marital_status"].value_counts().to_dict()
    return stats


def sample_persona_texts(
    filter_params: dict,
    fields: list[str] | None = None,
    n_samples: int = 5,
) -> dict:
    import random
    df = get_df()
    mask = _build_mask(df, **filter_params)
    filtered = df[mask]
    if len(filtered) == 0:
        return {"samples": []}

    default_fields = [
        "professional_persona", "hobbies_and_interests",
        "culinary_persona", "travel_persona", "family_persona",
        "cultural_background", "career_goals_and_ambitions",
    ]
    target = fields or default_fields
    available = [f for f in target if f in filtered.columns]
    meta = [f for f in ["age", "sex", "province", "occupation"] if f in filtered.columns]

    sample = filtered.sample(
        min(n_samples, len(filtered)),
        random_state=random.randint(0, 9999),
    )
    result = []
    for _, row in sample.iterrows():
        entry = {f: row[f] for f in meta if pd.notna(row.get(f))}
        for field in available:
            val = row.get(field)
            if pd.notna(val) and val:
                entry[field] = str(val)
        result.append(entry)

    return {"total_matching": len(filtered), "n_samples": len(result), "samples": result}
