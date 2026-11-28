import streamlit as st
import sqlite3
import os
import hashlib
import secrets

st.set_page_config(
    page_title="Student Marks and Performance Analyzer",
    page_icon="📊",
    layout="centered"
)

# The database file is created automatically beside this app.
DB_FILE = "student_marks_analyzer.db"


def get_connection():
    return sqlite3.connect(DB_FILE)


def create_tables():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS teachers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                salt TEXT NOT NULL,
                password_hash TEXT NOT NULL
            )
        """)
        conn.execute("""
            CREATE TABLE IF NOT EXISTS student_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                teacher_id INTEGER NOT NULL,
                name TEXT NOT NULL,
                roll_number TEXT NOT NULL,
                dsa INTEGER NOT NULL,
                ade INTEGER NOT NULL,
                economics INTEGER NOT NULL,
                computer_organization INTEGER NOT NULL,
                discrete_mathematics INTEGER NOT NULL,
                it_workshop INTEGER NOT NULL,
                total INTEGER NOT NULL,
                percentage REAL NOT NULL,
                average REAL NOT NULL,
                grade TEXT NOT NULL,
                result TEXT NOT NULL,
                FOREIGN KEY (teacher_id) REFERENCES teachers(id)
            )
        """)


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        bytes.fromhex(salt),
        200_000
    ).hex()


def register_teacher(name, email, password):
    salt = secrets.token_hex(16)
    password_hash = hash_password(password, salt)

    try:
        with get_connection() as conn:
            conn.execute(
                "INSERT INTO teachers (name, email, salt, password_hash) VALUES (?, ?, ?, ?)",
                (name.strip(), email.strip().casefold(), salt, password_hash)
            )
        return True
    except sqlite3.IntegrityError:
        return False


def authenticate_teacher(email, password):
    with get_connection() as conn:
        row = conn.execute(
            "SELECT id, name, salt, password_hash FROM teachers WHERE email = ?",
            (email.strip().casefold(),)
        ).fetchone()

    if row is None:
        return None

    teacher_id, name, salt, stored_hash = row
    entered_hash = hash_password(password, salt)

    if secrets.compare_digest(entered_hash, stored_hash):
        return {"id": teacher_id, "name": name, "email": email.strip().casefold()}

    return None


def save_student_record(teacher_id, record):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO student_records (
                teacher_id, name, roll_number, dsa, ade, economics,
                computer_organization, discrete_mathematics, it_workshop,
                total, percentage, average, grade, result
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            teacher_id,
            record["Name"],
            record["Roll Number"],
            record["Data Structures and Algorithms"],
            record["Analog and Digital Electronics"],
            record["Economics for Engineers"],
            record["Computer Organization"],
            record["Discrete Mathematics"],
            record["IT WORKSHOP"],
            record["Total"],
            record["Percentage"],
            record["Average"],
            record["Grade"],
            record["Result"]
        ))


def search_student(teacher_id, search_value):
    search_value = search_value.strip()
    with get_connection() as conn:
        return conn.execute("""
            SELECT name, roll_number, percentage, grade, result
            FROM student_records
            WHERE teacher_id = ?
              AND (LOWER(name) = LOWER(?) OR roll_number = ?)
            ORDER BY id DESC
        """, (teacher_id, search_value, search_value)).fetchall()


create_tables()

if "teacher" not in st.session_state:
    st.session_state.teacher = None

st.title("🎓 Student Marks and Performance Analyzer")
st.write("Calculate, save and search student academic records.")

# ---------------- LOGIN / REGISTRATION ----------------
if st.session_state.teacher is None:
    st.subheader("Welcome!")

    page = st.radio(
        "Choose an option",
        ["Sign In", "Register"],
        horizontal=True
    )

    if page == "Register":
        st.subheader("Create An Account")

        with st.form("register_form"):
            teacher_name = st.text_input("User Name")
            email = st.text_input("Email Address")
            password = st.text_input("Create Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            register_clicked = st.form_submit_button("Register")

        if register_clicked:
            if not teacher_name.strip() or not email.strip() or not password:
                st.error("Please fill in all the fields.")
            elif "@" not in email or "." not in email:
                st.error("Please enter a valid email address.")
            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")
            elif password != confirm_password:
                st.error("Passwords do not match.")
            elif register_teacher(teacher_name, email, password):
                st.success("Account created successfully! Please sign in.")
            else:
                st.error("An account with this email already exists.")

    else:
        st.subheader("User Sign In ")

        with st.form("signin_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            signin_clicked = st.form_submit_button("Sign In")

        if signin_clicked:
            teacher = authenticate_teacher(email, password)
            if teacher:
                st.session_state.teacher = teacher
                st.rerun()
            else:
                st.error("Incorrect email or password. Please try again.")

# ---------------- TEACHER DASHBOARD ----------------
else:
    teacher = st.session_state.teacher

    top_left, top_right = st.columns([3, 1])
    with top_left:
        st.subheader(f"Welcome, {teacher['name']}!")
        st.caption(teacher["email"])
    with top_right:
        if st.button("Sign Out"):
            st.session_state.teacher = None
            st.session_state.pop("new_record", None)
            st.rerun()

    st.write("Use the options below to manage student performance.")

    option = st.selectbox(
        "Choose an option",
        ["Search Existing Student", "Calculate New Result"]
    )

    if option == "Search Existing Student":
        st.subheader("Search Student")
        search_value = st.text_input("Enter Student Name or Roll Number")

        if st.button("Search Student"):
            if not search_value.strip():
                st.warning("Please enter a student name or roll number.")
            else:
                matches = search_student(teacher["id"], search_value)

                if matches:
                    for record in matches:
                        st.success("Student Found!")
                        st.write("Name:", record[0])
                        st.write("Roll Number:", record[1])
                        st.write("Percentage:", record[2], "%")
                        st.write("Grade:", record[3])
                        st.write("Result:", record[4])
                        st.divider()
                else:
                    st.warning("No matching student found in your records.")

    elif option == "Calculate New Result":
        st.subheader("Calculate Student Result")

        with st.form("calculate_form"):
            name = st.text_input("Student Name")
            roll = st.text_input("Roll Number")

            st.write("Enter marks (out of 100)")
            dsa = st.number_input("Data Structures and Algorithms", 0, 100, 0)
            ade = st.number_input("Analog and Digital Electronics", 0, 100, 0)
            economics = st.number_input("Economics for Engineers", 0, 100, 0)
            co = st.number_input("Computer Organization", 0, 100, 0)
            dm = st.number_input("Discrete Mathematics", 0, 100, 0)
            itw = st.number_input("IT WORKSHOP", 0, 100, 0)

            calculate_clicked = st.form_submit_button("Calculate Result")

        if calculate_clicked:
            if not name.strip() or not roll.strip():
                st.error("Enter student name and roll number.")
            else:
                marks = [dsa, ade, economics, co, dm, itw]
                total = sum(marks)
                percentage = total / 6
                average = total / 6

                if percentage >= 90:
                    grade = "A+"
                elif percentage >= 80:
                    grade = "A"
                elif percentage >= 70:
                    grade = "B"
                elif percentage >= 60:
                    grade = "C"
                elif percentage >= 50:
                    grade = "D"
                else:
                    grade = "F"

                result = "PASS" if all(mark >= 40 for mark in marks) else "FAIL"

                st.session_state.new_record = {
                    "Name": name.strip(),
                    "Roll Number": roll.strip(),
                    "Data Structures and Algorithms": dsa,
                    "Analog and Digital Electronics": ade,
                    "Economics for Engineers": economics,
                    "Computer Organization": co,
                    "Discrete Mathematics": dm,
                    "IT WORKSHOP": itw,
                    "Total": total,
                    "Percentage": round(percentage, 2),
                    "Average": round(average, 2),
                    "Grade": grade,
                    "Result": result
                }
                st.session_state.record_saved = False

        record = st.session_state.get("new_record")

        if record:
            st.success("Result Calculated!")
            st.write("Name:", record["Name"])
            st.write("Roll Number:", record["Roll Number"])
            st.write("Total:", record["Total"], "/ 600")
            st.write("Percentage:", record["Percentage"], "%")
            st.write("Average:", record["Average"])
            st.write("Grade:", record["Grade"])
            st.write("Result:", record["Result"])

            if not st.session_state.get("record_saved", False):
                if st.button("Save Record"):
                    save_student_record(teacher["id"], record)
                    st.session_state.record_saved = True
                    st.success("Student record saved successfully!")
            else:
                st.success("Student record already saved!")
