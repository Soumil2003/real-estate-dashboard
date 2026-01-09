import streamlit as st
import sqlite3
import pandas as pd
import os
# ---------------- CONFIG ----------------
st.set_page_config(page_title="Real Estate Manager", layout="wide")
if "authenticated" not in st.session_state:
    st.session_state.authenticated = False

if not st.session_state.authenticated:
    pin = st.text_input("Enter PIN", type="password")
    if pin == "1234":   # CHANGE THIS
        st.session_state.authenticated = True
        st.rerun()
    else:
        st.stop()

DB_DIR = "data"
os.makedirs(DB_DIR, exist_ok=True)
DB_NAME = os.path.join(DB_DIR, "properties.db")
def clear_form():
    for key in st.session_state.keys():
        if key.startswith("add_"):
            st.session_state[key] = "" if isinstance(st.session_state[key], str) else 0

# ---------------- DATABASE ----------------
def get_conn():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def create_tables():
    conn = get_conn()
    schema = """
    (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        owner_name TEXT,
        mobile_no TEXT,
        property_type TEXT,
        transaction_type TEXT,
        bhk INTEGER,
        carpet_area INTEGER,
        floor_no INTEGER,
        total_floors INTEGER,
        age_of_property INTEGER,
        locality TEXT,
        expected_price INTEGER,
        budget INTEGER,
        deposit INTEGER,
        negotiable TEXT,
        availability TEXT,
        status TEXT,
        brokerage INTEGER,
        owner_type TEXT,
        documents_clear TEXT,
        source TEXT,
        amenities TEXT,
        remarks TEXT
    )
    """
    conn.execute(f"CREATE TABLE IF NOT EXISTS properties {schema}")
    conn.execute(f"CREATE TABLE IF NOT EXISTS closed_properties {schema}")
    conn.commit()

create_tables()

# ---------------- INSERT ----------------
def insert_property(data):
    conn = get_conn()
    conn.execute("""
        INSERT INTO properties VALUES (
            NULL,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?
        )
    """, data)
    conn.commit()

# ---------------- SEARCH ----------------
def search(table, filters):
    conn = get_conn()
    query = f"SELECT * FROM {table} WHERE 1=1"
    params = []

    for col, val in filters.items():
        if val:
            if col in ["locality", "amenities"]:
                query += f" AND {col} LIKE ?"
                params.append(f"%{val}%")
            else:
                query += f" AND {col} = ?"
                params.append(val)

    return pd.read_sql_query(query, conn, params=params)

# ---------------- MARK DEAL DONE ----------------
def mark_deal_done(property_id):
    conn = get_conn()
    cur = conn.cursor()

    # Fetch record
    cur.execute("SELECT * FROM properties WHERE id = ?", (property_id,))
    row = cur.fetchone()

    if row:
        # Insert into closed table
        placeholders = ",".join(["?"] * len(row))
        cur.execute(f"INSERT INTO closed_properties VALUES ({placeholders})", row)

        # Remove from active table
        cur.execute("DELETE FROM properties WHERE id = ?", (property_id,))
        conn.commit()

def restore_deal(property_id):
    conn = get_conn()
    cur = conn.cursor()

    # Fetch record from closed table
    cur.execute("SELECT * FROM closed_properties WHERE id = ?", (property_id,))
    row = cur.fetchone()

    if row:
        placeholders = ",".join(["?"] * len(row))
        cur.execute(f"INSERT INTO properties VALUES ({placeholders})", row)
        cur.execute("DELETE FROM closed_properties WHERE id = ?", (property_id,))
        conn.commit()

# ---------------- UI ----------------
tab1, tab2, tab3 = st.tabs(
    ["🔍 Search Active Properties", "➕ Add Property", "✅ Closed Deals"]
)

# ================= TAB 1 =================
with tab1:
    st.header("🔍 Active Properties")

    col1, col2, col3 = st.columns(3)

    with col1:
        transaction_type = st.selectbox("Transaction", ["", "Rent", "Sale"])
        bhk = st.selectbox("BHK", ["", 1, 2, 3, 4])
        status = st.selectbox("Status", ["", "Available", "On Hold"])

    with col2:
        property_type = st.selectbox("Property Type", ["", "Flat", "Row House", "Bungalow"])
        negotiable = st.selectbox("Negotiable", ["", "Yes", "No"])
        documents_clear = st.selectbox("Documents Clear", ["", "Yes", "No"])

    with col3:
        locality = st.text_input("Locality (closest match)")
        amenities = st.text_input("Amenities (lift, parking, etc.)")

    filters = {
        "transaction_type": transaction_type,
        "bhk": bhk,
        "status": status,
        "property_type": property_type,
        "negotiable": negotiable,
        "documents_clear": documents_clear,
        "locality": locality,
        "amenities": amenities
    }

    df = search("properties", filters)

    st.subheader(f"Active Listings: {len(df)}")

    if df.empty:
        st.info("No active listings.")
    else:
        for _, row in df.iterrows():
            with st.expander(f"🏠 {row['locality']} | {row['bhk']} BHK | ₹{row['expected_price']}"):
                st.write(row.drop("id"))

                if st.button(
                    "✅ Mark Deal Done",
                    key=f"done_{row['id']}"
                ):
                    mark_deal_done(row["id"])
                    st.success("Moved to Closed Deals")
                    st.rerun()

# ================= TAB 2 =================
with tab2:
    st.header("➕ Add New Property")

    with st.form("add_property_form", clear_on_submit=True):

        c1, c2, c3 = st.columns(3)

        with c1:
            owner_name = st.text_input("Owner Name")
            mobile_no = st.text_input("Mobile No")
            property_type = st.selectbox(
                "Property Type",
                ["Flat", "Row House", "Bungalow"]
            )
            transaction_type = st.selectbox(
                "Transaction Type",
                ["Rent", "Sale"]
            )
            bhk = st.number_input("BHK", 0, 10)

        with c2:
            carpet_area = st.number_input("Carpet Area (sq.ft)", 0)
            floor_no = st.number_input("Floor No", 0)
            total_floors = st.number_input("Total Floors", 0)
            age = st.number_input("Age of Property (years)", 0)

        with c3:
            locality = st.text_input("Locality")
            expected_price = st.number_input("Expected Price / Rent", 0)
            deposit = st.number_input("Deposit", 0)
            brokerage = st.number_input("Brokerage", 0)

        amenities = st.text_input("Amenities (comma separated)")
        remarks = st.text_area("Remarks")

        negotiable = st.selectbox("Negotiable", ["Yes", "No"])
        availability = st.selectbox(
            "Availability",
            ["Immediate", "15 Days", "1 Month"]
        )

        submitted = st.form_submit_button("Add Property")

        if submitted:
            if not owner_name or not mobile_no:
                st.error("Owner name and mobile number are required.")
            else:
                insert_property((
                    owner_name, mobile_no, property_type, transaction_type,
                    bhk, carpet_area, floor_no, total_floors, age,
                    locality, expected_price, expected_price, deposit,
                    negotiable, availability, "Available", brokerage,
                    "Owner", "Yes", "Reference", amenities, remarks
                ))
                st.success("✅ Property added successfully")


# ================= TAB 3 =================
with tab3:
    st.header("✅ Closed Deals")

    closed_df = search("closed_properties", {})

    if closed_df.empty:
        st.info("No closed deals yet.")
    else:
        for _, row in closed_df.iterrows():
            with st.expander(
                f"🏠 {row['locality']} | {row['bhk']} BHK | ₹{row['expected_price']}"
            ):
                st.write(row.drop("id"))

                if st.button(
                    "🔁 Restore to Active Listings",
                    key=f"restore_{row['id']}"
                ):
                    restore_deal(row["id"])
                    st.success("Property restored to active listings")
                    st.rerun()

