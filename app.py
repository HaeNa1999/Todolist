import streamlit as st
import json
import uuid
from datetime import datetime
from pathlib import Path

# ── 설정 ──────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="할 일 관리",
    page_icon="📋",
    layout="centered",
    initial_sidebar_state="collapsed",
)

st.markdown("""
<style>
.task-badge {
    display: inline-block;
    padding: 2px 10px;
    border-radius: 20px;
    font-size: 11px;
    font-weight: 600;
}
.badge-work  { background: #EAF0F8; color: #3A6A9A; }
.badge-life  { background: #EAF2EC; color: #3A7A52; }
.badge-study { background: #F2EAF8; color: #7A4A9A; }
</style>
""", unsafe_allow_html=True)

# ── 상수 ──────────────────────────────────────────────────────────────────────
STORAGE_FILE = Path("tasks.json")

CAT_KR        = {"work": "업무", "life": "개인", "study": "공부"}
CAT_FROM      = {"업무": "work", "개인": "life",  "공부": "study"}
CAT_BADGE_CLS = {"work": "badge-work", "life": "badge-life", "study": "badge-study"}

# ── 데이터 ────────────────────────────────────────────────────────────────────
def load_tasks() -> list:
    if STORAGE_FILE.exists():
        try:
            data = json.loads(STORAGE_FILE.read_text(encoding="utf-8"))
            return data if isinstance(data, list) else []
        except Exception:
            return []
    return []

def save_tasks() -> None:
    STORAGE_FILE.write_text(
        json.dumps(st.session_state.tasks, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

# ── 세션 초기화 ───────────────────────────────────────────────────────────────
if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()
if "editing_id" not in st.session_state:
    st.session_state.editing_id = None

# ── 액션 ──────────────────────────────────────────────────────────────────────
def add_task(text: str, category: str) -> None:
    st.session_state.tasks.insert(0, {
        "id":        str(uuid.uuid4()),
        "text":      text.strip(),
        "category":  category,
        "completed": False,
        "createdAt": datetime.now().isoformat(),
    })
    save_tasks()

def toggle_task(task_id: str) -> None:
    for t in st.session_state.tasks:
        if t["id"] == task_id:
            t["completed"] = not t["completed"]
    save_tasks()

def delete_task(task_id: str) -> None:
    st.session_state.tasks = [t for t in st.session_state.tasks if t["id"] != task_id]
    if st.session_state.editing_id == task_id:
        st.session_state.editing_id = None
    save_tasks()

def commit_edit(task_id: str, new_text: str) -> None:
    text = new_text.strip()
    if text:
        for t in st.session_state.tasks:
            if t["id"] == task_id:
                t["text"] = text
    st.session_state.editing_id = None
    save_tasks()

def clear_completed() -> None:
    st.session_state.tasks = [t for t in st.session_state.tasks if not t["completed"]]
    save_tasks()

# ── UI 컴포넌트 ───────────────────────────────────────────────────────────────
def render_progress(task_list: list) -> None:
    total = len(task_list)
    done  = sum(1 for t in task_list if t["completed"])
    pct   = done / total if total > 0 else 0.0   # 0/0 방지

    c_left, c_right = st.columns([8, 2])
    c_left.caption(f"완료 **{done}** / 전체 **{total}**")
    c_right.caption(f"**{int(pct * 100)}%**")
    st.progress(pct)


def render_task(task: dict, prefix: str) -> None:
    tid        = task["id"]
    is_editing = st.session_state.editing_id == tid
    badge_cls  = CAT_BADGE_CLS.get(task["category"], "")
    badge_lbl  = CAT_KR.get(task["category"], "")

    c_toggle, c_body, c_act1, c_act2 = st.columns([0.55, 5.2, 1.0, 1.0])

    # 완료 토글 버튼
    with c_toggle:
        icon = "✅" if task["completed"] else "⬜"
        if st.button(icon, key=f"{prefix}t_{tid}", help="완료 전환", use_container_width=True):
            toggle_task(tid)
            st.rerun()

    # 본문: 편집 모드 or 일반 표시
    with c_body:
        if is_editing:
            st.text_input(
                "수정",
                value=task["text"],
                key=f"{prefix}i_{tid}",
                label_visibility="collapsed",
            )
        else:
            color = "#B0ACA6" if task["completed"] else "#1A1A1A"
            deco  = "line-through" if task["completed"] else "none"
            badge = f'<span class="task-badge {badge_cls}">{badge_lbl}</span>'
            st.markdown(
                f'<p style="margin:6px 0 2px;color:{color};text-decoration:{deco}">'
                f'{task["text"]}</p>{badge}',
                unsafe_allow_html=True,
            )

    # 편집 ↔ 저장 버튼
    with c_act1:
        st.write("")
        if is_editing:
            if st.button("저장", key=f"{prefix}s_{tid}", use_container_width=True, type="primary"):
                commit_edit(tid, st.session_state.get(f"{prefix}i_{tid}", task["text"]))
                st.rerun()
        else:
            if st.button("✏️", key=f"{prefix}e_{tid}", help="수정", use_container_width=True):
                st.session_state.editing_id = tid
                st.rerun()

    # 삭제 ↔ 취소 버튼
    with c_act2:
        st.write("")
        if is_editing:
            if st.button("취소", key=f"{prefix}c_{tid}", use_container_width=True):
                st.session_state.editing_id = None
                st.rerun()
        else:
            if st.button("🗑️", key=f"{prefix}d_{tid}", help="삭제", use_container_width=True):
                delete_task(tid)
                st.rerun()


def render_task_list(tasks: list, prefix: str, empty_msg: str) -> None:
    if not tasks:
        st.info(empty_msg, icon="📋")
        return
    for i, task in enumerate(tasks):
        render_task(task, prefix)
        if i < len(tasks) - 1:
            st.divider()


# ── 메인 UI ───────────────────────────────────────────────────────────────────
today = datetime.now()
st.markdown(
    f"### 할 일 관리 "
    f"<small style='color:#B0ACA6;font-weight:400'>{today.month}월 {today.day}일</small>",
    unsafe_allow_html=True,
)
st.write("")

# 입력 폼
with st.form("add_form", clear_on_submit=True):
    c1, c2, c3 = st.columns([4.5, 1.5, 1])
    with c1:
        new_text = st.text_input(
            "할 일", placeholder="할 일을 입력하세요...", label_visibility="collapsed"
        )
    with c2:
        cat_label = st.selectbox(
            "카테고리", list(CAT_FROM.keys()), label_visibility="collapsed"
        )
    with c3:
        submitted = st.form_submit_button("추가", use_container_width=True, type="primary")

    if submitted:
        if new_text.strip():
            add_task(new_text, CAT_FROM[cat_label])
            st.rerun()
        else:
            st.warning("할 일 내용을 입력해 주세요.")

st.write("")

# 탭 카운터 계산
def count_incomplete(cat: str | None = None) -> int:
    return sum(
        1 for t in st.session_state.tasks
        if not t["completed"] and (cat is None or t["category"] == cat)
    )

# 탭 필터
tab_all, tab_work, tab_life, tab_study = st.tabs([
    f"전체 {count_incomplete()}",
    f"업무 {count_incomplete('work')}",
    f"개인 {count_incomplete('life')}",
    f"공부 {count_incomplete('study')}",
])

tasks_all   = st.session_state.tasks
tasks_work  = [t for t in st.session_state.tasks if t["category"] == "work"]
tasks_life  = [t for t in st.session_state.tasks if t["category"] == "life"]
tasks_study = [t for t in st.session_state.tasks if t["category"] == "study"]

with tab_all:
    render_progress(tasks_all)
    st.write("")
    render_task_list(tasks_all, "a_", "아직 할 일이 없어요. 위에서 첫 번째 할 일을 추가해 보세요.")

with tab_work:
    render_progress(tasks_work)
    st.write("")
    render_task_list(tasks_work, "w_", "업무 카테고리에 할 일이 없어요.")

with tab_life:
    render_progress(tasks_life)
    st.write("")
    render_task_list(tasks_life, "l_", "개인 카테고리에 할 일이 없어요.")

with tab_study:
    render_progress(tasks_study)
    st.write("")
    render_task_list(tasks_study, "s_", "공부 카테고리에 할 일이 없어요.")

# 완료 항목 일괄 삭제
if any(t["completed"] for t in st.session_state.tasks):
    st.write("")
    st.divider()
    if st.button("완료 항목 삭제", help="체크된 항목을 모두 삭제합니다"):
        clear_completed()
        st.rerun()
