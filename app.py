import streamlit as st
import pandas as pd
from datetime import datetime
import uuid
import os
import urllib.parse

# -------------------------------
# PAGE SETUP
# -------------------------------
st.set_page_config(page_title="Food Order System", layout="wide")

# -------------------------------
# LOGIN SYSTEM
# -------------------------------
if "role" not in st.session_state:
    st.session_state.role = None

st.sidebar.title("🔐 Login")

user_type = st.sidebar.selectbox("Select", ["Customer", "Owner"])

# OWNER LOGIN
if user_type == "Owner":
    username = st.sidebar.text_input("Username")
    password = st.sidebar.text_input("Password", type="password")

    OWNER_USER = "admin"
    OWNER_PASS = "1234"

    if st.sidebar.button("Login"):
        if username == OWNER_USER and password == OWNER_PASS:
            st.session_state.role = "Owner"
            st.success("Owner Login Successful")
        else:
            st.error("Invalid Credentials")

# CUSTOMER LOGIN
if user_type == "Customer":
    if st.sidebar.button("Continue"):
        st.session_state.role = "Customer"

# -------------------------------
# MENU LOAD
# -------------------------------
def load_menu():
    if os.path.exists("menu.csv"):
        return pd.read_csv("menu.csv")
    else:
        df = pd.DataFrame({
            "Item": ["Burger", "Pizza", "Fries", "Biryani", "Drink"],
            "Price": [500, 1200, 300, 250, 150]
        })
        df.to_csv("menu.csv", index=False)
        return df

menu_df = load_menu()
menu = dict(zip(menu_df["Item"], menu_df["Price"]))

# -------------------------------
# ORDERS FILE INIT
# -------------------------------
if not os.path.exists("orders.csv"):
    pd.DataFrame(columns=[
        "Order_ID", "Customer", "Table", "Item",
        "Quantity", "Price", "Time", "Status"
    ]).to_csv("orders.csv", index=False)

# -------------------------------
# TITLE
# -------------------------------
st.title("🍔 Food Ordering System (WhatsApp + POS)")

# ===============================
# OWNER PANEL
# ===============================
if st.session_state.role == "Owner":

    st.header("👨‍🍳 OWNER DASHBOARD")

    data = pd.read_csv("orders.csv")

    # MENU MANAGEMENT
    st.subheader("⚙️ Menu")

    new_item = st.text_input("New Item")
    new_price = st.number_input("Price", min_value=0)

    if st.button("Add Item"):
        if new_item:
            menu_df.loc[len(menu_df)] = [new_item, new_price]
            menu_df.to_csv("menu.csv", index=False)
            st.success("Item Added")

    delete_item = st.selectbox("Delete Item", menu_df["Item"])

    if st.button("Delete Item"):
        menu_df = menu_df[menu_df["Item"] != delete_item]
        menu_df.to_csv("menu.csv", index=False)
        st.success("Item Deleted")

    st.divider()

    # ORDERS
    st.subheader("🟡 Pending Orders")
    pending = data[data["Status"] == "Pending"]
    st.dataframe(pending)

    if not pending.empty:
        order_id = st.selectbox("Select Order", pending["Order_ID"].unique())

        if st.button("Mark Delivered"):
            data.loc[data["Order_ID"] == order_id, "Status"] = "Delivered"
            data.to_csv("orders.csv", index=False)
            st.success("Order Delivered")

    st.subheader("🟢 Delivered Orders")
    st.dataframe(data[data["Status"] == "Delivered"])

    st.subheader("📊 Sales")
    st.write("Total Sales: Rs", data["Price"].sum())

# ===============================
# CUSTOMER PANEL
# ===============================
st.header("👤 CUSTOMER ORDER")

customer_name = st.text_input("Your Name")
table_no = st.selectbox("Table No", [str(i) for i in range(1, 11)])

selected_items = {}
total = 0

st.subheader("📋 MENU")

for item, price in menu.items():
    col1, col2 = st.columns([2, 1])

    with col1:
        check = st.checkbox(f"{item} - Rs {price}", key=item)

    with col2:
        qty = st.number_input("Qty", min_value=0, step=1, key=f"qty_{item}")

    if check and qty > 0:
        selected_items[item] = qty
        total += price * qty

if selected_items:
    st.write(f"### 💰 Total Bill: Rs {total}")

# -------------------------------
# WHATSAPP MESSAGE
# -------------------------------
def create_message(order_id, name, table, items, total):
    msg = f"🍔 *New Order*\n"
    msg += f"🆔 ID: {order_id}\n"
    msg += f"👤 Name: {name}\n"
    msg += f"🪑 Table: {table}\n\n"
    msg += "📋 Items:\n"

    for i in items:
        msg += f"- {i['Item']} x {i['Quantity']} = Rs {i['Price']}\n"

    msg += f"\n💰 Total: Rs {total}\n"
    msg += f"⏰ {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}"

    return msg

# -------------------------------
# PLACE ORDER + WHATSAPP
# -------------------------------
if st.button("🛒 Place Order & WhatsApp"):

    if not customer_name or not selected_items:
        st.warning("Enter name and select items")
    else:
        order_id = str(uuid.uuid4())[:8]

        order_list = []
        total_price = 0

        for item, qty in selected_items.items():
            price = menu[item] * qty
            total_price += price

            order_list.append({
                "Order_ID": order_id,
                "Customer": customer_name,
                "Table": table_no,
                "Item": item,
                "Quantity": qty,
                "Price": price,
                "Time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "Status": "Pending"
            })

        df = pd.DataFrame(order_list)

        try:
            old = pd.read_csv("orders.csv")
            df = pd.concat([old, df], ignore_index=True)
        except:
            pass

        df.to_csv("orders.csv", index=False)

        message = create_message(order_id, customer_name, table_no, order_list, total_price)
        encoded = urllib.parse.quote(message)

        owner_number = "923350818883"  # apna number yahan dalna

        link = f"https://wa.me/{owner_number}?text={encoded}"

        st.success("Order Placed Successfully 🎉")
        st.markdown(f"[📲 Send on WhatsApp]({link})", unsafe_allow_html=True)

