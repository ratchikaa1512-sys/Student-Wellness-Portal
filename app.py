import streamlit as st
import pandas as pd
import requests
import hashlib
import plotly.express as px
from datetime import date, datetime, timedelta
from io import BytesIO
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

# ------------------------------------------------------------
# STUDENT WELLNESS PORTAL - EDUCATIONAL DEMO
# ------------------------------------------------------------
st.set_page_config(
    page_title="Student Wellness Portal",
    page_icon="🎓",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Colab API details from the existing project.
# Keep the Colab notebook/API cell running while using prediction.
API_URL = "https://landfill-starless-print.ngrok-free.dev/predict"
API_KEY = "student_demo_2026"

ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "admin123"  # Demo only. Change before any real deployment.

# -------------------------- SESSION DATA --------------------
defaults = {
    "users": {},
    "logged_in": False,
    "current_user": None,
    "student_records": [],
    "mood_entries": [],
    "wellness_entries": [],
    "tasks": [],
    "chat_history": [],
    "theme": "Dark",
}
for key, value in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = value

def hash_password(password):
    return hashlib.sha256(password.encode("utf-8")).hexdigest()

def safe_text(value):
    return str(value).strip()

def logout():
    st.session_state.logged_in = False
    st.session_state.current_user = None
    st.session_state.chat_history = []
    st.rerun()

# ------------------------------ STYLE ------------------------
if st.session_state.theme == "Dark":
    bg = "#111827"
    card = "#1f2937"
    text = "#f9fafb"
    muted = "#cbd5e1"
else:
    bg = "#f5f7fb"
    card = "#ffffff"
    text = "#172033"
    muted = "#526078"

st.markdown(f"""
<style>
    .stApp {{ background: {bg}; color: {text}; }}
    [data-testid="stSidebar"] {{ background: {card}; }}
    .hero {{
        padding: 1.5rem 1.7rem; border-radius: 18px; margin-bottom: 1.2rem;
        background: linear-gradient(120deg, #4338ca, #0e7490);
        color: white;
    }}
    .hero h1 {{ color: white; margin-bottom: .2rem; }}
    .hero p {{ color: #e0f2fe; margin: 0; }}
    .metric-card {{
        background: {card}; padding: 1rem; border-radius: 14px;
        border: 1px solid rgba(148,163,184,.22); min-height: 105px;
    }}
    .metric-label {{ color: {muted}; font-size: .9rem; }}
    .metric-value {{ color: {text}; font-size: 1.7rem; font-weight: 700; }}
    h1,h2,h3,p,label {{ color: {text}; }}
    .small-note {{ color: {muted}; font-size: .85rem; }}
    div.stButton > button {{ border-radius: 9px; }}
</style>
""", unsafe_allow_html=True)

def metric_card(label, value, icon="📌"):
    st.markdown(
        f'<div class="metric-card"><div class="metric-label">{icon} {label}</div>'
        f'<div class="metric-value">{value}</div></div>',
        unsafe_allow_html=True
    )

def make_pdf(title, lines):
    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4)
    width, height = A4
    y = height - 55
    pdf.setTitle(title)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawString(45, y, title[:75])
    y -= 30
    pdf.setFont("Helvetica", 10)
    for line in lines:
        line = str(line)
        # Basic wrapping for long lines.
        while len(line) > 95:
            pdf.drawString(45, y, line[:95])
            line = line[95:]
            y -= 15
            if y < 55:
                pdf.showPage()
                y = height - 55
                pdf.setFont("Helvetica", 10)
        pdf.drawString(45, y, line)
        y -= 17
        if y < 55:
            pdf.showPage()
            y = height - 55
            pdf.setFont("Helvetica", 10)
    pdf.save()
    buffer.seek(0)
    return buffer

# ------------------------------ LOGIN -------------------------
if not st.session_state.logged_in:
    st.markdown("""
    <div class="hero">
      <h1>🎓 Student Wellness Portal</h1>
      <p>Your study progress, daily habits and wellbeing in one place.</p>
    </div>
    """, unsafe_allow_html=True)

    login_tab, register_tab = st.tabs(["🔐 Login", "📝 Register"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submit_login = st.form_submit_button("Login", use_container_width=True)

        if submit_login:
            if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
                st.session_state.logged_in = True
                st.session_state.current_user = ADMIN_USERNAME
                st.rerun()
            elif username in st.session_state.users and \
                    st.session_state.users[username]["password"] == hash_password(password):
                st.session_state.logged_in = True
                st.session_state.current_user = username
                st.rerun()
            else:
                st.error("Incorrect username or password. Please try again.")

    with register_tab:
        with st.form("register_form"):
            new_name = st.text_input("Full name")
            new_username = st.text_input("Create username")
            new_email = st.text_input("Email")
            new_password = st.text_input("Create password", type="password")
            confirm_password = st.text_input("Confirm password", type="password")
            register = st.form_submit_button("Create account", use_container_width=True)

        if register:
            if not all([new_name.strip(), new_username.strip(), new_email.strip(), new_password]):
                st.error("Please fill in all fields.")
            elif new_username in st.session_state.users or new_username == ADMIN_USERNAME:
                st.error("That username is already in use.")
            elif len(new_password) < 6:
                st.error("Use a password with at least 6 characters.")
            elif new_password != confirm_password:
                st.error("Passwords do not match.")
            else:
                st.session_state.users[new_username] = {
                    "name": new_name.strip(),
                    "email": new_email.strip(),
                    "password": hash_password(new_password),
                    "department": "",
                    "year": "3rd Year",
                }
                st.success("Account created. Open the Login tab to sign in.")

    st.caption("Demo note: accounts and entries are stored temporarily in this app session. They are cleared when the app session resets.")
    st.stop()

# ------------------------------ SIDEBAR -----------------------
username = st.session_state.current_user
is_admin = username == ADMIN_USERNAME
user_profile = st.session_state.users.get(username, {}) if not is_admin else {}

with st.sidebar:
    st.title("🎓 Wellness Portal")
    st.caption("Navigation")
    if is_admin:
        pages = ["Admin Dashboard", "Student Records", "Resources"]
    else:
        pages = [
            "Dashboard", "My Profile", "Mood Tracker", "Wellness Tracker",
            "Study Planner", "Prediction Demo", "Progress Analytics",
            "AI Help Desk", "Notifications", "Resources", "My Reports"
        ]
    page = st.radio("Go to", pages, label_visibility="collapsed")
    st.divider()
    st.session_state.theme = st.selectbox(
        "Appearance", ["Dark", "Light"],
        index=0 if st.session_state.theme == "Dark" else 1
    )
    st.caption(f"Signed in as **{username}**")
    if st.button("Log out", use_container_width=True):
        logout()

st.markdown("""
<div class="hero">
  <h1>Student Wellness Portal</h1>
  <p>Learn consistently. Track your habits. Take care of your wellbeing.</p>
</div>
""", unsafe_allow_html=True)

# ------------------------------ DASHBOARD ---------------------
if page == "Dashboard":
    st.subheader(f"Welcome, {user_profile.get('name', username)}! 👋")
    today = date.today()
    my_moods = [x for x in st.session_state.mood_entries if x["username"] == username]
    my_wellness = [x for x in st.session_state.wellness_entries if x["username"] == username]
    my_tasks = [x for x in st.session_state.tasks if x["username"] == username]
    pending = sum(1 for x in my_tasks if not x["done"])
    c1, c2, c3, c4 = st.columns(4)
    with c1: metric_card("Mood entries", len(my_moods), "😊")
    with c2: metric_card("Wellness logs", len(my_wellness), "💚")
    with c3: metric_card("Pending tasks", pending, "📚")
    with c4: metric_card("Today's date", today.strftime("%d %b"), "📅")
    st.subheader("Quick actions")
    a, b, c = st.columns(3)
    with a:
        st.info("😊 **Mood Tracker**\n\nRecord how you feel each day.")
    with b:
        st.info("📚 **Study Planner**\n\nOrganize assignments and study goals.")
    with c:
        st.info("💚 **Wellness Tracker**\n\nReflect on sleep, stress and activity.")
    st.subheader("Upcoming tasks")
    upcoming = [x for x in my_tasks if not x["done"]]
    if upcoming:
        st.dataframe(pd.DataFrame(upcoming)[["task", "due", "priority"]], use_container_width=True, hide_index=True)
    else:
        st.success("You have no pending tasks. Add one in Study Planner.")

# ------------------------------ PROFILE -----------------------
elif page == "My Profile":
    st.subheader("👤 My Student Profile")
    with st.form("profile_form"):
        full_name = st.text_input("Full name", value=user_profile.get("name", ""))
        email = st.text_input("Email", value=user_profile.get("email", ""))
        department = st.text_input("Department", value=user_profile.get("department", ""))
        year = st.selectbox(
            "Year of study", ["1st Year", "2nd Year", "3rd Year", "4th Year"],
            index=["1st Year", "2nd Year", "3rd Year", "4th Year"].index(user_profile.get("year", "3rd Year"))
            if user_profile.get("year", "3rd Year") in ["1st Year", "2nd Year", "3rd Year", "4th Year"] else 2
        )
        save_profile = st.form_submit_button("Save profile")
    if save_profile:
        st.session_state.users[username].update({
            "name": full_name.strip(), "email": email.strip(),
            "department": department.strip(), "year": year
        })
        st.success("Profile updated.")

# ------------------------------ MOOD TRACKER ------------------
elif page == "Mood Tracker":
    st.subheader("😊 Daily Mood Tracker")
    with st.form("mood_form"):
        mood_date = st.date_input("Date", value=date.today())
        mood = st.select_slider("How are you feeling?", options=[
            "Very low", "Low", "Okay", "Good", "Excellent"
        ])
        mood_note = st.text_area("Optional note")
        save_mood = st.form_submit_button("Save mood")
    if save_mood:
        st.session_state.mood_entries.append({
            "username": username, "date": str(mood_date),
            "mood": mood, "note": mood_note.strip()
        })
        st.success("Mood entry saved.")
    mine = [x for x in st.session_state.mood_entries if x["username"] == username]
    if mine:
        st.subheader("Mood history")
        st.dataframe(pd.DataFrame(mine).drop(columns=["username"]), use_container_width=True, hide_index=True)
    st.caption("This is a personal reflection tool, not a mental-health assessment.")

# ------------------------------ WELLNESS TRACKER --------------
elif page == "Wellness Tracker":
    st.subheader("💚 Daily Wellness Tracker")
    with st.form("wellness_form"):
        log_date = st.date_input("Date", value=date.today())
        sleep = st.slider("Hours of sleep", 0.0, 16.0, 7.0, 0.5)
        stress = st.slider("Stress level", 1, 10, 5, help="1 = very low, 10 = very high")
        activity = st.number_input("Physical activity (minutes)", 0, 600, 20, 5)
        water = st.number_input("Glasses of water", 0, 30, 6)
        note = st.text_area("How was your day? (optional)")
        save_log = st.form_submit_button("Save wellness log")
    if save_log:
        st.session_state.wellness_entries.append({
            "username": username, "date": str(log_date), "sleep_hours": sleep,
            "stress_level": stress, "activity_minutes": activity,
            "water_glasses": water, "note": note.strip()
        })
        st.success("Wellness log saved.")
    mine = [x for x in st.session_state.wellness_entries if x["username"] == username]
    if mine:
        st.dataframe(pd.DataFrame(mine).drop(columns=["username"]), use_container_width=True, hide_index=True)
    st.caption("Wellness values are self-reported and are not medical measurements or advice.")

# ------------------------------ STUDY PLANNER -----------------
elif page == "Study Planner":
    st.subheader("📅 Study Planner")
    with st.form("task_form"):
        task_name = st.text_input("Task / subject")
        due_date = st.date_input("Due date", value=date.today() + timedelta(days=1))
        priority = st.selectbox("Priority", ["High", "Medium", "Low"])
        add_task = st.form_submit_button("Add task")
    if add_task:
        if task_name.strip():
            st.session_state.tasks.append({
                "id": len(st.session_state.tasks) + 1,
                "username": username, "task": task_name.strip(),
                "due": str(due_date), "priority": priority, "done": False
            })
            st.success("Task added.")
        else:
            st.error("Enter a task name.")
    mine = [x for x in st.session_state.tasks if x["username"] == username]
    if mine:
        st.subheader("Your tasks")
        for task in mine:
            cols = st.columns([5, 2, 2, 1])
            cols[0].write(("✅ " if task["done"] else "⬜ ") + task["task"])
            cols[1].write(task["due"])
            cols[2].write(task["priority"])
            if not task["done"] and cols[3].button("Done", key=f"done_{task['id']}"):
                task["done"] = True
                st.rerun()
        if st.button("Clear completed tasks"):
            st.session_state.tasks = [
                x for x in st.session_state.tasks
                if x["username"] != username or not x["done"]
            ]
            st.rerun()
    else:
        st.info("No tasks yet. Add your first study task above.")

# ------------------------------ PREDICTION DEMO ---------------
elif page == "Prediction Demo":
    st.subheader("📊 Student Model Demonstration")
    st.warning(
        "Educational demonstration only: the connected model is a LinearRegression model "
        "with Study_Hours and Attendance as inputs. Its numeric output is NOT a depression "
        "diagnosis, mental-health assessment, or validated risk score."
    )
    with st.form("prediction_form"):
        study_hours = st.number_input("Study hours per day", 0.0, 24.0, 4.0, 0.5)
        attendance = st.number_input("Attendance (%)", 0.0, 100.0, 80.0, 1.0)
        run_prediction = st.form_submit_button("Run model demonstration")
    if run_prediction:
        try:
            response = requests.post(
                API_URL,
                json={"Study_Hours": study_hours, "Attendance": attendance},
                headers={"X-API-Key": API_KEY},
                timeout=25
            )
            if response.ok:
                result = response.json()
                st.success("Model response received.")
                st.metric("Model numeric output", result.get("prediction", result))
                st.caption("Interpret this value only according to the original dataset target and model evaluation.")
                st.session_state.student_records.append({
                    "username": username, "date": str(date.today()),
                    "study_hours": study_hours, "attendance": attendance,
                    "model_output": str(result.get("prediction", result))
                })
            else:
                st.error(f"API returned status {response.status_code}: {response.text[:300]}")
        except requests.exceptions.RequestException as exc:
            st.error("Could not connect to the Colab API. Check that the Colab cell is running and the ngrok URL is active.")
            st.caption(str(exc))

# ------------------------------ ANALYTICS ---------------------
elif page == "Progress Analytics":
    st.subheader("📈 My Progress Analytics")
    moods = [x for x in st.session_state.mood_entries if x["username"] == username]
    wellness = [x for x in st.session_state.wellness_entries if x["username"] == username]
    tasks = [x for x in st.session_state.tasks if x["username"] == username]
    done = sum(1 for x in tasks if x["done"])
    x1, x2, x3 = st.columns(3)
    with x1: metric_card("Mood logs", len(moods), "😊")
    with x2: metric_card("Wellness logs", len(wellness), "💚")
    with x3: metric_card("Tasks completed", f"{done}/{len(tasks)}", "✅")
    if wellness:
        wdf = pd.DataFrame(wellness)
        wdf["date"] = pd.to_datetime(wdf["date"])
        st.plotly_chart(px.line(wdf.sort_values("date"), x="date", y="sleep_hours", markers=True, title="Sleep hours over time"), use_container_width=True)
        st.plotly_chart(px.line(wdf.sort_values("date"), x="date", y="stress_level", markers=True, title="Self-reported stress level over time"), use_container_width=True)
    else:
        st.info("Add wellness logs to see your charts.")
    if moods:
        mdf = pd.DataFrame(moods)
        st.plotly_chart(px.histogram(mdf, x="mood", title="Mood entry distribution"), use_container_width=True)

# ------------------------------ CHATBOT -----------------------
elif page == "AI Help Desk":
    st.subheader("🤖 Student Help Desk")
    st.info("This is a simple built-in guidance assistant, not a live generative AI service.")
    for item in st.session_state.chat_history:
        with st.chat_message(item["role"]):
            st.write(item["content"])
    question = st.chat_input("Ask about study planning or general wellbeing...")
    if question:
        st.session_state.chat_history.append({"role": "user", "content": question})
        q = question.lower()
        if any(word in q for word in ["stress", "anxious", "overwhelmed", "pressure"]):
            answer = "Try taking a short break, writing down the next small task, and speaking with someone you trust. If distress feels intense or continues, consider contacting a qualified counsellor or campus support service."
        elif any(word in q for word in ["sleep", "tired", "sleeping"]):
            answer = "Try keeping a regular sleep and wake time, reducing screen use before bed, and avoiding late caffeine. If sleep problems persist, seek advice from a healthcare professional."
        elif any(word in q for word in ["study", "schedule", "plan", "exam"]):
            answer = "Break your work into 25–40 minute focus sessions, choose one clear goal per session, and schedule short breaks. Add deadlines in the Study Planner."
        elif any(word in q for word in ["motivation", "lazy", "procrastinate"]):
            answer = "Start with a five-minute version of the task. Make the first step very small, remove one distraction, and reward yourself for completing the session."
        else:
            answer = "I can offer general tips about study planning, motivation, sleep habits and managing everyday academic stress. Try asking about one of those topics."
        st.session_state.chat_history.append({"role": "assistant", "content": answer})
        st.rerun()
    if st.button("Clear chat"):
        st.session_state.chat_history = []
        st.rerun()

# ------------------------------ NOTIFICATIONS -----------------
elif page == "Notifications":
    st.subheader("🔔 Notifications & Reminders")
    today = date.today()
    mine = [x for x in st.session_state.tasks if x["username"] == username and not x["done"]]
    overdue = [x for x in mine if date.fromisoformat(x["due"]) < today]
    due_today = [x for x in mine if date.fromisoformat(x["due"]) == today]
    if overdue:
        st.error(f"You have {len(overdue)} overdue task(s).")
        for x in overdue: st.write(f"• {x['task']} — due {x['due']}")
    if due_today:
        st.warning(f"You have {len(due_today)} task(s) due today.")
        for x in due_today: st.write(f"• {x['task']}")
    if not overdue and not due_today:
        st.success("No overdue or due-today tasks. Keep going!")
    st.caption("These reminders are generated when you open this page; they are not push notifications.")

# ------------------------------ RESOURCES ---------------------
elif page == "Resources":
    st.subheader("📚 Student Resources")
    with st.expander("Study planning"):
        st.write("Set a small daily goal, prioritize deadlines, use focused study sessions and review what you learned.")
    with st.expander("Everyday stress management"):
        st.write("Take breaks, maintain supportive connections, and ask for help when academic pressure becomes difficult.")
    with st.expander("Healthy sleep habits"):
        st.write("Keep a consistent sleep schedule and create a quiet, comfortable wind-down routine.")
    with st.expander("When to seek support"):
        st.write("If emotional distress affects daily life or feels difficult to manage, contact a qualified mental-health professional or your institution's counselling service.")
    st.caption("General educational information only; not a substitute for professional advice.")

# ------------------------------ REPORTS -----------------------
elif page == "My Reports":
    st.subheader("📄 Download My Reports")
    moods = [x for x in st.session_state.mood_entries if x["username"] == username]
    wellness = [x for x in st.session_state.wellness_entries if x["username"] == username]
    tasks = [x for x in st.session_state.tasks if x["username"] == username]
    predictions = [x for x in st.session_state.student_records if x["username"] == username]
    report_data = []
    for group, rows in [("Mood", moods), ("Wellness", wellness), ("Tasks", tasks), ("Model demo", predictions)]:
        for row in rows:
            report_data.append({"section": group, **{k: v for k, v in row.items() if k != "username"}})
    if report_data:
        report_df = pd.DataFrame(report_data)
        st.dataframe(report_df, use_container_width=True, hide_index=True)
        st.download_button(
            "⬇️ Download CSV report",
            report_df.to_csv(index=False).encode("utf-8"),
            file_name="my_student_wellness_report.csv",
            mime="text/csv"
        )
        lines = [
            f"Student: {user_profile.get('name', username)}",
            f"Generated: {datetime.now().strftime('%d-%m-%Y %H:%M')}",
            f"Mood entries: {len(moods)} | Wellness logs: {len(wellness)}",
            f"Tasks: {len(tasks)} | Model demo records: {len(predictions)}",
            "",
            "Entries:"
        ]
        for row in report_data:
            lines.append(" | ".join(f"{k}: {v}" for k, v in row.items()))
        st.download_button(
            "⬇️ Download PDF report",
            make_pdf("Student Wellness Report", lines),
            file_name="student_wellness_report.pdf",
            mime="application/pdf"
        )
    else:
        st.info("No report data yet. Add entries in the portal first.")

# ------------------------------ ADMIN -------------------------
elif page == "Admin Dashboard":
    st.subheader("🛠️ Admin Dashboard")
    total_users = len(st.session_state.users)
    total_moods = len(st.session_state.mood_entries)
    total_wellness = len(st.session_state.wellness_entries)
    a, b, c = st.columns(3)
    with a: metric_card("Registered accounts", total_users, "👥")
    with b: metric_card("Mood entries", total_moods, "😊")
    with c: metric_card("Wellness logs", total_wellness, "💚")
    if st.session_state.users:
        users_df = pd.DataFrame([
            {"username": key, "name": val.get("name", ""), "email": val.get("email", ""),
             "department": val.get("department", ""), "year": val.get("year", "")}
            for key, val in st.session_state.users.items()
        ])
        st.dataframe(users_df, use_container_width=True, hide_index=True)
        st.download_button("Download student account list (CSV)", users_df.to_csv(index=False).encode("utf-8"), "student_accounts.csv", "text/csv")
    else:
        st.info("No student accounts have registered yet.")

elif page == "Student Records":
    st.subheader("👥 Student Records")
    records = []
    for uname, profile in st.session_state.users.items():
        records.append({
            "username": uname, "name": profile.get("name", ""),
            "email": profile.get("email", ""), "department": profile.get("department", ""),
            "year": profile.get("year", "")
        })
    if records:
        st.dataframe(pd.DataFrame(records), use_container_width=True, hide_index=True)
    else:
        st.info("No student records yet.")
    st.caption("Admin view is a demonstration. Data is temporary and is not stored in a secure database.")

# ------------------------------ FOOTER ------------------------
st.divider()
st.caption(
    "Student Wellness Portal • Educational prototype • "
    "Session-only demo storage. Do not enter sensitive personal or medical information."
)
