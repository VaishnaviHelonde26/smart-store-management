import sqlite3
from datetime import datetime
import pandas as pd
import streamlit as st
import plotly.express as px

DB_NAME = "smart_store.db"
LOW_STOCK_LIMIT = 5

st.set_page_config(page_title="Smart Store Management", page_icon="🛒", layout="wide")

st.markdown("""
<style>
    .stApp {background: linear-gradient(135deg, #101827 0%, #17243a 100%); color: #f5f7fb;}
    [data-testid="stSidebar"] {background: #111827;}
    h1, h2, h3 {color: #ffb38a !important;}
    div[data-testid="stMetric"] {
        background: rgba(255,255,255,0.07); padding: 18px;
        border-radius: 12px; border: 1px solid rgba(255,255,255,0.10);
    }
    .stButton>button {border-radius: 8px; font-weight: 600;}
</style>
""", unsafe_allow_html=True)

def get_connection():
    return sqlite3.connect(DB_NAME, check_same_thread=False)

def setup_database():
    with get_connection() as con:
        cur = con.cursor()
        cur.execute("""CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY, name TEXT NOT NULL, category TEXT NOT NULL,
            price REAL NOT NULL, stock INTEGER NOT NULL)""")
        cur.execute("""CREATE TABLE IF NOT EXISTS sales (
            transaction_id INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_date TEXT NOT NULL, customer TEXT NOT NULL, product_id INTEGER,
            product_name TEXT NOT NULL, category TEXT NOT NULL, quantity INTEGER NOT NULL,
            price REAL NOT NULL, total REAL NOT NULL, discount REAL NOT NULL,
            final_amount REAL NOT NULL)""")
        count = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
        if count == 0:
            sample = [
                (101, "Rice", "Grocery", 60, 20),
                (102, "Milk", "Dairy", 40, 15),
                (103, "Soap", "Personal Care", 35, 8),
                (104, "Shampoo", "Personal Care", 120, 5),
                (105, "Biscuits", "Snacks", 30, 25),
            ]
            cur.executemany("INSERT INTO products VALUES (?, ?, ?, ?, ?)", sample)
        con.commit()

def read_products():
    with get_connection() as con:
        return pd.read_sql_query("SELECT * FROM products ORDER BY id", con)

def read_sales():
    with get_connection() as con:
        return pd.read_sql_query("SELECT * FROM sales ORDER BY transaction_id DESC", con)

def money(value):
    return f"₹{value:,.2f}"

setup_database()

st.sidebar.title("📌 Menu")
page = st.sidebar.radio(
    "Select Option",
    ["Dashboard", "Products", "Search Product", "Purchase / Billing",
     "Sales History", "Sales Analysis", "Low Stock"]
)
st.sidebar.caption("Smart Store Management System")
st.sidebar.markdown("---")
st.sidebar.info("Manage products, purchases, billing and sales analytics.")

st.title("🛒 Smart Store Management System")
st.caption("Manage products, purchases, billing and sales analytics.")

products = read_products()
sales = read_sales()

if page == "Dashboard":
    st.header("📊 Dashboard")
    total_products = len(products)
    total_transactions = len(sales)
    total_units = int(sales["quantity"].sum()) if not sales.empty else 0
    total_sales = float(sales["final_amount"].sum()) if not sales.empty else 0
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total Products", total_products)
    c2.metric("Total Transactions", total_transactions)
    c3.metric("Products Sold", total_units)
    c4.metric("Total Sales", money(total_sales))
    st.subheader("Recent Sales")
    if sales.empty:
        st.info("No sales recorded yet. Make a purchase to see sales here.")
    else:
        st.dataframe(sales.head(10), use_container_width=True, hide_index=True)
    st.subheader("Current Inventory")
    st.dataframe(products, use_container_width=True, hide_index=True)

elif page == "Products":
    st.header("📦 All Products")
    st.dataframe(products, use_container_width=True, hide_index=True)
    st.divider()
    st.subheader("➕ Add New Product")
    with st.form("add_product_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            pid = st.number_input("Product ID", min_value=1, step=1)
            name = st.text_input("Product Name")
            category = st.text_input("Category")
        with col2:
            price = st.number_input("Price (₹)", min_value=0.0, step=1.0)
            stock = st.number_input("Available Stock", min_value=0, step=1)
        submitted = st.form_submit_button("Add Product", use_container_width=True)
        if submitted:
            if not name.strip() or not category.strip():
                st.error("Please enter product name and category.")
            else:
                try:
                    with get_connection() as con:
                        con.execute("INSERT INTO products VALUES (?, ?, ?, ?, ?)",
                                    (int(pid), name.strip(), category.strip(), float(price), int(stock)))
                        con.commit()
                    st.success("Product added successfully!")
                    st.rerun()
                except sqlite3.IntegrityError:
                    st.error("This Product ID already exists. Please use another ID.")

    st.divider()
    st.subheader("Update or Delete Product")
    if not products.empty:
        selected_id = st.selectbox("Select Product ID", products["id"].tolist())
        selected = products[products["id"] == selected_id].iloc[0]
        with st.form("update_product_form"):
            u1, u2 = st.columns(2)
            with u1:
                new_name = st.text_input("Name", value=str(selected["name"]))
                new_category = st.text_input("Category", value=str(selected["category"]))
            with u2:
                new_price = st.number_input("Price", min_value=0.0, value=float(selected["price"]))
                new_stock = st.number_input("Stock", min_value=0, value=int(selected["stock"]))
            save = st.form_submit_button("Save Changes")
            if save:
                with get_connection() as con:
                    con.execute("UPDATE products SET name=?, category=?, price=?, stock=? WHERE id=?",
                                (new_name, new_category, new_price, new_stock, int(selected_id)))
                    con.commit()
                st.success("Product updated.")
                st.rerun()
        if st.button("Delete Selected Product", type="secondary"):
            with get_connection() as con:
                con.execute("DELETE FROM products WHERE id=?", (int(selected_id),))
                con.commit()
            st.success("Product deleted.")
            st.rerun()

elif page == "Search Product":
    st.header("🔎 Search Product")
    term = st.text_input("Enter product name or category")
    if term.strip():
        result = products[
            products["name"].str.contains(term, case=False, na=False) |
            products["category"].str.contains(term, case=False, na=False)
        ]
        if result.empty:
            st.warning("No matching product found.")
        else:
            st.dataframe(result, use_container_width=True, hide_index=True)
    else:
        st.info("Type a product name or category to search.")

elif page == "Purchase / Billing":
    st.header("🛍️ Purchase & Billing")
    if products.empty:
        st.warning("Please add products before creating a bill.")
    else:
        with st.form("purchase_form"):
            customer = st.text_input("Customer Name")
            product_id = st.selectbox(
                "Select Product",
                products["id"].tolist(),
                format_func=lambda x: f'{products.loc[products["id"] == x, "name"].iloc[0]} (ID: {x})'
            )
            item = products[products["id"] == product_id].iloc[0]
            st.write(f"**Price:** {money(float(item['price']))}")
            st.write(f"**Available Stock:** {int(item['stock'])}")
            quantity = st.number_input("Quantity", min_value=1, max_value=max(1, int(item["stock"])), value=1, step=1)
            total_preview = float(item["price"]) * int(quantity)
            st.write(f"**Total:** {money(total_preview)}")
            submit_bill = st.form_submit_button("Generate Bill", use_container_width=True)
        if submit_bill:
            if not customer.strip():
                st.error("Please enter customer name.")
            elif int(item["stock"]) < int(quantity):
                st.error("Not enough stock available.")
            else:
                total = float(item["price"]) * int(quantity)
                discount = round(total * 0.05, 2) if total >= 500 else 0.0
                final_amount = total - discount
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                with get_connection() as con:
                    cur = con.cursor()
                    cur.execute("""INSERT INTO sales
                        (sale_date, customer, product_id, product_name, category,
                         quantity, price, total, discount, final_amount)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (now, customer.strip(), int(product_id), str(item["name"]), str(item["category"]),
                         int(quantity), float(item["price"]), total, discount, final_amount))
                    transaction_id = cur.lastrowid
                    cur.execute("UPDATE products SET stock = stock - ? WHERE id=?",
                                (int(quantity), int(product_id)))
                    con.commit()
                st.success("Purchase completed successfully!")
                st.markdown("---")
                st.subheader("🧾 BILL")
                b1, b2 = st.columns(2)
                with b1:
                    st.write(f"**Transaction ID:** {transaction_id}")
                    st.write(f"**Date:** {now}")
                    st.write(f"**Customer:** {customer}")
                    st.write(f"**Product:** {item['name']}")
                    st.write(f"**Category:** {item['category']}")
                with b2:
                    st.write(f"**Quantity:** {quantity}")
                    st.write(f"**Price:** {money(float(item['price']))}")
                    st.write(f"**Total Amount:** {money(total)}")
                    st.write(f"**Discount:** {money(discount)}")
                    st.subheader(f"Final Amount: {money(final_amount)}")
                st.info(f"Remaining Stock: {int(item['stock']) - int(quantity)}")

elif page == "Sales History":
    st.header("📜 Sales History")
    if sales.empty:
        st.info("No sales history available.")
    else:
        st.dataframe(sales, use_container_width=True, hide_index=True)
        csv = sales.to_csv(index=False).encode("utf-8")
        st.download_button("⬇️ Download Sales History (CSV)", csv,
                           "sales_history.csv", "text/csv")

elif page == "Sales Analysis":
    st.header("📈 Sales Analysis")
    if sales.empty:
        st.info("No sales data available. Complete a purchase to view analysis.")
    else:
        a1, a2, a3 = st.columns(3)
        a1.metric("Total Transactions", len(sales))
        a2.metric("Products Sold", int(sales["quantity"].sum()))
        a3.metric("Total Sales", money(float(sales["final_amount"].sum())))
        st.divider()
        product_sales = sales.groupby("product_name", as_index=False)["quantity"].sum()
        st.subheader("Product Sales")
        fig1 = px.bar(product_sales, x="product_name", y="quantity",
                      color="product_name", title="Quantity Sold by Product")
        st.plotly_chart(fig1, use_container_width=True)
        category_sales = sales.groupby("category", as_index=False)["final_amount"].sum()
        st.subheader("Sales by Category")
        fig2 = px.pie(category_sales, names="category", values="final_amount",
                      title="Revenue Share by Category", hole=0.35)
        st.plotly_chart(fig2, use_container_width=True)
        daily = sales.copy()
        daily["sale_date"] = pd.to_datetime(daily["sale_date"])
        daily_sales = daily.groupby(daily["sale_date"].dt.date, as_index=False)["final_amount"].sum()
        daily_sales.columns = ["date", "sales"]
        st.subheader("Daily Sales")
        fig3 = px.line(daily_sales, x="date", y="sales", markers=True, title="Daily Revenue")
        st.plotly_chart(fig3, use_container_width=True)

elif page == "Low Stock":
    st.header("⚠️ Low Stock Products")
    low_stock = products[products["stock"] <= LOW_STOCK_LIMIT]
    if low_stock.empty:
        st.success("All products have sufficient stock.")
    else:
        st.warning(f"These products have {LOW_STOCK_LIMIT} or fewer items in stock.")
        st.dataframe(low_stock, use_container_width=True, hide_index=True)

st.sidebar.markdown("---")
st.sidebar.caption("Built with Python • Streamlit • SQLite")