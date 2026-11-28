import streamlit as st
from supabase import create_client

st.set_page_config(
    page_title="Student Marks and Performance Analyzer",
    page_icon="📊",
    layout="centered"
)

# Add these two values to Streamlit Secrets before running the app.
# SUPABASE_URL = "https://your-project-id.supabase.co"
# SUPABASE_KEY = "your-publishable-key"


def get_supabase_client():
    url = st.secrets["SUPABASE_URL"]
    key = st.secrets["SUPABASE_KEY"]
    return create_client(url, key)


def restore_auth_session(client):
    access_token = st.session_state.get("access_token")
    refresh_token = st.session_state.get("refresh_token")

    if access_token and refresh_token:
        try:
            response = client.auth.set_session(access_token, refresh_token)
            if response.session:
                st.session_state.access_token = response.session.access_token
                st.session_state.refresh_token = response.session.refresh_token
                return True
        except Exception:
            pass

    st.session_state.pop("access_token", None)
    st.session_state.pop("refresh_token", None)
    st.session_state.pop("user", None)
    return False


def register_user(client, name, email, password):
    return client.auth.sign_up({
        "email": email.strip().casefold(),
        "password": password,
        "options": {"data": {"name": name.strip()}}
    })


def sign_in_user(client, email, password):
    return client.auth.sign_in_with_password({
        "email": email.strip().casefold(),
        "password": password
    })


def save_student_record(client, user_id, record):
    data = {
        "user_id": user_id,
        "name": record["Name"],
        "roll_number": record["Roll Number"],
        "dsa": record["Data Structures and Algorithms"],
        "ade": record["Analog and Digital Electronics"],
        "economics": record["Economics for Engineers"],
        "computer_organization": record["Computer Organization"],
        "discrete_mathematics": record["Discrete Mathematics"],
        "it_workshop": record["IT WORKSHOP"],
        "total": record["Total"],
        "percentage": record["Percentage"],
        "average": record["Average"],
        "grade": record["Grade"],
        "result": record["Result"]
    }
    client.table("student_records").insert(data).execute()


def search_student(client, user_id, search_value):
    value = search_value.strip()

    # RLS protects the records, and this filter also limits the query
    # to the signed-in user's own records.
    by_name = (
        client.table("student_records")
        .select("id, name, roll_number, percentage, grade, result")
        .eq("user_id", user_id)
        .ilike("name", value)
        .order("id", desc=True)
        .execute()
    )

    by_roll = (
        client.table("student_records")
        .select("id, name, roll_number, percentage, grade, result")
        .eq("user_id", user_id)
        .eq("roll_number", value)
        .order("id", desc=True)
        .execute()
    )

    # Combine results without showing a record twice.
    combined = {}
    for item in (by_name.data or []) + (by_roll.data or []):
        combined[item["id"]] = item

    return sorted(combined.values(), key=lambda item: item["id"], reverse=True)


# Connect to Supabase
try:
    supabase = get_supabase_client()
except Exception:
    st.error(
        "Supabase connection settings are missing. Add SUPABASE_URL and "
        "SUPABASE_KEY in Streamlit Secrets, then restart the app."
    )
    st.stop()

if "user" not in st.session_state:
    st.session_state.user = None

if st.session_state.user is not None:
    if not restore_auth_session(supabase):
        st.session_state.user = None


st.title("🎓 Student Marks and Performance Analyzer")
st.write("Calculate, save and search student academic records.")

# ---------------- SIGN IN / REGISTRATION ----------------
if st.session_state.user is None:
    st.subheader("Welcome!")

    page = st.radio(
        "Choose an option",
        ["Sign In", "Register"],
        horizontal=True
    )

    if page == "Register":
        st.subheader("Create a User Account")

        with st.form("register_form"):
            user_name = st.text_input("User Name")
            email = st.text_input("Email Address")
            password = st.text_input("Create Password", type="password")
            confirm_password = st.text_input("Confirm Password", type="password")
            register_clicked = st.form_submit_button("Register")

        if register_clicked:
            if not user_name.strip() or not email.strip() or not password:
                st.error("Please fill in all the fields.")
            elif "@" not in email or "." not in email:
                st.error("Please enter a valid email address.")
            elif len(password) < 8:
                st.error("Password must contain at least 8 characters.")
            elif password != confirm_password:
                st.error("Passwords do not match.")
            else:
                try:
                    response = register_user(supabase, user_name, email, password)
                    if response.user and response.session:
                        st.session_state.user = {
                            "id": response.user.id,
                            "name": user_name.strip(),
                            "email": email.strip().casefold()
                        }
                        st.session_state.access_token = response.session.access_token
                        st.session_state.refresh_token = response.session.refresh_token
                        st.success("Account created successfully!")
                        st.rerun()
                    elif response.user:
                        st.success(
                            "Account created! Check your email for a confirmation "
                            "link, then return here and sign in."
                        )
                    else:
                        st.error("Account could not be created. Please try again.")
                except Exception as error:
                    st.error(f"Registration failed: {error}")

    else:
        st.subheader("User Sign In")

        with st.form("signin_form"):
            email = st.text_input("Email Address")
            password = st.text_input("Password", type="password")
            signin_clicked = st.form_submit_button("Sign In")

        if signin_clicked:
            if not email.strip() or not password:
                st.error("Please enter your email and password.")
            else:
                try:
                    response = sign_in_user(supabase, email, password)
                    user = response.user
                    session = response.session

                    if user and session:
                        metadata = user.user_metadata or {}
                        display_name = metadata.get("name") or email.split("@")[0]
                        st.session_state.user = {
                            "id": user.id,
                            "name": display_name,
                            "email": email.strip().casefold()
                        }
                        st.session_state.access_token = session.access_token
                        st.session_state.refresh_token = session.refresh_token
                        st.rerun()
                    else:
                        st.error("Sign in was not successful. Please try again.")
                except Exception:
                    st.error("Incorrect email or password. Please try again.")

# ---------------- USER DASHBOARD ----------------
else:
    user = st.session_state.user

    top_left, top_right = st.columns([3, 1])
    with top_left:
        st.subheader(f"Welcome, {user['name']}!")
        st.caption(user["email"])
    with top_right:
        if st.button("Sign Out"):
            try:
                supabase.auth.sign_out()
            except Exception:
                pass
            for key in ("user", "access_token", "refresh_token", "new_record", "record_saved"):
                st.session_state.pop(key, None)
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
                try:
                    matches = search_student(supabase, user["id"], search_value)

                    if matches:
                        for record in matches:
                            st.success("Student Found!")
                            st.write("Name:", record["name"])
                            st.write("Roll Number:", record["roll_number"])
                            st.write("Percentage:", record["percentage"], "%")
                            st.write("Grade:", record["grade"])
                            st.write("Result:", record["result"])
                            st.divider()
                    else:
                        st.warning("No matching student found in your records.")
                except Exception as error:
                    st.error(f"Search failed: {error}")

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
                    try:
                        save_student_record(supabase, user["id"], record)
                        st.session_state.record_saved = True
                        st.success("Student record saved successfully!")
                    except Exception as error:
                        st.error(f"Could not save the record: {error}")
            else:
                st.success("Student record already saved!")
