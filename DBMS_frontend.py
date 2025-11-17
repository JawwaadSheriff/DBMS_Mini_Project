import streamlit as st
import mysql.connector
import pandas as pd
import datetime
from time import sleep

# ---------------- FIRST STREAMLIT COMMAND ----------------
st.set_page_config(page_title="🚆 Railway System", layout="wide")

# ---------------- PAGE STYLING ----------------
st.markdown("""
    <style>

    /* BACKGROUND */
    [data-testid="stAppViewContainer"] {
        background: linear-gradient(135deg, #00264d, #003366, #004080);
    }

    h1, h2, h3, h4, h5, label, p {
        color: white !important;
    }

    /* BLACK SIDEBAR */
    [data-testid="stSidebar"] {
        background-color: #0A0A0A !important;
        border-right: 2px solid rgba(255,255,255,0.2);
    }

    [data-testid="stSidebar"] * {
        color: white !important;
        font-weight: 600;
    }

    /* Hover effect for sidebar choices */
    div[role="radiogroup"] > label:hover {
        background-color: rgba(255,255,255,0.15);
        border-radius: 6px;
    }

    /* BUTTON STYLE */
    div.stButton > button {
        background: linear-gradient(90deg, #1fddff, #ff4b1f);
        border-radius: 10px;
        padding: 10px 16px;
        color: white !important;
        font-size: 16px;
        border: none;
        transition: 0.2s;
    }

    div.stButton > button:hover {
        transform: scale(1.05);
    }

    </style>
""", unsafe_allow_html=True)


# ---------------- DATABASE CONNECTION ----------------
@st.cache_resource
def get_conn():
    return mysql.connector.connect(
        host="localhost",
        user="root",
        passwd="Lakshya@123",
        database="railway",
        auth_plugin="mysql_native_password"
    )

conn = get_conn()
cursor = conn.cursor(buffered=True)


# ---------------- HEADER ----------------
st.markdown("<h1 style='text-align:center;'>🚄 Indian Railway Management System</h1>", unsafe_allow_html=True)
st.markdown("<p style='text-align:center;'>Book, View & Manage Tickets</p>", unsafe_allow_html=True)


# ========================================================================
#                       BOOK TICKET (WITH AUTO FARE + PROCEDURE)
# ========================================================================
def reservation():
    st.subheader("🎟 Book a Ticket")

    # ------- FETCH TRAINS FOR DROPDOWN -------
    cursor.execute("SELECT train_no, source_station, departure_station FROM train_master")
    trains = cursor.fetchall()

    if not trains:
        st.error("❌ No trains found in database.")
        return

    train_options = [f"{t[0]} – {t[1]} → {t[2]}" for t in trains]
    train_map = {f"{t[0]} – {t[1]} → {t[2]}": t[0] for t in trains}

    # ---------------- MAIN FORM ----------------
    with st.form("main_form", clear_on_submit=False):

        selected_train = st.selectbox("Select Train:", train_options)
        train_no = train_map[selected_train]

        class_ = st.selectbox("Class", ["1. AC", "2. NON AC"])
        phone_no = st.text_input("Phone Number (10 digits):")
        journey_date = st.date_input("Journey Date:", min_value=datetime.date.today())
        total_passengers = st.number_input("Number of Passengers", 1, 6)

        proceed = st.form_submit_button("Next ➜")

    if proceed:

        # VALIDATION
        if not phone_no.isdigit() or len(phone_no) != 10:
            st.error("❌ Phone Number must be 10 digits.")
            return

        # ---------------- AUTO FARE ----------------
        FARE_AC = 1500
        FARE_NON_AC = 800

        if class_ == "1. AC":
            total_fare = FARE_AC * total_passengers
        else:
            total_fare = FARE_NON_AC * total_passengers

        st.success(f"💰 Auto Fare Calculated: ₹{total_fare}")
        st.info("Enter passenger details below 👇")

        st.session_state["booking"] = {
            "train_no": train_no,
            "class": class_,
            "phone": phone_no,
            "journey_date": journey_date,
            "total_passengers": total_passengers,
            "total_fare": total_fare
        }

    # ---------------- PASSENGER FORM ----------------
    if "booking" in st.session_state:

        st.subheader("👥 Passenger Details")

        with st.form("pass_form"):
            plist = []

            for i in range(st.session_state["booking"]["total_passengers"]):
                st.write(f"### Passenger {i+1}")
                name = st.text_input(f"Passenger {i+1} Name:", key=f"name_{i}")
                age = st.number_input(f"Passenger {i+1} Age:", 1, 120, key=f"age_{i}")
                gender = st.selectbox(f"Passenger {i+1} Gender:", ["M", "F"], key=f"gender_{i}")
                plist.append({"name": name, "age": age, "gender": gender})

            final_book = st.form_submit_button("🚆 Book Ticket")

        if final_book:

            # Validate passengers
            for p in plist:
                if not p["name"].strip():
                    st.error("❌ Name cannot be empty.")
                    return
                if p["age"] <= 0:
                    st.error("❌ Invalid age.")
                    return

            # -------- GET PNR USING PROCEDURE --------
            args = [0]                       # OUT parameter
            result = cursor.callproc("GetNextPNR", args)
            pnr = result[0]                  # Returned OUT value

            b = st.session_state["booking"]

            # -------- INSERT INTO ticket_master --------
            sql_master = """
            INSERT INTO ticket_master
            (pnr, phone_number, train_no, class, date_booking,
             date_journey, booking_time, amount, email)
            VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
            """

            cursor.execute(sql_master, (
                pnr,
                b["phone"],
                b["train_no"],
                b["class"],
                datetime.date.today(),
                b["journey_date"],
                datetime.datetime.now().strftime("%H:%M:%S"),
                b["total_fare"],
                "Not Provided"
            ))
            conn.commit()

            # -------- INSERT PASSENGER DETAILS --------
            for idx, p in enumerate(plist):
                cursor.execute("""
                    INSERT INTO ticket_details
                    (pnr, pass_no, passenger_name, age, gender)
                    VALUES (%s,%s,%s,%s,%s)
                """, (pnr, idx+1, p["name"], p["age"], p["gender"]))
                conn.commit()

            st.success(f"🎉 Ticket Booked Successfully!")
            st.success(f"🆔 Your PNR: *{pnr}*")
            st.success(f"💰 Total Fare: ₹{b['total_fare']}")

            del st.session_state["booking"]


# ========================================================================
#                               VIEW TICKET
# ========================================================================
def view_ticket():
    st.subheader("🔍 View Ticket")
    pnr = st.text_input("Enter PNR:")

    if st.button("Fetch Ticket"):
        cursor.execute(f"""
            SELECT ticket_master.pnr, train_master.train_no, train_master.train_name,
                   ticket_master.date_journey, train_master.departure_station,
                   train_master.source_station, ticket_master.ticket_status
            FROM ticket_master
            JOIN train_master ON ticket_master.train_no = train_master.train_no
            WHERE ticket_master.pnr = {pnr}
        """)

        result = cursor.fetchall()

        if result:
            st.dataframe(pd.DataFrame(result, columns=[
                "PNR", "Train No", "Train Name", "Journey Date",
                "Departure", "Source", "Status"
            ]))

            cursor.execute(f"SELECT pass_no, passenger_name, age, gender FROM ticket_details WHERE pnr={pnr}")
            pdata = cursor.fetchall()

            if pdata:
                st.subheader("Passenger Details")
                st.dataframe(pd.DataFrame(pdata, columns=["No", "Name", "Age", "Gender"]))
        else:
            st.error("❌ No ticket found!")


# ========================================================================
#                               CANCEL TICKET
# ========================================================================
def cancel_ticket():
    st.subheader("❌ Cancel Ticket")
    pnr = st.text_input("PNR to Cancel:")

    if st.button("Cancel Ticket"):
        cursor.execute(f"UPDATE ticket_master SET ticket_status='CANCELLED' WHERE pnr={pnr}")
        cursor.execute(f"UPDATE ticket_details SET ticket_status='CANCELLED' WHERE pnr={pnr}")
        conn.commit()
        st.success("🛑 Ticket Cancelled Successfully!")


# ========================================================================
#                               SHOW TABLE
# ========================================================================
def show_table(tbl, title):
    st.subheader(title)
    if st.button(f"Show {title}"):
        cursor.execute(f"SELECT * FROM {tbl}")
        rows = cursor.fetchall()
        cols = [c[0] for c in cursor.description]
        st.dataframe(pd.DataFrame(rows, columns=cols))


# ========================================================================
#                            SIDEBAR NAVIGATION
# ========================================================================
st.sidebar.title("📋 Menu")

choice = st.sidebar.radio("Choose Option", [
    "🎟 Book Ticket",
    "🔍 View Ticket",
    "🚆 Train Details",
    "🏨 Hotel Details",
    "🚖 Taxi Details",
    "❌ Cancel Ticket"
])

if choice == "🎟 Book Ticket":
    reservation()
elif choice == "🔍 View Ticket":
    view_ticket()
elif choice == "🚆 Train Details":
    show_table("train_master", "🚆 Train Details")
elif choice == "🏨 Hotel Details":
    show_table("hotel_master", "🏨 Hotel Details")
elif choice == "🚖 Taxi Details":
    show_table("taxi_master", "🚖 Taxi Details")
elif choice == "❌ Cancel Ticket":
    cancel_ticket()

st.sidebar.markdown("---")

