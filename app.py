import json
from pathlib import Path

import pandas as pd
import streamlit as st

TODOS_PATH = Path("todos.json")


def normalize_task(task):
    if not isinstance(task, dict):
        return None
    task_name = str(task.get("Task", "")).strip()
    if not task_name:
        return None
    due_date = str(task.get("Due Date", ""))
    priority = str(task.get("Priority", "Medium"))
    if priority not in {"Low", "Medium", "High"}:
        priority = "Medium"
    done = bool(task.get("Done", False))
    return {"Task": task_name, "Due Date": due_date, "Priority": priority, "Done": done}


def load_tasks():
    try:
        if not TODOS_PATH.exists():
            return []
        content = TODOS_PATH.read_text(encoding="utf-8").strip()
        if not content:
            return []
        raw = json.loads(content)
        if not isinstance(raw, list):
            return []
        tasks = []
        for item in raw:
            cleaned = normalize_task(item)
            if cleaned is not None:
                tasks.append(cleaned)
        return tasks
    except (OSError, json.JSONDecodeError):
        return []


def save_tasks():
    TODOS_PATH.write_text(json.dumps(st.session_state.tasks, indent=2), encoding="utf-8")


st.set_page_config(page_title="My To-Do List", layout="wide")
st.title("My To-Do List")

if "tasks" not in st.session_state:
    st.session_state.tasks = load_tasks()

col1, col2 = st.columns([7, 3])

with col1:
    st.subheader("Task List")
    task_filter = st.radio("Filter tasks", ["All", "Active", "Completed"], horizontal=True)

    filtered_indices = []
    display_rows = []

    for i, task in enumerate(st.session_state.tasks):
        done = bool(task.get("Done", False))
        if task_filter == "Active" and done:
            continue
        if task_filter == "Completed" and not done:
            continue

        filtered_indices.append(i)
        display_rows.append(
            {
                "Task": f"✓ {task.get('Task', '')}" if done else task.get("Task", ""),
                "Due Date": task.get("Due Date"),
                "Priority": task.get("Priority", "Medium"),
                "Done": done,
            }
        )

    table_df = pd.DataFrame(display_rows, columns=["Task", "Due Date", "Priority", "Done"])
    if not table_df.empty:
        table_df["Due Date"] = pd.to_datetime(table_df["Due Date"], errors="coerce").dt.date

    edited_df = st.data_editor(
        table_df,
        hide_index=True,
        use_container_width=True,
        disabled=["Task", "Due Date", "Priority"],
        column_config={
            "Task": st.column_config.TextColumn("Task"),
            "Due Date": st.column_config.DateColumn("Due Date"),
            "Priority": st.column_config.TextColumn("Priority"),
            "Done": st.column_config.CheckboxColumn("Done"),
        },
    )

    for row_position, task_index in enumerate(filtered_indices):
        updated_done = bool(edited_df.iloc[row_position]["Done"])
        if st.session_state.tasks[task_index]["Done"] != updated_done:
            st.session_state.tasks[task_index]["Done"] = updated_done
            save_tasks()

    if filtered_indices:
        delete_columns = st.columns(len(filtered_indices))
        for row_position, task_index in enumerate(filtered_indices):
            button_label = f"Delete row {row_position + 1}"
            if delete_columns[row_position].button(button_label, key=f"delete_{task_index}"):
                st.session_state.tasks.pop(task_index)
                save_tasks()
                st.rerun()

    if st.button("Clear Completed", use_container_width=True):
        st.session_state.tasks = [task for task in st.session_state.tasks if not task.get("Done", False)]
        save_tasks()
        st.rerun()

with col2:
    st.subheader("Add a Task")
    task_name = st.text_input("Task name")
    due_date = st.date_input("Due date")
    priority = st.selectbox("Priority", ["Low", "Medium", "High"], index=1)

    if st.button("Add Task"):
        cleaned_name = task_name.strip()
        if cleaned_name:
            st.session_state.tasks.append(
                {
                    "Task": cleaned_name,
                    "Due Date": due_date.isoformat(),
                    "Priority": priority,
                    "Done": False,
                }
            )
            save_tasks()
