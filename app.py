import html
import json
import uuid
from datetime import datetime
from pathlib import Path

import streamlit as st

DATA_FILE = Path(__file__).parent / "todos.json"
CATEGORIES = ["업무", "개인", "기타"]
CATEGORY_COLORS = {
    "업무": ("#e3ecf3", "#2c6088"),
    "개인": ("#f6ead9", "#9a5c22"),
    "기타": ("#ece9f1", "#5c5878"),
}
KEYWORD_RULES = {
    "업무": [
        "회의", "미팅", "보고서", "프로젝트", "발표", "출근", "퇴근", "회사",
        "클라이언트", "이메일", "메일", "마감", "기획", "계약", "면접", "출장",
        "결재", "야근", "팀장", "상사", "컨퍼런스", "업무",
    ],
    "개인": [
        "운동", "헬스", "병원", "가족", "친구", "생일", "여행", "쇼핑", "취미",
        "독서", "공부", "데이트", "은행", "청소", "빨래", "요리", "강아지",
        "고양이", "산책", "영화",
    ],
}

st.set_page_config(page_title="할 일 관리", page_icon="✅", layout="centered")


def classify_category(title):
    for category, keywords in KEYWORD_RULES.items():
        for keyword in keywords:
            if keyword in title:
                return category, keyword
    return None


def load_todos():
    if not DATA_FILE.exists():
        return []
    try:
        data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        st.session_state.storage_warning = "저장된 데이터를 불러오지 못해 빈 목록으로 시작합니다."
        return []


def save_todos(todos):
    try:
        DATA_FILE.write_text(json.dumps(todos, ensure_ascii=False, indent=2), encoding="utf-8")
        st.session_state.storage_warning = None
    except OSError:
        st.session_state.storage_warning = "변경 내용을 저장하지 못했습니다. 디스크 공간을 확인해주세요."


if "todos" not in st.session_state:
    st.session_state.todos = load_todos()
if "active_category" not in st.session_state:
    st.session_state.active_category = "전체"
if "editing_id" not in st.session_state:
    st.session_state.editing_id = None
if "storage_warning" not in st.session_state:
    st.session_state.storage_warning = None


def add_todo(title, category):
    trimmed = title.strip()
    if not trimmed:
        return
    now = datetime.now().timestamp()
    st.session_state.todos.append(
        {
            "id": str(uuid.uuid4()),
            "title": trimmed,
            "category": category if category in CATEGORIES else "기타",
            "completed": False,
            "createdAt": now,
            "updatedAt": now,
        }
    )
    save_todos(st.session_state.todos)


def delete_todo(todo_id):
    st.session_state.todos = [t for t in st.session_state.todos if t["id"] != todo_id]
    save_todos(st.session_state.todos)


def toggle_complete(todo_id):
    for t in st.session_state.todos:
        if t["id"] == todo_id:
            t["completed"] = not t["completed"]
            t["updatedAt"] = datetime.now().timestamp()
            break
    save_todos(st.session_state.todos)


def edit_todo(todo_id, new_title, new_category):
    trimmed = new_title.strip()
    if not trimmed:
        return
    for t in st.session_state.todos:
        if t["id"] == todo_id:
            t["title"] = trimmed
            t["category"] = new_category if new_category in CATEGORIES else t["category"]
            t["updatedAt"] = datetime.now().timestamp()
            break
    save_todos(st.session_state.todos)


def get_filtered_todos():
    if st.session_state.active_category == "전체":
        return st.session_state.todos
    return [t for t in st.session_state.todos if t["category"] == st.session_state.active_category]


def calculate_progress(todos):
    total = len(todos)
    completed = sum(1 for t in todos if t["completed"])
    percent = round(completed / total * 100) if total else 0
    return completed, total, percent


st.markdown(
    """
    <style>
      div[data-testid="stVerticalBlockBorderWrapper"] { padding: 2px 0; }
      .category-badge {
        display: inline-block;
        font-size: 12px;
        font-weight: 600;
        padding: 3px 10px;
        border-radius: 999px;
        white-space: nowrap;
      }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("할 일 관리")

filtered = get_filtered_todos()
completed, total, percent = calculate_progress(filtered)
if total == 0:
    summary = "할 일 없음" if not st.session_state.todos else "해당 카테고리에 할 일 없음"
else:
    summary = f"{completed}/{total} 완료 · {percent}%"
st.caption(summary)
st.progress(percent / 100)

if st.session_state.storage_warning:
    st.error(st.session_state.storage_warning)

with st.form("add_form", clear_on_submit=True):
    input_cols = st.columns([3, 1, 1])
    new_title = input_cols[0].text_input(
        "할 일", placeholder="할 일을 입력하세요", label_visibility="collapsed"
    )
    new_category = input_cols[1].selectbox(
        "카테고리", CATEGORIES, index=2, label_visibility="collapsed"
    )
    submitted = input_cols[2].form_submit_button("추가", use_container_width=True)
    auto_classify = st.checkbox(
        "🔍 키워드로 자동 분류 (예: '회의' → 업무, '운동' → 개인)", value=True
    )
    if submitted:
        detected = classify_category(new_title) if auto_classify else None
        category_to_use = detected[0] if detected else new_category
        add_todo(new_title, category_to_use)
        if detected:
            st.toast(f"'{detected[1]}' 키워드로 '{detected[0]}'으로 자동 분류했어요.")
        st.rerun()

tab_cols = st.columns(4)
for col, cat in zip(tab_cols, ["전체"] + CATEGORIES):
    is_active = st.session_state.active_category == cat
    if col.button(
        cat,
        key=f"filter_{cat}",
        type="primary" if is_active else "secondary",
        use_container_width=True,
    ):
        st.session_state.active_category = cat
        st.rerun()

sorted_todos = sorted(filtered, key=lambda t: (t["completed"], t["createdAt"]))

if not sorted_todos:
    empty_message = (
        "할 일이 없습니다. 새로운 할 일을 추가해보세요."
        if not st.session_state.todos
        else "이 카테고리에는 할 일이 없습니다."
    )
    st.info(empty_message)
else:
    for todo in sorted_todos:
        with st.container(border=True):
            if st.session_state.editing_id == todo["id"]:
                cols = st.columns([3, 1.2, 1, 1])
                edited_title = cols[0].text_input(
                    "제목",
                    value=todo["title"],
                    key=f"edit_title_{todo['id']}",
                    label_visibility="collapsed",
                )
                edited_category = cols[1].selectbox(
                    "카테고리",
                    CATEGORIES,
                    index=CATEGORIES.index(todo["category"]),
                    key=f"edit_cat_{todo['id']}",
                    label_visibility="collapsed",
                )
                auto_reclassify = cols[1].checkbox(
                    "🔍 자동 재분류",
                    value=False,
                    key=f"auto_reclassify_{todo['id']}",
                )
                if cols[2].button("저장", key=f"save_{todo['id']}", use_container_width=True):
                    detected = classify_category(edited_title) if auto_reclassify else None
                    category_to_use = detected[0] if detected else edited_category
                    edit_todo(todo["id"], edited_title, category_to_use)
                    st.session_state.editing_id = None
                    if detected:
                        st.toast(f"'{detected[1]}' 키워드로 '{detected[0]}'으로 자동 분류했어요.")
                    st.rerun()
                if cols[3].button("취소", key=f"cancel_{todo['id']}", use_container_width=True):
                    st.session_state.editing_id = None
                    st.rerun()
            else:
                cols = st.columns([0.5, 3, 1, 0.8, 0.8])
                checked = cols[0].checkbox(
                    "완료",
                    value=todo["completed"],
                    key=f"check_{todo['id']}",
                    label_visibility="collapsed",
                )
                if checked != todo["completed"]:
                    toggle_complete(todo["id"])
                    st.rerun()

                safe_title = html.escape(todo["title"])
                if todo["completed"]:
                    cols[1].markdown(
                        f"<span style='text-decoration: line-through; color: var(--text-color, gray); opacity: 0.7;'>{safe_title}</span>",
                        unsafe_allow_html=True,
                    )
                else:
                    cols[1].markdown(safe_title)

                bg, fg = CATEGORY_COLORS[todo["category"]]
                cols[2].markdown(
                    f"<span class='category-badge' style='background:{bg};color:{fg};'>{todo['category']}</span>",
                    unsafe_allow_html=True,
                )

                if cols[3].button("수정", key=f"edit_{todo['id']}", use_container_width=True):
                    st.session_state.editing_id = todo["id"]
                    st.rerun()
                if cols[4].button("삭제", key=f"delete_{todo['id']}", use_container_width=True):
                    delete_todo(todo["id"])
                    st.rerun()
