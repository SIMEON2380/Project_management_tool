from datetime import date, datetime
from html import escape
import random
from uuid import uuid4

import pandas as pd
import requests
import streamlit as st


API_URL = "https://worklog.elitemind.uk/project-api"

STATUSES = ["Not Started", "In Progress", "Blocked", "Completed"]
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
MONTH_NAMES = [
    "January", "February", "March", "April", "May", "June",
    "July", "August", "September", "October", "November", "December",
]
BOOK_STATUSES = ["Planned", "Reading", "Finished", "Paused"]
DEVELOPMENT_STATUSES = ["Not Started", "In Progress", "Completed"]


st.set_page_config(page_title="Project Management Tool", layout="wide")


st.markdown(
    """
    <style>
    .block-container {
        padding-top: 2rem;
        padding-left: 2rem;
        padding-right: 2rem;
        padding-bottom: 1rem;
        max-width: 95%;
    }

    h1 {
        margin-top: 0rem;
        margin-bottom: 1rem;
        line-height: 1.2;
    }

    hr {
        margin-top: 0.45rem !important;
        margin-bottom: 0.45rem !important;
    }

    .status-pill {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-bottom: 0.35rem;
    }

    .pill-not-started { background: #475569; color: white; }
    .pill-progress { background: #2563eb; color: white; }
    .pill-blocked { background: #dc2626; color: white; }
    .pill-completed { background: #16a34a; color: white; }

    .priority-low { background: #64748b; color: white; }
    .priority-medium { background: #2563eb; color: white; }
    .priority-high { background: #f97316; color: white; }
    .priority-urgent { background: #dc2626; color: white; }

    .priority-badge {
        display: inline-block;
        padding: 0.2rem 0.55rem;
        border-radius: 999px;
        font-size: 0.75rem;
        font-weight: 700;
        margin-top: 0.25rem;
        margin-bottom: 0.25rem;
    }

    .dashboard-card {
        border: 1px solid rgba(128, 128, 128, 0.25);
        border-radius: 0.9rem;
        padding: 1rem;
        margin-bottom: 0.75rem;
    }

    .dashboard-card-title {
        font-size: 0.85rem;
        opacity: 0.75;
        margin-bottom: 0.25rem;
    }

    .dashboard-card-value {
        font-size: 2rem;
        font-weight: 700;
        line-height: 1.1;
    }

    .comment-box {
        border-left: 3px solid rgba(128, 128, 128, 0.5);
        padding-left: 0.6rem;
        margin-bottom: 0.6rem;
    }

    .floating-quote-card {
        position: fixed;
        right: 1.1rem;
        bottom: 1.1rem;
        z-index: 1000;
        width: min(350px, 32vw);
        max-height: 35vh;
        overflow: auto;
        padding: 1rem 1.1rem;
        border: 1px solid rgba(148, 163, 184, 0.45);
        border-left: 4px solid #a78bfa;
        border-radius: 0.8rem;
        background: rgba(23, 26, 34, 0.97);
        color: #f8fafc;
        box-shadow: 0 8px 30px rgba(0, 0, 0, 0.35);
        backdrop-filter: blur(8px);
    }

    .floating-quote-text {
        font-size: 0.98rem;
        line-height: 1.45;
        font-style: italic;
        white-space: pre-wrap;
    }

    .floating-quote-source {
        margin-top: 0.65rem;
        font-size: 0.78rem;
        opacity: 0.78;
    }

    @media (max-width: 800px) {
        .floating-quote-card {
            position: static;
            width: auto;
            margin: 0.75rem 0;
        }
    }

    div.stButton > button,
    div[data-testid="stFormSubmitButton"] button {
        padding: 0.35rem 0.8rem;
        font-size: 14px;
        min-height: 2.2rem;
        border-radius: 0.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


st.title("📌 Project Management Tool")


def api_headers():
    token = st.session_state.get("access_token")
    if token:
        return {"Authorization": f"Bearer {token}"}
    return {}


def api_get(path):
    try:
        return requests.get(f"{API_URL}{path}", headers=api_headers(), timeout=20)
    except requests.RequestException as e:
        st.error(f"API connection error: {e}")
        return None


def api_post(path, payload):
    try:
        return requests.post(
            f"{API_URL}{path}",
            json=payload,
            headers=api_headers(),
            timeout=20,
        )
    except requests.RequestException as e:
        st.error(f"API connection error: {e}")
        return None


def api_put(path, payload):
    try:
        return requests.put(
            f"{API_URL}{path}",
            json=payload,
            headers=api_headers(),
            timeout=20,
        )
    except requests.RequestException as e:
        st.error(f"API connection error: {e}")
        return None


def api_delete(path):
    try:
        return requests.delete(f"{API_URL}{path}", headers=api_headers(), timeout=20)
    except requests.RequestException as e:
        st.error(f"API connection error: {e}")
        return None


if "logged_in" not in st.session_state:
    st.session_state.logged_in = False

if "access_token" not in st.session_state:
    st.session_state.access_token = None

if "user" not in st.session_state:
    st.session_state.user = None

if "page" not in st.session_state:
    st.session_state.page = "Dashboard"


def login_page():
    st.subheader("Login")

    email = st.text_input("Email", value="")
    password = st.text_input("Password", type="password", value="")

    if st.button("Login"):
        if not email or not password:
            st.warning("Enter email and password.")
            return

        try:
            response = requests.post(
                f"{API_URL}/login",
                json={"email": email, "password": password},
                timeout=20,
            )
        except requests.RequestException as e:
            st.error(f"API connection error: {e}")
            return

        if response.status_code == 200:
            data = response.json()
            st.session_state.logged_in = True
            st.session_state.access_token = data.get("access_token")
            st.session_state.user = data.get("user")
            st.success("Login successful.")
            st.rerun()
        else:
            try:
                detail = response.json().get("detail", response.text)
            except Exception:
                detail = response.text
            st.error(f"Login failed: {detail}")


def get_users():
    response = api_get("/users")
    if response and response.status_code == 200:
        return response.json()
    return []


def get_tasks(include_archived_completed=True):
    path = "/tasks"
    if not include_archived_completed:
        path += "?include_archived_completed=false"

    response = api_get(path)
    if response and response.status_code == 200:
        return response.json()
    return []


def get_task_comments(task_id):
    response = api_get(f"/tasks/{task_id}/comments")
    if response and response.status_code == 200:
        return response.json()
    return []


def get_audit_logs():
    response = api_get("/audit-logs")
    if response and response.status_code == 200:
        return response.json()
    return []


def get_personal_development_plans():
    response = api_get("/personal-development/plans")
    if response and response.status_code == 200:
        return response.json()
    return []


def get_book_quotes():
    response = api_get("/book-quotes")
    if response and response.status_code == 200:
        return response.json()
    return []


def book_quote_payload(quote):
    return {
        "quote": quote.get("quote", "").strip(),
        "book_title": quote.get("book_title", "").strip(),
        "author": quote.get("author", "").strip(),
        "page_number": quote.get("page_number", "").strip(),
        "tags": [tag.strip() for tag in quote.get("tags", []) if tag.strip()],
        "reflection": quote.get("reflection", "").strip(),
        "is_favorite": bool(quote.get("is_favorite", False)),
    }


def save_book_quote(quote, success_message):
    response = api_put(
        f"/book-quotes/{quote['id']}",
        book_quote_payload(quote),
    )
    if response and response.status_code == 200:
        st.success(success_message)
        st.rerun()
    else:
        error = response.text if response else "No response from API"
        st.error(f"Could not save the quote: {error}")


def render_floating_quote(quote):
    if not quote:
        return

    quote_text = escape(str(quote.get("quote", "")))
    book_title = escape(str(quote.get("book_title", "")))
    author = escape(str(quote.get("author", "")))
    page_number = escape(str(quote.get("page_number", "")))
    source_parts = [part for part in (book_title, author) if part]
    if page_number:
        source_parts.append(f"p. {page_number}")
    source = " · ".join(source_parts)

    st.markdown(
        f"""
        <div class="floating-quote-card">
            <div class="floating-quote-text">“{quote_text}”</div>
            <div class="floating-quote-source">{source}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def personal_development_payload(plan):
    fields = [
        "year",
        "theme",
        "subtitle",
        "scripture_reference",
        "scripture_text",
        "purpose",
        "vision",
        "action_steps",
        "desired_outcome",
        "months",
        "book_log",
        "quarterly_reflections",
        "goals",
    ]
    return {field: plan.get(field) for field in fields}


def save_personal_development_plan(plan, success_message):
    response = api_put(
        f"/personal-development/plans/{plan['id']}",
        personal_development_payload(plan),
    )
    if response and response.status_code == 200:
        st.success(success_message)
        st.rerun()
    else:
        error = response.text if response else "No response from API"
        st.error(f"Could not save the personal development plan: {error}")


def new_book_log_entry(month_number, title):
    return {
        "id": uuid4().hex,
        "month_number": int(month_number),
        "title": title.strip(),
        "status": "Planned",
        "started_on": "",
        "finished_on": "",
        "key_takeaways": "",
        "scripture_notes": "",
        "applied_action": "",
        "comments": [],
    }


def blank_monthly_plan():
    return [
        {
            "month_number": number,
            "month_name": month_name,
            "theme": "",
            "focus": "",
            "books": [],
            "message_series": "Love Series by Colin Smith",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        }
        for number, month_name in enumerate(MONTH_NAMES, start=1)
    ]


def blank_quarterly_reflections():
    return [
        {
            "quarter": quarter,
            "revealed": "",
            "growth": "",
            "adjustments": "",
        }
        for quarter in range(1, 5)
    ]


def build_2026_plan_template():
    months = [
        {
            "month_number": 1,
            "month_name": "January",
            "theme": "Love",
            "focus": "Understand and apply the principles of love.",
            "books": ["The True Nature of God", "Spirit, Soul, and Body"],
            "message_series": "Love Series by Colin Smith",
            "action_points": [
                "Affirm the good qualities in my spirit (Philemon 1:6)."
            ],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 2,
            "month_name": "February",
            "theme": "Joy",
            "focus": "Express the joy of the Lord in daily life.",
            "books": ["The Effects of Praise", "Harnessing Your Emotions"],
            "message_series": "Praise Series by Andrew Wommack",
            "action_points": ["Celebrate and express gratitude for the joy within."],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 3,
            "month_name": "March",
            "theme": "Peace",
            "focus": "Live and express God's peace.",
            "books": ["A Better Way to Pray", "The New You and the Holy Spirit"],
            "message_series": "Led by the Spirit",
            "action_points": [
                "Listen to the A Better Way to Pray series and practise it.",
                "Practice stillness and trust in God's plan.",
            ],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 4,
            "month_name": "April",
            "theme": "Patience",
            "focus": "Practice patience and trust God's timing.",
            "books": ["The Power of Imagination", "Hardness of Heart"],
            "message_series": "Message of the Cross by Colin Smith; Why I Believe in Jesus by Adrian Rogers",
            "action_points": ["Celebrate and express patience within yourself."],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 5,
            "month_name": "May",
            "theme": "Kindness",
            "focus": "Show kindness through words and actions.",
            "books": ["Financial Stewardship", "Effortless Change"],
            "message_series": "",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 6,
            "month_name": "June",
            "theme": "Goodness",
            "focus": "Reflect God's goodness in every area of life.",
            "books": ["Don't Limit God: Imagine Yourself Successful", "Who Told You That You Were Naked?"],
            "message_series": "",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 7,
            "month_name": "July",
            "theme": "Faithfulness",
            "focus": "Celebrate God's faithfulness and remain steadfast.",
            "books": [
                "How to Find, Follow, and Fulfil God's Will",
                "Living in the Balance of Grace and Faith",
            ],
            "message_series": "",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 8,
            "month_name": "August",
            "theme": "Gentleness",
            "focus": "Express gentleness in all relationships.",
            "books": ["Christian Philosophy", "Self-Centeredness: The Root of All Grief"],
            "message_series": "",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 9,
            "month_name": "September",
            "theme": "Self-Control",
            "focus": "Strengthen discipline and consistency.",
            "books": ["God Wants You Well", "You've Already Got It!"],
            "message_series": "",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 10,
            "month_name": "October",
            "theme": "Focus",
            "focus": "Stay spiritually and mentally focused.",
            "books": ["10 Reasons It's Better to Have the Holy Spirit", "Believer's Authority"],
            "message_series": "",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 11,
            "month_name": "November",
            "theme": "Wisdom",
            "focus": "Apply godly wisdom in decisions and relationships.",
            "books": ["Seven Steps to Victory", "Discover the Keys to Staying Full of God"],
            "message_series": "",
            "action_points": [],
            "reflection": "",
            "status": "Not Started",
        },
        {
            "month_number": 12,
            "month_name": "December",
            "theme": "Reflection & Renewal",
            "focus": "Reflect on the year and renew spiritual focus.",
            "books": [],
            "message_series": "",
            "action_points": ["Review key lessons and journal personal growth."],
            "reflection": "",
            "status": "Not Started",
        },
    ]

    book_log = [
        new_book_log_entry(month["month_number"], title)
        for month in months
        for title in month["books"]
    ]

    goals = [
        {
            "id": uuid4().hex,
            "category": "Build My House",
            "title": "Select and engage a good architect",
            "next_action": "Research options and arrange initial discussions.",
            "due_date": "",
            "status": "Not Started",
            "notes": "",
        },
        {
            "id": uuid4().hex,
            "category": "Build My House",
            "title": "Assess the two-taxi funding idea",
            "next_action": "Check purchase costs, operating costs, and likely income.",
            "due_date": "",
            "status": "Not Started",
            "notes": "The plan says to do this if possible.",
        },
        {
            "id": uuid4().hex,
            "category": "UK Property",
            "title": "Research investment areas and set a target",
            "next_action": "Compare areas and set a savings or investment target.",
            "due_date": "",
            "status": "Not Started",
            "notes": "",
        },
        {
            "id": uuid4().hex,
            "category": "Career Development",
            "title": "Continue developing Business Analysis skills",
            "next_action": "Choose a relevant course and define what skill it should build.",
            "due_date": "",
            "status": "Not Started",
            "notes": "",
        },
        {
            "id": uuid4().hex,
            "category": "Business",
            "title": "Explore starting a business in the UK",
            "next_action": "Write down and assess one business idea.",
            "due_date": "",
            "status": "Not Started",
            "notes": "",
        },
    ]

    return {
        "year": 2026,
        "theme": "The Year of the Word",
        "subtitle": "Year of Establishment",
        "scripture_reference": "Psalm 112:8",
        "scripture_text": "His heart is established; he shall not be afraid until he sees his desire upon his enemies.",
        "purpose": "To read the entire Bible strategically and deepen my understanding of God's Word.",
        "vision": "To know my inheritance in Christ and live it out daily.",
        "action_steps": [
            "Hear the Word consistently.",
            "Believe in God's love for me.",
            "Speak faith-filled words.",
            "Seek God with all my heart and stay focused.",
            "Walk in forgiveness.",
            "Speak to my mountains with authority.",
        ],
        "desired_outcome": "To be fully persuaded about my inheritance in Christ and build a deep relationship with God, Jesus, the Holy Spirit, and myself.",
        "months": months,
        "book_log": book_log,
        "quarterly_reflections": blank_quarterly_reflections(),
        "goals": goals,
    }


def build_blank_year_plan(year, theme, subtitle, scripture_reference, scripture_text, purpose, vision, action_steps, desired_outcome):
    return {
        "year": int(year),
        "theme": theme.strip(),
        "subtitle": subtitle.strip(),
        "scripture_reference": scripture_reference.strip(),
        "scripture_text": scripture_text.strip(),
        "purpose": purpose.strip(),
        "vision": vision.strip(),
        "action_steps": [line.strip() for line in action_steps.splitlines() if line.strip()],
        "desired_outcome": desired_outcome.strip(),
        "months": blank_monthly_plan(),
        "book_log": [],
        "quarterly_reflections": blank_quarterly_reflections(),
        "goals": [],
    }


def sidebar():
    user = st.session_state.user or {}
    user_id = user.get("id")
    st.session_state.setdefault("quote_spotlight_visible", True)
    if st.session_state.get("quote_spotlight_owner_id") != user_id:
        st.session_state.quote_spotlight_owner_id = user_id
        st.session_state.quote_spotlight_id = None
        st.session_state.quote_spotlight_visible = True

    with st.sidebar:
        st.success(f"Logged in as {user.get('full_name', 'User')}")
        st.write(f"Role: {user.get('role', 'user')}")

        if st.button("Logout"):
            st.session_state.logged_in = False
            st.session_state.access_token = None
            st.session_state.user = None
            st.rerun()

        st.write("Menu")

        pages = [
            "Dashboard",
            "Kanban Board",
            "Create Task",
            "Personal Development",
            "Book Quotes",
            "User Management",
            "Audit Logs",
        ]

        if user.get("role") != "admin":
            pages = [
                "Dashboard",
                "Kanban Board",
                "Create Task",
                "Personal Development",
                "Book Quotes",
            ]

        page = st.radio(
            "",
            pages,
            index=pages.index(st.session_state.page)
            if st.session_state.page in pages
            else 0,
        )

        st.session_state.page = page

        st.divider()
        st.markdown("**Quote spotlight**")
        quotes = get_book_quotes()
        quote_ids = {int(quote["id"]) for quote in quotes}
        selected_quote_id = st.session_state.get("quote_spotlight_id")
        if selected_quote_id not in quote_ids and quotes:
            selected_quote_id = random.choice(quotes)["id"]
            st.session_state.quote_spotlight_id = selected_quote_id

        if quotes:
            if st.button("Show another quote", key="show_another_spotlight_quote"):
                other_quotes = [
                    quote for quote in quotes
                    if int(quote["id"]) != int(selected_quote_id)
                ]
                next_quote = random.choice(other_quotes or quotes)
                st.session_state.quote_spotlight_id = int(next_quote["id"])
                st.rerun()

            spotlight_visible = st.session_state.get("quote_spotlight_visible", True)
            button_label = "Hide floating quote" if spotlight_visible else "Show floating quote"
            if st.button(button_label, key="toggle_quote_spotlight"):
                st.session_state.quote_spotlight_visible = not spotlight_visible
                st.rerun()
        else:
            st.caption("Save a book quote and one can appear here across the app.")

    selected_quote = next(
        (
            quote for quote in quotes
            if int(quote["id"]) == int(st.session_state.get("quote_spotlight_id") or -1)
        ),
        None,
    )
    return selected_quote if st.session_state.get("quote_spotlight_visible", True) else None


def dashboard_card(title, value):
    st.markdown(
        f"""
        <div class="dashboard-card">
            <div class="dashboard-card-title">{escape(str(title))}</div>
            <div class="dashboard-card-value">{escape(str(value))}</div>
        </div>
        """,
        unsafe_allow_html=True,
    )


def dashboard_page():
    st.subheader("Dashboard")

    tasks = get_tasks()

    if not tasks:
        st.info("No tasks found.")
        return

    df = pd.DataFrame(tasks)

    if "status" not in df.columns:
        df["status"] = ""

    if "priority" not in df.columns:
        df["priority"] = ""

    total_tasks = len(df)
    not_started = len(df[df["status"] == "Not Started"])
    in_progress = len(df[df["status"] == "In Progress"])
    blocked = len(df[df["status"] == "Blocked"])
    completed = len(df[df["status"] == "Completed"])
    urgent = len(df[df["priority"] == "Urgent"])

    col1, col2, col3, col4, col5, col6 = st.columns(6)

    with col1:
        dashboard_card("Total Tasks", total_tasks)
    with col2:
        dashboard_card("Not Started", not_started)
    with col3:
        dashboard_card("In Progress", in_progress)
    with col4:
        dashboard_card("Blocked", blocked)
    with col5:
        dashboard_card("Completed", completed)
    with col6:
        dashboard_card("Urgent", urgent)

    st.divider()
    st.subheader("Task List")

    preferred_columns = [
        "id",
        "title",
        "description",
        "status",
        "priority",
        "due_date",
        "assigned_to_name",
        "created_by_name",
        "created_at",
        "updated_at",
    ]

    visible_columns = [col for col in preferred_columns if col in df.columns]
    table_df = df[visible_columns].copy() if visible_columns else df.copy()

    table_df = table_df.rename(
        columns={
            "id": "ID",
            "title": "Title",
            "description": "Description",
            "status": "Status",
            "priority": "Priority",
            "due_date": "Due Date",
            "assigned_to_name": "Assigned To",
            "created_by_name": "Created By",
            "created_at": "Created At",
            "updated_at": "Updated At",
        }
    )

    st.dataframe(table_df, use_container_width=True, hide_index=True)


def create_task_page():
    st.subheader("Create Task")

    users = get_users()

    if not users:
        st.warning("No users found. Create a user first.")
        return

    user_options = {
        f"{u.get('full_name')} ({u.get('role')})": u.get("id")
        for u in users
    }

    with st.form("create_task_form"):
        title = st.text_input("Task Title", placeholder="Enter task title")
        description = st.text_area(
            "Description",
            placeholder="Enter task description",
            height=140,
        )

        col1, col2 = st.columns(2)

        with col1:
            status = st.selectbox("Status", STATUSES)

        with col2:
            priority = st.selectbox("Priority", PRIORITIES)

        col3, col4 = st.columns(2)

        with col3:
            due_date = st.date_input("Due Date", value=date.today())

        with col4:
            assigned_to_label = st.selectbox("Assign To", list(user_options.keys()))

        submitted = st.form_submit_button("Save Task")

        if submitted:
            if not title.strip():
                st.error("Task title is required.")
                return

            payload = {
                "title": title.strip(),
                "description": description.strip(),
                "status": status,
                "priority": priority,
                "due_date": due_date.strftime("%Y-%m-%d"),
                "assigned_to_id": user_options[assigned_to_label],
            }

            response = api_post("/tasks", payload)

            if response and response.status_code in [200, 201]:
                st.success("Task created successfully.")
                st.rerun()
            else:
                error = response.text if response else "No response from API"
                st.error(f"Failed to create task: {error}")


def get_status_pill_class(status):
    if status == "Not Started":
        return "pill-not-started"
    if status == "In Progress":
        return "pill-progress"
    if status == "Blocked":
        return "pill-blocked"
    if status == "Completed":
        return "pill-completed"
    return "pill-not-started"


def get_priority_class(priority):
    if priority == "Low":
        return "priority-low"
    if priority == "Medium":
        return "priority-medium"
    if priority == "High":
        return "priority-high"
    if priority == "Urgent":
        return "priority-urgent"
    return "priority-low"


def move_task(task_id, new_status):
    response = api_put(f"/tasks/{task_id}/status", {"status": new_status})

    if response and response.status_code == 200:
        st.success("Task updated.")
        st.rerun()

    error = response.text if response else "No response from API"
    st.error(f"Failed to update task: {error}")


def delete_task(task_id):
    response = api_delete(f"/tasks/{task_id}")

    if response and response.status_code in [200, 204]:
        st.success("Task deleted.")
        st.rerun()

    error = response.text if response else "No response from API"
    st.error(f"Failed to delete task: {error}")


def delete_comment(comment_id):
    response = api_delete(f"/comments/{comment_id}")

    if response and response.status_code == 200:
        st.success("Comment deleted.")
        st.rerun()

    error = response.text if response else "No response from API"
    st.error(f"Failed to delete comment: {error}")


def safe_due_date(value):
    try:
        if value:
            return pd.to_datetime(value).date()
    except Exception:
        pass
    return date.today()


def kanban_page():
    st.subheader("Kanban Board")
    st.caption(
        "Completed tasks older than 7 days are hidden here. Show them in Search and Filters when needed; they remain saved."
    )

    with st.expander("🔎 Search and Filters"):
        search = st.text_input("Search tasks", placeholder="Search title or description")
        priority_filter = st.selectbox("Priority", ["All"] + PRIORITIES)
        assigned_filter = st.text_input("Assigned person contains", placeholder="Example: Simeon")
        show_archived_completed = st.checkbox(
            "Show completed tasks older than 7 days",
            help="Older completed tasks stay saved and can be shown here whenever you need them.",
        )

    tasks = get_tasks(include_archived_completed=show_archived_completed)

    if not tasks:
        if show_archived_completed:
            st.info("No tasks found.")
        else:
            st.info("No current tasks found. Turn on the archive option above to include older completed tasks.")
        return

    filtered_tasks = []
    for task in tasks:
        title = str(task.get("title", ""))
        description = str(task.get("description", ""))
        priority = str(task.get("priority", ""))
        assigned_name = str(task.get("assigned_to_name", ""))

        matches_search = True
        matches_priority = True
        matches_assigned = True

        if search:
            search_lower = search.lower()
            matches_search = search_lower in title.lower() or search_lower in description.lower()

        if priority_filter != "All":
            matches_priority = priority == priority_filter

        if assigned_filter:
            matches_assigned = assigned_filter.lower() in assigned_name.lower()

        if matches_search and matches_priority and matches_assigned:
            filtered_tasks.append(task)

    cols = st.columns(len(STATUSES))

    for index, status in enumerate(STATUSES):
        with cols[index]:
            pill_class = get_status_pill_class(status)
            status_tasks = [task for task in filtered_tasks if task.get("status") == status]

            st.markdown(
                f"""
                <span class="status-pill {pill_class}">{escape(status)}</span>
                <div>{len(status_tasks)} task(s)</div>
                """,
                unsafe_allow_html=True,
            )

            if not status_tasks:
                st.caption("No tasks")

            for task in status_tasks:
                task_id = task.get("id")
                priority = str(task.get("priority", "Low"))
                priority_class = get_priority_class(priority)

                with st.container(border=True):
                    st.markdown(f"**{task.get('title', '')}**")

                    if task.get("description"):
                        st.caption(str(task.get("description", "")))

                    st.caption(f"👤 {task.get('assigned_to_name', 'Unassigned')}")

                    st.markdown(
                        f"""
                        <span class="priority-badge {priority_class}">
                            ⚡ {escape(priority)}
                        </span>
                        """,
                        unsafe_allow_html=True,
                    )

                    st.caption(f"📅 {task.get('due_date', '')}")

                    if status == "Completed":
                        completed_at = task.get("completed_at")
                        if completed_at:
                            completed_date = pd.to_datetime(
                                completed_at, utc=True, errors="coerce"
                            )
                            if pd.notna(completed_date):
                                st.caption(
                                    f"✅ Completed on {completed_date.strftime('%Y-%m-%d')}"
                                )
                            else:
                                st.caption("✅ Completion date unavailable")
                        else:
                            st.caption("✅ Completion date not recorded")

                    col_edit, col_delete = st.columns(2)

                    with col_edit:
                        with st.expander("✏️ Edit"):
                            new_title = st.text_input(
                                "Title",
                                value=str(task.get("title", "")),
                                key=f"edit_title_{task_id}",
                            )

                            new_description = st.text_area(
                                "Description",
                                value=str(task.get("description", "")),
                                key=f"edit_description_{task_id}",
                            )

                            new_priority = st.selectbox(
                                "Priority",
                                PRIORITIES,
                                index=PRIORITIES.index(task.get("priority"))
                                if task.get("priority") in PRIORITIES
                                else 0,
                                key=f"edit_priority_{task_id}",
                            )

                            new_due_date = st.date_input(
                                "Due Date",
                                value=safe_due_date(task.get("due_date")),
                                key=f"edit_due_date_{task_id}",
                            )

                            new_completed_date = None
                            if task.get("status") == "Completed":
                                new_completed_date = st.date_input(
                                    "Completed Date",
                                    value=safe_due_date(task.get("completed_at")),
                                    key=f"edit_completed_date_{task_id}",
                                )

                            if st.button("Save", key=f"save_edit_{task_id}"):
                                payload = {
                                    "title": new_title,
                                    "description": new_description,
                                    "status": task.get("status"),
                                    "priority": new_priority,
                                    "due_date": new_due_date.strftime("%Y-%m-%d"),
                                    "assigned_to_id": task.get("assigned_to_id"),
                                    "completed_at": (
                                        f"{new_completed_date.isoformat()}T00:00:00"
                                        if new_completed_date is not None
                                        else None
                                    ),
                                }

                                response = api_put(f"/tasks/{task_id}", payload)

                                if response and response.status_code == 200:
                                    st.success("Task updated.")
                                    st.rerun()

                                error = response.text if response else "No response from API"
                                st.error(f"Failed to update task: {error}")

                    with col_delete:
                        with st.expander("🗑️ Delete"):
                            st.warning("This will delete the task.")
                            confirm = st.checkbox("Confirm delete", key=f"confirm_delete_{task_id}")

                            if st.button("Delete", key=f"delete_{task_id}", disabled=not confirm):
                                delete_task(task_id)

                    with st.expander("💬 Comments"):
                        comments = get_task_comments(task_id)

                        if comments:
                            st.write("Saved comments")
                            for comment in comments:
                                comment_id = comment.get("id")
                                user_name = comment.get("user_name", "Unknown User")
                                comment_text_existing = comment.get("comment", "")
                                created_at = comment.get("created_at", "")

                                st.markdown(
                                    f"""
                                    <div class="comment-box">
                                        <strong>{escape(str(user_name))}</strong><br>
                                        <small>{escape(str(created_at))}</small><br>
                                        {escape(str(comment_text_existing))}
                                    </div>
                                    """,
                                    unsafe_allow_html=True,
                                )

                                current_user = st.session_state.user or {}
                                can_delete = (
                                    current_user.get("role") == "admin"
                                    or current_user.get("id") == comment.get("user_id")
                                )

                                if can_delete:
                                    if st.button("Delete Comment", key=f"delete_comment_{comment_id}"):
                                        delete_comment(comment_id)
                        else:
                            st.caption("No comments yet.")

                        st.divider()

                        comment_text = st.text_area(
                            "Add comment",
                            key=f"comment_text_{task_id}",
                            placeholder="Write a comment...",
                        )

                        if st.button("Add Comment", key=f"add_comment_{task_id}"):
                            if not comment_text.strip():
                                st.warning("Comment cannot be empty.")
                            else:
                                response = api_post(
                                    "/comments",
                                    {
                                        "task_id": task_id,
                                        "user_id": st.session_state.user.get("id"),
                                        "comment": comment_text.strip(),
                                    },
                                )

                                if response and response.status_code in [200, 201]:
                                    st.success("Comment added.")
                                    st.rerun()
                                else:
                                    error = response.text if response else "No response from API"
                                    st.error(f"Failed to add comment: {error}")

                    with st.expander("📎 Files"):
                        st.caption("File upload section placeholder. Backend upload support can be connected next.")

                    current_index = STATUSES.index(status)
                    left_status = STATUSES[current_index - 1] if current_index > 0 else None
                    right_status = STATUSES[current_index + 1] if current_index < len(STATUSES) - 1 else None

                    left_col, right_col = st.columns(2)

                    with left_col:
                        if left_status:
                            if st.button("⬅️ Move Left", key=f"left_{task_id}"):
                                move_task(task_id, left_status)

                    with right_col:
                        if right_status:
                            if st.button("Move Right ➡️", key=f"right_{task_id}"):
                                move_task(task_id, right_status)


def personal_development_page():
    st.subheader("Personal Development")
    st.caption("Keep yearly themes, monthly focus, reading notes, reviews, and life goals together.")

    plans = get_personal_development_plans()

    with st.expander("Create a yearly plan", expanded=not plans):
        with st.form("create_personal_development_plan_form"):
            year = st.number_input(
                "Year",
                min_value=2000,
                max_value=2100,
                value=2026,
                step=1,
            )
            use_2026_template = st.checkbox(
                "Pre-fill with my 2026 plan",
                value=True,
                help="This loads the monthly themes, books, scripture, and goals from your 2026 plan.",
            )
            theme = st.text_input("Yearly theme", value="The Year of the Word")
            subtitle = st.text_input("Supporting theme", value="Year of Establishment")
            scripture_reference = st.text_input("Scripture reference", value="Psalm 112:8")
            scripture_text = st.text_area(
                "Scripture text",
                value="His heart is established; he shall not be afraid until he sees his desire upon his enemies.",
                height=90,
            )
            purpose = st.text_area(
                "Purpose",
                value="To read the entire Bible strategically and deepen my understanding of God's Word.",
                height=80,
            )
            vision = st.text_area(
                "Vision",
                value="To know my inheritance in Christ and live it out daily.",
                height=80,
            )
            action_steps_text = st.text_area(
                "Yearly practices (one per line)",
                value="Hear the Word consistently.\nBelieve in God's love for me.\nSpeak faith-filled words.\nSeek God with all my heart and stay focused.\nWalk in forgiveness.\nSpeak to my mountains with authority.",
                height=150,
            )
            desired_outcome = st.text_area(
                "Desired outcome",
                value="To be fully persuaded about my inheritance in Christ and build a deep relationship with God, Jesus, the Holy Spirit, and myself.",
                height=90,
            )
            create_plan = st.form_submit_button("Create year plan")

            if create_plan:
                if not theme.strip():
                    st.error("Enter a yearly theme first.")
                elif int(year) == 2026 and use_2026_template:
                    plan_data = build_2026_plan_template()
                    plan_data.update(
                        {
                            "year": int(year),
                            "theme": theme.strip(),
                            "subtitle": subtitle.strip(),
                            "scripture_reference": scripture_reference.strip(),
                            "scripture_text": scripture_text.strip(),
                            "purpose": purpose.strip(),
                            "vision": vision.strip(),
                            "action_steps": [
                                line.strip()
                                for line in action_steps_text.splitlines()
                                if line.strip()
                            ],
                            "desired_outcome": desired_outcome.strip(),
                        }
                    )
                    response = api_post("/personal-development/plans", plan_data)
                    if response and response.status_code in [200, 201]:
                        st.success("Your 2026 plan was created with its monthly themes and reading list.")
                        st.rerun()
                    else:
                        error = response.text if response else "No response from API"
                        st.error(f"Could not create the plan: {error}")
                else:
                    plan_data = build_blank_year_plan(
                        year,
                        theme,
                        subtitle,
                        scripture_reference,
                        scripture_text,
                        purpose,
                        vision,
                        action_steps_text,
                        desired_outcome,
                    )
                    response = api_post("/personal-development/plans", plan_data)
                    if response and response.status_code in [200, 201]:
                        st.success("Your yearly plan was created.")
                        st.rerun()
                    else:
                        error = response.text if response else "No response from API"
                        st.error(f"Could not create the plan: {error}")

    if not plans:
        st.info("Create a year plan above to start recording your monthly focus and reading.")
        return

    plan_by_id = {int(plan["id"]): plan for plan in plans}
    selected_plan_id = st.selectbox(
        "Choose a year",
        options=list(plan_by_id.keys()),
        format_func=lambda plan_id: (
            f"{plan_by_id[plan_id]['year']} — {plan_by_id[plan_id]['theme']}"
        ),
        key="personal_development_selected_plan",
    )
    plan = plan_by_id[selected_plan_id]

    st.markdown(f"## {plan['year']} — {escape(plan.get('theme') or '')}")
    if plan.get("subtitle"):
        st.caption(plan["subtitle"])
    if plan.get("scripture_reference"):
        st.markdown(f"**{escape(plan['scripture_reference'])}**")
    if plan.get("scripture_text"):
        st.caption(plan["scripture_text"])

    books = plan.get("book_log") or []
    finished_books = sum(1 for book in books if book.get("status") == "Finished")
    completed_months = sum(
        1 for month in (plan.get("months") or []) if month.get("status") == "Completed"
    )
    recorded_reviews = sum(
        1
        for review in (plan.get("quarterly_reflections") or [])
        if any(
            str(review.get(field, "")).strip()
            for field in ("revealed", "growth", "adjustments")
        )
    )
    metric1, metric2, metric3 = st.columns(3)
    with metric1:
        st.metric("Books finished", f"{finished_books} / {len(books)}")
    with metric2:
        st.metric("Monthly focuses completed", f"{completed_months} / 12")
    with metric3:
        st.metric("Quarter reviews recorded", recorded_reviews)

    annual_tab, monthly_tab, reading_tab, review_tab, goals_tab = st.tabs(
        ["Annual Theme", "Monthly Focus", "Reading Log", "Quarterly Reviews", "Life Goals"]
    )

    with annual_tab:
        st.write("This is the yearly anchor. The month and review sections below stay linked to it.")
        with st.form(f"edit_annual_theme_{plan['id']}"):
            new_theme = st.text_input("Yearly theme", value=plan.get("theme", ""))
            new_subtitle = st.text_input("Supporting theme", value=plan.get("subtitle", ""))
            new_scripture_reference = st.text_input(
                "Scripture reference", value=plan.get("scripture_reference", "")
            )
            new_scripture_text = st.text_area(
                "Scripture text", value=plan.get("scripture_text", ""), height=90
            )
            new_purpose = st.text_area("Purpose", value=plan.get("purpose", ""), height=80)
            new_vision = st.text_area("Vision", value=plan.get("vision", ""), height=80)
            new_action_steps = st.text_area(
                "Yearly practices (one per line)",
                value="\n".join(plan.get("action_steps") or []),
                height=150,
            )
            new_desired_outcome = st.text_area(
                "Desired outcome", value=plan.get("desired_outcome", ""), height=90
            )
            save_annual = st.form_submit_button("Save yearly theme")

        if save_annual:
            plan.update(
                {
                    "theme": new_theme.strip(),
                    "subtitle": new_subtitle.strip(),
                    "scripture_reference": new_scripture_reference.strip(),
                    "scripture_text": new_scripture_text.strip(),
                    "purpose": new_purpose.strip(),
                    "vision": new_vision.strip(),
                    "action_steps": [
                        line.strip()
                        for line in new_action_steps.splitlines()
                        if line.strip()
                    ],
                    "desired_outcome": new_desired_outcome.strip(),
                }
            )
            save_personal_development_plan(plan, "Yearly theme saved.")

    with monthly_tab:
        month_rows = sorted(plan.get("months") or [], key=lambda item: item.get("month_number", 0))
        if not month_rows:
            month_rows = blank_monthly_plan()
            plan["months"] = month_rows

        month_by_number = {int(item["month_number"]): item for item in month_rows}
        selected_month_number = st.selectbox(
            "Month",
            options=list(month_by_number.keys()),
            format_func=lambda number: (
                f"{month_by_number[number].get('month_name', MONTH_NAMES[number - 1])} — "
                f"{month_by_number[number].get('theme') or 'Add a theme'}"
            ),
            key=f"personal_development_month_{plan['id']}",
        )
        month = month_by_number[selected_month_number]
        month_name = month.get("month_name") or MONTH_NAMES[selected_month_number - 1]
        st.markdown(f"### {month_name}")
        st.caption(
            f"Yearly connection: {plan.get('theme', '')}"
            + (f" · {plan.get('scripture_reference', '')}" if plan.get("scripture_reference") else "")
        )

        with st.form(f"edit_month_{plan['id']}_{selected_month_number}"):
            month_theme = st.text_input(
                "Monthly theme", value=month.get("theme", ""), key=f"month_theme_{plan['id']}_{selected_month_number}"
            )
            month_focus = st.text_area(
                "Focus", value=month.get("focus", ""), height=80, key=f"month_focus_{plan['id']}_{selected_month_number}"
            )
            theme_connection = st.text_area(
                "How does this month connect to the yearly theme?",
                value=month.get("yearly_connection", ""),
                height=70,
                key=f"month_connection_{plan['id']}_{selected_month_number}",
            )
            planned_books_text = st.text_area(
                "Books planned (one title per line)",
                value="\n".join(month.get("books") or []),
                height=100,
                key=f"month_books_{plan['id']}_{selected_month_number}",
            )
            message_series = st.text_area(
                "Message series or other resources",
                value=month.get("message_series", ""),
                height=70,
                key=f"month_series_{plan['id']}_{selected_month_number}",
            )
            action_points_text = st.text_area(
                "Action points (one per line)",
                value="\n".join(month.get("action_points") or []),
                height=100,
                key=f"month_actions_{plan['id']}_{selected_month_number}",
            )
            month_reflection = st.text_area(
                "Month-end reflection",
                value=month.get("reflection", ""),
                height=100,
                key=f"month_reflection_{plan['id']}_{selected_month_number}",
            )
            old_status = month.get("status", "Not Started")
            month_status = st.selectbox(
                "Progress",
                DEVELOPMENT_STATUSES,
                index=DEVELOPMENT_STATUSES.index(old_status)
                if old_status in DEVELOPMENT_STATUSES
                else 0,
                key=f"month_status_{plan['id']}_{selected_month_number}",
            )
            save_month = st.form_submit_button("Save monthly focus")

        if save_month:
            planned_books = [
                line.strip() for line in planned_books_text.splitlines() if line.strip()
            ]
            month.update(
                {
                    "month_name": month_name,
                    "theme": month_theme.strip(),
                    "focus": month_focus.strip(),
                    "yearly_connection": theme_connection.strip(),
                    "books": planned_books,
                    "message_series": message_series.strip(),
                    "action_points": [
                        line.strip() for line in action_points_text.splitlines() if line.strip()
                    ],
                    "reflection": month_reflection.strip(),
                    "status": month_status,
                }
            )
            existing_titles = {
                (int(book.get("month_number", 0)), book.get("title", "").casefold())
                for book in (plan.get("book_log") or [])
            }
            for title in planned_books:
                key = (selected_month_number, title.casefold())
                if key not in existing_titles:
                    plan.setdefault("book_log", []).append(
                        new_book_log_entry(selected_month_number, title)
                    )
                    existing_titles.add(key)
            save_personal_development_plan(plan, f"{month_name} focus saved.")

    with reading_tab:
        st.write("Book records stay here after completion, with their notes and application comments.")
        month_rows = sorted(plan.get("months") or [], key=lambda item: item.get("month_number", 0))
        month_names_by_number = {
            int(item["month_number"]): item.get("month_name", MONTH_NAMES[int(item["month_number"]) - 1])
            for item in month_rows
        }
        if not month_names_by_number:
            month_names_by_number = {number: name for number, name in enumerate(MONTH_NAMES, start=1)}

        with st.expander("Add a book to the reading log"):
            with st.form(f"add_book_log_{plan['id']}"):
                reading_month = st.selectbox(
                    "Month", list(month_names_by_number.keys()),
                    format_func=lambda number: month_names_by_number[number],
                    key=f"new_book_month_{plan['id']}",
                )
                reading_title = st.text_input("Book title", key=f"new_book_title_{plan['id']}")
                add_book = st.form_submit_button("Add book")

            if add_book:
                if not reading_title.strip():
                    st.error("Enter a book title.")
                else:
                    existing = any(
                        int(item.get("month_number", 0)) == int(reading_month)
                        and item.get("title", "").casefold() == reading_title.strip().casefold()
                        for item in (plan.get("book_log") or [])
                    )
                    if existing:
                        st.warning("That book is already listed for this month.")
                    else:
                        plan.setdefault("book_log", []).append(
                            new_book_log_entry(reading_month, reading_title)
                        )
                        month = next(
                            item for item in plan["months"]
                            if int(item.get("month_number", 0)) == int(reading_month)
                        )
                        planned_titles = list(month.get("books") or [])
                        planned_titles.append(reading_title.strip())
                        month["books"] = planned_titles
                        save_personal_development_plan(plan, "Book added to the reading log.")

        books = plan.get("book_log") or []
        month_filter_options = [0] + list(month_names_by_number.keys())
        selected_book_month = st.selectbox(
            "Show books",
            month_filter_options,
            format_func=lambda number: "All months" if number == 0 else month_names_by_number[number],
            key=f"book_log_filter_{plan['id']}",
        )
        filtered_books = [
            (index, book)
            for index, book in enumerate(books)
            if selected_book_month == 0
            or int(book.get("month_number", 0)) == selected_book_month
        ]
        if not filtered_books:
            st.info("No books are listed for this selection yet. Add one above or enter planned books in Monthly Focus.")

        for book_index, book in filtered_books:
            month_number = int(book.get("month_number", 1))
            month_name = month_names_by_number.get(month_number, MONTH_NAMES[month_number - 1])
            title = book.get("title", "Untitled book")
            with st.expander(f"{month_name} · {title} · {book.get('status', 'Planned')}"):
                with st.form(f"edit_book_{plan['id']}_{book.get('id', book_index)}"):
                    book_status = st.selectbox(
                        "Reading status",
                        BOOK_STATUSES,
                        index=BOOK_STATUSES.index(book.get("status", "Planned"))
                        if book.get("status", "Planned") in BOOK_STATUSES
                        else 0,
                        key=f"book_status_{plan['id']}_{book.get('id', book_index)}",
                    )
                    started_on = st.text_input(
                        "Started (YYYY-MM-DD)",
                        value=book.get("started_on", ""),
                        key=f"book_started_{plan['id']}_{book.get('id', book_index)}",
                    )
                    finished_on = st.text_input(
                        "Finished (YYYY-MM-DD)",
                        value=book.get("finished_on", ""),
                        key=f"book_finished_{plan['id']}_{book.get('id', book_index)}",
                    )
                    key_takeaways = st.text_area(
                        "Key takeaways",
                        value=book.get("key_takeaways", ""),
                        key=f"book_takeaways_{plan['id']}_{book.get('id', book_index)}",
                    )
                    scripture_notes = st.text_area(
                        "Scripture or passages to remember",
                        value=book.get("scripture_notes", ""),
                        key=f"book_scripture_{plan['id']}_{book.get('id', book_index)}",
                    )
                    applied_action = st.text_area(
                        "How I am applying this",
                        value=book.get("applied_action", ""),
                        key=f"book_application_{plan['id']}_{book.get('id', book_index)}",
                    )
                    save_book = st.form_submit_button("Save book record")

                if save_book:
                    book.update(
                        {
                            "status": book_status,
                            "started_on": started_on.strip(),
                            "finished_on": finished_on.strip(),
                            "key_takeaways": key_takeaways.strip(),
                            "scripture_notes": scripture_notes.strip(),
                            "applied_action": applied_action.strip(),
                        }
                    )
                    save_personal_development_plan(plan, "Book record saved.")

                st.markdown("**Comments and reading notes**")
                for comment in book.get("comments", []):
                    if isinstance(comment, dict):
                        timestamp = comment.get("created_at", "")
                        comment_text = comment.get("text", "")
                    else:
                        timestamp = ""
                        comment_text = str(comment)
                    st.caption(f"{timestamp} · {comment_text}" if timestamp else comment_text)

                with st.form(f"add_book_comment_{plan['id']}_{book.get('id', book_index)}"):
                    new_comment = st.text_area(
                        "Add a comment or reflection",
                        key=f"book_comment_text_{plan['id']}_{book.get('id', book_index)}",
                    )
                    add_comment = st.form_submit_button("Add comment")

                if add_comment:
                    if not new_comment.strip():
                        st.warning("Write a comment first.")
                    else:
                        book.setdefault("comments", []).append(
                            {
                                "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
                                "text": new_comment.strip(),
                            }
                        )
                        save_personal_development_plan(plan, "Reading comment saved.")

    with review_tab:
        st.write("Use these reviews to connect what you learned with changes in faith, habits, and decisions.")
        reflections = plan.get("quarterly_reflections") or blank_quarterly_reflections()
        plan["quarterly_reflections"] = reflections
        quarter_labels = {
            1: "Quarter 1 · January–March",
            2: "Quarter 2 · April–June",
            3: "Quarter 3 · July–September",
            4: "Quarter 4 · October–December",
        }
        selected_quarter = st.selectbox(
            "Quarter", [1, 2, 3, 4], format_func=lambda quarter: quarter_labels[quarter],
            key=f"quarter_select_{plan['id']}",
        )
        review = next(
            (item for item in reflections if int(item.get("quarter", 0)) == selected_quarter),
            {"quarter": selected_quarter, "revealed": "", "growth": "", "adjustments": ""},
        )
        st.markdown("**What has God revealed to me this season?**")
        st.markdown("**How have I grown in faith, discipline, and understanding?**")
        st.markdown("**What adjustments should I make for the next quarter?**")
        with st.form(f"quarterly_review_{plan['id']}_{selected_quarter}"):
            revealed = st.text_area("What has God revealed to me this season?", value=review.get("revealed", ""))
            growth = st.text_area("How have I grown in faith, discipline, and understanding?", value=review.get("growth", ""))
            adjustments = st.text_area("What adjustments should I make for the next quarter?", value=review.get("adjustments", ""))
            save_review = st.form_submit_button("Save quarterly review")
        if save_review:
            review.update({"quarter": selected_quarter, "revealed": revealed.strip(), "growth": growth.strip(), "adjustments": adjustments.strip()})
            if review not in reflections:
                reflections.append(review)
            save_personal_development_plan(plan, "Quarterly review saved.")

    with goals_tab:
        st.write("Turn broad goals into a next action you can review and update.")
        with st.expander("Add a life goal"):
            with st.form(f"add_personal_goal_{plan['id']}"):
                goal_category = st.selectbox(
                    "Area",
                    ["Build My House", "UK Property", "Career Development", "Business", "Other"],
                    key=f"goal_category_{plan['id']}",
                )
                goal_title = st.text_input("Goal", key=f"goal_title_{plan['id']}")
                goal_action = st.text_area("Next action", key=f"goal_action_{plan['id']}")
                goal_due_date = st.text_input("Target date (YYYY-MM-DD)", key=f"goal_due_{plan['id']}")
                goal_notes = st.text_area("Notes", key=f"goal_notes_{plan['id']}")
                add_goal = st.form_submit_button("Add goal")
            if add_goal:
                if not goal_title.strip():
                    st.error("Enter a goal title.")
                else:
                    plan.setdefault("goals", []).append(
                        {
                            "id": uuid4().hex,
                            "category": goal_category,
                            "title": goal_title.strip(),
                            "next_action": goal_action.strip(),
                            "due_date": goal_due_date.strip(),
                            "status": "Not Started",
                            "notes": goal_notes.strip(),
                        }
                    )
                    save_personal_development_plan(plan, "Life goal added.")

        goals = plan.get("goals") or []
        if not goals:
            st.info("No life goals added yet.")
        for goal_index, goal in enumerate(goals):
            with st.expander(f"{goal.get('category', 'Goal')} · {goal.get('title', 'Untitled goal')}"):
                with st.form(f"edit_goal_{plan['id']}_{goal.get('id', goal_index)}"):
                    goal_status = st.selectbox(
                        "Progress",
                        DEVELOPMENT_STATUSES,
                        index=DEVELOPMENT_STATUSES.index(goal.get("status", "Not Started"))
                        if goal.get("status", "Not Started") in DEVELOPMENT_STATUSES
                        else 0,
                        key=f"goal_status_edit_{plan['id']}_{goal.get('id', goal_index)}",
                    )
                    goal_next_action = st.text_area(
                        "Next action", value=goal.get("next_action", ""),
                        key=f"goal_next_edit_{plan['id']}_{goal.get('id', goal_index)}",
                    )
                    goal_target_date = st.text_input(
                        "Target date (YYYY-MM-DD)", value=goal.get("due_date", ""),
                        key=f"goal_due_edit_{plan['id']}_{goal.get('id', goal_index)}",
                    )
                    goal_note_text = st.text_area(
                        "Notes", value=goal.get("notes", ""),
                        key=f"goal_notes_edit_{plan['id']}_{goal.get('id', goal_index)}",
                    )
                    save_goal = st.form_submit_button("Save goal")
                if save_goal:
                    goal.update(
                        {
                            "status": goal_status,
                            "next_action": goal_next_action.strip(),
                            "due_date": goal_target_date.strip(),
                            "notes": goal_note_text.strip(),
                        }
                    )
                    save_personal_development_plan(plan, "Life goal saved.")


def book_quotes_page():
    st.subheader("Book Quotes")
    st.caption(
        "Save passages that stay with you, note where they came from, and record how you want to apply them."
    )

    plans = get_personal_development_plans()
    reading_list_books = sorted(
        {
            str(book.get("title", "")).strip()
            for plan in plans
            for book in (plan.get("book_log") or [])
            if str(book.get("title", "")).strip()
        },
        key=str.casefold,
    )
    quotes = get_book_quotes()

    with st.expander("Save a quote", expanded=not quotes):
        with st.form("create_book_quote_form"):
            manual_book_option = "Enter a book manually"
            book_choices = [manual_book_option] + reading_list_books
            selected_book = st.selectbox(
                "Book",
                book_choices,
                help="Choose a title from your Reading Log, or enter another book.",
                key="new_quote_book_choice",
            )
            if selected_book == manual_book_option:
                book_title = st.text_input("Book title", key="new_quote_book_title")
            else:
                book_title = selected_book

            author = st.text_input("Author", key="new_quote_author")
            quote_text = st.text_area(
                "Quote",
                height=120,
                placeholder="Write or paste the passage you want to remember...",
                key="new_quote_text",
            )
            page_number = st.text_input(
                "Page or location",
                placeholder="For example: page 42 or Chapter 3",
                key="new_quote_page",
            )
            tags_text = st.text_input(
                "Tags (comma-separated)",
                placeholder="faith, patience, identity",
                key="new_quote_tags",
            )
            reflection = st.text_area(
                "My reflection or how I will apply this",
                height=90,
                key="new_quote_reflection",
            )
            is_favorite = st.checkbox("Add to favourites", key="new_quote_favorite")
            save_quote = st.form_submit_button("Save quote")

        if save_quote:
            if not str(book_title).strip():
                st.error("Enter or select the book title.")
            elif not quote_text.strip():
                st.error("Enter the quote you want to save.")
            else:
                payload = {
                    "quote": quote_text.strip(),
                    "book_title": str(book_title).strip(),
                    "author": author.strip(),
                    "page_number": page_number.strip(),
                    "tags": [
                        tag.strip()
                        for tag in tags_text.split(",")
                        if tag.strip()
                    ],
                    "reflection": reflection.strip(),
                    "is_favorite": is_favorite,
                }
                response = api_post("/book-quotes", payload)
                if response and response.status_code in [200, 201]:
                    st.session_state.quote_spotlight_id = response.json().get("id")
                    st.session_state.quote_spotlight_visible = True
                    st.success("Quote saved. It can now appear in your quote spotlight.")
                    st.rerun()
                else:
                    error = response.text if response else "No response from API"
                    st.error(f"Could not save the quote: {error}")

    quotes = get_book_quotes()
    if not quotes:
        st.info("Your quote library is empty. Save a quote above to get started.")
        return

    favorite_count = sum(1 for quote in quotes if quote.get("is_favorite"))
    represented_books = len({quote.get("book_title", "") for quote in quotes})
    metric1, metric2, metric3 = st.columns(3)
    with metric1:
        st.metric("Saved quotes", len(quotes))
    with metric2:
        st.metric("Favourite quotes", favorite_count)
    with metric3:
        st.metric("Books represented", represented_books)

    st.markdown("### Your quote library")
    filter_col1, filter_col2, filter_col3 = st.columns([3, 2, 1])
    with filter_col1:
        search_text = st.text_input(
            "Search quotes, books, tags, or reflections",
            key="book_quote_search",
        ).strip().casefold()
    with filter_col2:
        book_filter_options = ["All books"] + sorted(
            {quote.get("book_title", "") for quote in quotes if quote.get("book_title")},
            key=str.casefold,
        )
        book_filter = st.selectbox(
            "Filter by book",
            book_filter_options,
            key="book_quote_book_filter",
        )
    with filter_col3:
        favorites_only = st.checkbox("Favourites only", key="book_quote_favorites_only")

    filtered_quotes = []
    for quote in quotes:
        searchable = " ".join(
            [
                quote.get("quote", ""),
                quote.get("book_title", ""),
                quote.get("author", ""),
                quote.get("reflection", ""),
                " ".join(quote.get("tags") or []),
            ]
        ).casefold()
        if search_text and search_text not in searchable:
            continue
        if book_filter != "All books" and quote.get("book_title") != book_filter:
            continue
        if favorites_only and not quote.get("is_favorite"):
            continue
        filtered_quotes.append(quote)

    if not filtered_quotes:
        st.info("No saved quotes match these filters.")

    for quote in filtered_quotes:
        quote_id = int(quote["id"])
        favorite_mark = "⭐ " if quote.get("is_favorite") else ""
        title = quote.get("book_title", "Untitled book")
        quote_preview = " ".join(quote.get("quote", "").split())
        if len(quote_preview) > 72:
            quote_preview = quote_preview[:69] + "..."
        with st.expander(f"{favorite_mark}{title} · “{quote_preview}”"):
            quote_text_safe = escape(str(quote.get("quote", "")))
            st.markdown(
                f"<blockquote>{quote_text_safe}</blockquote>",
                unsafe_allow_html=True,
            )
            source_parts = [
                str(part)
                for part in (
                    quote.get("author", ""),
                    f"Page/location {quote.get('page_number')}"
                    if quote.get("page_number")
                    else "",
                )
                if part
            ]
            if source_parts:
                st.caption(" · ".join(source_parts))
            tags = quote.get("tags") or []
            if tags:
                st.caption("Tags: " + ", ".join(str(tag) for tag in tags))
            if quote.get("reflection"):
                st.markdown("**My reflection / application**")
                st.write(quote["reflection"])

            with st.form(f"edit_book_quote_{quote_id}"):
                edited_book = st.text_input(
                    "Book title",
                    value=quote.get("book_title", ""),
                    key=f"edit_quote_book_{quote_id}",
                )
                edited_author = st.text_input(
                    "Author",
                    value=quote.get("author", ""),
                    key=f"edit_quote_author_{quote_id}",
                )
                edited_quote = st.text_area(
                    "Quote",
                    value=quote.get("quote", ""),
                    height=100,
                    key=f"edit_quote_text_{quote_id}",
                )
                edited_page = st.text_input(
                    "Page or location",
                    value=quote.get("page_number", ""),
                    key=f"edit_quote_page_{quote_id}",
                )
                edited_tags = st.text_input(
                    "Tags (comma-separated)",
                    value=", ".join(quote.get("tags") or []),
                    key=f"edit_quote_tags_{quote_id}",
                )
                edited_reflection = st.text_area(
                    "My reflection or application",
                    value=quote.get("reflection", ""),
                    key=f"edit_quote_reflection_{quote_id}",
                )
                edited_favorite = st.checkbox(
                    "Favourite",
                    value=bool(quote.get("is_favorite")),
                    key=f"edit_quote_favorite_{quote_id}",
                )
                save_quote_changes = st.form_submit_button("Save changes")

            if save_quote_changes:
                if not edited_book.strip() or not edited_quote.strip():
                    st.error("Book title and quote text are required.")
                else:
                    quote.update(
                        {
                            "book_title": edited_book.strip(),
                            "author": edited_author.strip(),
                            "quote": edited_quote.strip(),
                            "page_number": edited_page.strip(),
                            "tags": [
                                tag.strip()
                                for tag in edited_tags.split(",")
                                if tag.strip()
                            ],
                            "reflection": edited_reflection.strip(),
                            "is_favorite": edited_favorite,
                        }
                    )
                    save_book_quote(quote, "Quote updated.")

            confirm_delete = st.checkbox(
                "Confirm I want to delete this quote",
                key=f"confirm_delete_quote_{quote_id}",
            )
            if st.button(
                "Delete quote",
                key=f"delete_book_quote_{quote_id}",
                disabled=not confirm_delete,
            ):
                response = api_delete(f"/book-quotes/{quote_id}")
                if response and response.status_code == 200:
                    if st.session_state.get("quote_spotlight_id") == quote_id:
                        st.session_state.quote_spotlight_id = None
                    st.success("Quote deleted.")
                    st.rerun()
                else:
                    error = response.text if response else "No response from API"
                    st.error(f"Could not delete the quote: {error}")


def user_management_page():
    st.subheader("User Management")

    current_user = st.session_state.user or {}

    if current_user.get("role") != "admin":
        st.warning("Only admins can access user management.")
        return

    users = get_users()

    st.write("Existing Users")

    if users:
        st.dataframe(pd.DataFrame(users), use_container_width=True)
    else:
        st.info("No users found.")

    st.divider()
    st.write("Create New User")

    with st.form("create_user_form"):
        full_name = st.text_input("Full Name")
        email = st.text_input("Email")
        password = st.text_input("Password", type="password")
        role = st.selectbox("Role", ["user", "admin"])

        submitted = st.form_submit_button("Create User")

        if submitted:
            if not full_name or not email or not password:
                st.error("Full name, email and password are required.")
                return

            payload = {
                "full_name": full_name.strip(),
                "email": email.strip(),
                "password": password,
                "role": role,
            }

            response = api_post("/users", payload)

            if response and response.status_code in [200, 201]:
                st.success("User created successfully.")
                st.rerun()
            else:
                error = response.text if response else "No response from API"
                st.error(f"Failed to create user: {error}")


def audit_logs_page():
    st.subheader("Audit Logs")

    current_user = st.session_state.user or {}

    if current_user.get("role") != "admin":
        st.warning("Only admins can view audit logs.")
        return

    logs = get_audit_logs()

    if not logs:
        st.info("No audit logs found.")
        return

    st.dataframe(pd.DataFrame(logs), use_container_width=True, hide_index=True)


if not st.session_state.logged_in:
    login_page()
else:
    spotlight_quote = sidebar()
    render_floating_quote(spotlight_quote)

    if st.session_state.page == "Dashboard":
        dashboard_page()
    elif st.session_state.page == "Kanban Board":
        kanban_page()
    elif st.session_state.page == "Create Task":
        create_task_page()
    elif st.session_state.page == "Personal Development":
        personal_development_page()
    elif st.session_state.page == "Book Quotes":
        book_quotes_page()
    elif st.session_state.page == "User Management":
        user_management_page()
    elif st.session_state.page == "Audit Logs":
        audit_logs_page()
