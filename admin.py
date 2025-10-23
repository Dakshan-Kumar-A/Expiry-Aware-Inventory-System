# admin.py
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
from pymongo import MongoClient
import time

# -----------------------
# Helper: Load products
# -----------------------

def load_products(db):
    """
    Load products from the database with robust error handling.
    Returns a pandas DataFrame (empty if nothing found or on error).
    Expects collections 'processed_dataset' and optionally 'raw_dataset'.
    """
    try:
        products_collection = db['processed_dataset']
        products = list(products_collection.find({}))
        if not products:
            # Try to build processed list from raw_dataset if available
            raw_collection = db.get_collection('raw_dataset')
            raw_products = list(raw_collection.find({})) if raw_collection else []
            processed = []
            today = pd.to_datetime(datetime.now().date())

            for p in raw_products:
                try:
                    # Safe parsing using pandas
                    expiry_date = pd.to_datetime(p.get('Expiry_Date', None))
                    mfg_date = pd.to_datetime(p.get('Manufacture_Date', None))
                    if pd.isna(expiry_date):
                        # Skip items that don't have a valid expiry date
                        continue
                    days_to_expiry = (expiry_date - today).days
                    p['Expiry_Date'] = expiry_date
                    p['Manufacture_Date'] = mfg_date
                    p['Days_to_Expiry'] = int(days_to_expiry)
                    # Set sensible defaults for numeric fields if missing
                    p.setdefault('Quantity_in_Stock', 0)
                    p.setdefault('Unit_Price', 0.0)
                    p.setdefault('Unit_Cost', 0.0)
                    p.setdefault('Final_Price', p.get('Unit_Price', 0.0))
                    p.setdefault('Units_Sold_Last_Month', 0)
                    p.setdefault('Total_Value_in_Stock', float(p.get('Quantity_in_Stock', 0)) * float(p.get('Final_Price', 0.0)))
                    processed.append(p)
                except Exception as e:
                    # Skip malformed product but keep processing the rest
                    st.warning(f"Skipping raw product due to parse error: {e}")
                    continue

            if processed:
                try:
                    products_collection.insert_many(processed)
                except Exception:
                    # If insert fails, at least return the processed list
                    pass
                products = processed

        if products:
            df = pd.DataFrame(products)
            # Normalize columns and types for safety
            if 'Days_to_Expiry' in df.columns:
                df['Days_to_Expiry'] = pd.to_numeric(df['Days_to_Expiry'], errors='coerce').fillna(9999).astype(int)
            else:
                df['Days_to_Expiry'] = 9999

            # Ensure numeric columns exist
            for col in ['Quantity_in_Stock', 'Unit_Price', 'Unit_Cost', 'Final_Price', 'Units_Sold_Last_Month', 'Total_Value_in_Stock']:
                if col not in df.columns:
                    df[col] = 0
                else:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)

            # Ensure string columns exist
            for col in ['Product_ID', 'Product_Name', 'Sub_Category', 'Brand', 'Category']:
                if col not in df.columns:
                    df[col] = ''

            return df

        return pd.DataFrame()

    except Exception as e:
        st.error(f"Error loading products: {e}")
        return pd.DataFrame()

# -----------------------
# Admin Dashboard Home
# -----------------------
def show_admin_dashboard_home(db):
    st.markdown("""
        <div class="main-header">
            <h1>📊 Admin Dashboard</h1>
            <p>Real-time Inventory Analytics & Management</p>
        </div>
    """, unsafe_allow_html=True)

    products_df = load_products(db)

    if products_df.empty:
        st.warning("⚠️ No products found. Please generate dataset or check your DB connection.")
        st.info(
            "Steps to fix:\n"
            "1. Run your data generator to populate `raw_dataset` or `processed_dataset`.\n"
            "2. Ensure MongoDB is running and `MONGODB_URI` is correct.\n"
            "3. Confirm collections 'raw_dataset' or 'processed_dataset' contain documents."
        )
        return

    total_products = len(products_df)

    # Near expiry definitions
    near_expiry_df = products_df[
        (products_df['Days_to_Expiry'] >= 0) &
        (products_df['Days_to_Expiry'] <= 90)
    ].sort_values('Days_to_Expiry')

    critical = near_expiry_df[near_expiry_df['Days_to_Expiry'] <= 7]
    warning = near_expiry_df[(near_expiry_df['Days_to_Expiry'] > 7) & (near_expiry_df['Days_to_Expiry'] <= 30)]
    moderate = near_expiry_df[near_expiry_df['Days_to_Expiry'] > 30]

    near_expiry = len(near_expiry_df)
    low_stock = int(len(products_df[products_df['Quantity_in_Stock'] <= products_df.get('Reorder_Level', -1)]))
    total_value = float(products_df.get('Total_Value_in_Stock', products_df['Final_Price'] * products_df['Quantity_in_Stock']).sum())

    col1, col2, col3, col4 = st.columns(4)
    with col1:
        st.markdown(f"""
            <div class="stat-card">
                <div style="font-size: 2rem;">📦</div>
                <div class="stat-value">{total_products}</div>
                <div class="stat-label">Total Products</div>
            </div>
        """, unsafe_allow_html=True)
    with col2:
        st.markdown(f"""
            <div class="stat-card" style="border-left-color: #ef4444;">
                <div style="font-size: 2rem;">⚠️</div>
                <div class="stat-value" style="color: #ef4444;">{near_expiry}</div>
                <div class="stat-label">Near Expiry (≤90 days)</div>
            </div>
        """, unsafe_allow_html=True)
    with col3:
        st.markdown(f"""
            <div class="stat-card" style="border-left-color: #f59e0b;">
                <div style="font-size: 2rem;">📉</div>
                <div class="stat-value" style="color: #f59e0b;">{low_stock}</div>
                <div class="stat-label">Low Stock</div>
            </div>
        """, unsafe_allow_html=True)
    with col4:
        st.markdown(f"""
            <div class="stat-card" style="border-left-color: #10b981;">
                <div style="font-size: 2rem;">💰</div>
                <div class="stat-value" style="color: #10b981;">₹{total_value:,.2f}</div>
                <div class="stat-label">Total Inventory Value</div>
            </div>
        """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Category distribution
    st.markdown("### 📊 Category Distribution")
    if 'Sub_Category' in products_df.columns and not products_df['Sub_Category'].isna().all():
        category_counts = products_df['Sub_Category'].fillna('Unknown').value_counts()
        fig = px.pie(values=category_counts.values, names=category_counts.index)
        fig.update_layout(height=350)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No category data available.")

    # Expiry trends
    st.markdown("### ⏰ Expiry Trends")
    if 'Days_to_Expiry' in products_df.columns:
        expiry_bins = pd.cut(
            products_df['Days_to_Expiry'],
            bins=[-float('inf'), 0, 7, 30, 90, 365, float('inf')],
            labels=['Expired', 'Critical (≤7)', 'Warning (≤30)', 'Moderate (≤90)', 'Good (≤365)', 'Excellent (>365)']
        )
        expiry_counts = expiry_bins.value_counts().sort_index()
        fig = go.Figure(data=[
            go.Bar(
                x=expiry_counts.values,
                y=expiry_counts.index,
                orientation='h',
                marker=dict(color=['#ef4444', '#f59e0b', '#fbbf24', '#3b82f6', '#10b981', '#059669'])
            )
        ])
        fig.update_layout(height=350, showlegend=False)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Expiry information not available.")

    # Top selling products
    st.markdown("### ⭐ Top 10 Selling Products")
    if 'Units_Sold_Last_Month' in products_df.columns:
        top_products = products_df.nlargest(10, 'Units_Sold_Last_Month')[['Product_Name', 'Sub_Category', 'Units_Sold_Last_Month', 'Quantity_in_Stock', 'Final_Price']]
        st.dataframe(top_products.style.format({'Final_Price': '₹{:.2f}', 'Units_Sold_Last_Month': '{:.0f}', 'Quantity_in_Stock': '{:.0f}'}), use_container_width=True, hide_index=True)
    else:
        st.info("Sales data not available.")

    # Near-expiry action list (top 10)
    st.markdown("### ⚠️ Products Requiring Immediate Attention")
    cols = st.columns(3)
    with cols[0]:
        st.markdown(f"🔴 Critical: **{len(critical)}**")
    with cols[1]:
        st.markdown(f"🟠 Warning: **{len(warning)}**")
    with cols[2]:
        st.markdown(f"🟡 Moderate: **{len(moderate)}**")

    if not near_expiry_df.empty:
        for _, row in near_expiry_df.head(10).iterrows():
            with st.container():
                c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
                days = int(row.get('Days_to_Expiry', 9999))
                risk_color = "#ef4444" if days <= 7 else "#f59e0b" if days <= 30 else "#fbbf24"

                with c1:
                    st.markdown(f"**{row.get('Product_Name','Unnamed Product')}**")
                    st.caption(f"{row.get('Sub_Category','-')} - {row.get('Brand','-')}")

                with c2:
                    qty = int(row.get('Quantity_in_Stock', 0))
                    st.markdown(f"Stock: **{qty}** units")
                    expiry_display = row.get('Expiry_Date')
                    if not pd.isna(expiry_display):
                        st.caption(f"Expiry: {pd.to_datetime(expiry_display).strftime('%Y-%m-%d')}")
                    else:
                        st.caption("Expiry: -")

                with c3:
                    st.markdown(f"<span style='color: {risk_color}; font-weight: 600;'>⏰ {days} days left</span>", unsafe_allow_html=True)

                with c4:
                    discount_percent = 50 if days <= 7 else 30 if days <= 30 else 15
                    if st.button(f"Apply {discount_percent}% OFF", key=f"discount_{row.get('Product_ID','id')}_{days}"):
                        try:
                            # Update product with discount
                            products_collection = db['processed_dataset']
                            product_id = row.get('Product_ID')
                            
                            # Calculate new price
                            original_price = float(row.get('Unit_Price', 0))
                            gst_percentage = float(row.get('GST_Percentage', 18))
                            original_with_gst = original_price * (1 + gst_percentage / 100)
                            discounted_price = original_with_gst * (1 - discount_percent / 100)
                            
                            # Update the product
                            products_collection.update_one(
                                {'Product_ID': product_id},
                                {
                                    '$set': {
                                        'Discount_Available': True,
                                        'Discount_Percentage': discount_percent,
                                        'Final_Price': discounted_price,
                                        'Discount_Applied_At': datetime.now()
                                    }
                                }
                            )
                            st.success(f"✅ Applied {discount_percent}% OFF to {row.get('Product_Name','product')}!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to apply discount: {e}")

                st.markdown("---")

# -----------------------
# Products Management View
# -----------------------
def show_products_management(db):
    st.markdown("### 📦 Product Management")
    products_df = load_products(db)

    if products_df.empty:
        st.warning("No products found.")
        return

    # Filters
    c1, c2, c3 = st.columns(3)
    with c1:
        search = st.text_input("🔍 Search products", placeholder="Search by name, brand...")
    with c2:
        categories = ['All'] + list(products_df.get('Sub_Category', pd.Series([])).fillna('Unknown').unique())
        category_filter = st.selectbox("📁 Category", categories)
    with c3:
        stock_filter = st.selectbox("📊 Stock Status", ["All", "In Stock", "Low Stock", "Out of Stock"])

    filtered_df = products_df.copy()
    if search:
        filtered_df = filtered_df[
            filtered_df['Product_Name'].str.contains(search, case=False, na=False) |
            filtered_df['Brand'].str.contains(search, case=False, na=False)
        ]
    if category_filter != 'All':
        filtered_df = filtered_df[filtered_df['Sub_Category'] == category_filter]
    if stock_filter == "In Stock":
        filtered_df = filtered_df[filtered_df['Quantity_in_Stock'] > filtered_df.get('Reorder_Level', -1)]
    elif stock_filter == "Low Stock":
        filtered_df = filtered_df[
            (filtered_df['Quantity_in_Stock'] <= filtered_df.get('Reorder_Level', 0)) &
            (filtered_df['Quantity_in_Stock'] > 0)
        ]
    elif stock_filter == "Out of Stock":
        filtered_df = filtered_df[filtered_df['Quantity_in_Stock'] == 0]

    st.markdown(f"**Showing {len(filtered_df)} products**")

    display_cols = ['Product_ID', 'Product_Name', 'Sub_Category', 'Brand', 'Quantity_in_Stock', 'Unit_Price', 'Final_Price', 'Days_to_Expiry']
    display_df = filtered_df.reindex(columns=[c for c in display_cols if c in filtered_df.columns]).copy()

    def expiry_badge(days):
        try:
            days = int(days)
        except Exception:
            return "Unknown"
        if days <= 0:
            return "🔴 Expired"
        elif days <= 7:
            return "🔴 Critical"
        elif days <= 30:
            return "🟠 Warning"
        elif days <= 90:
            return "🟡 Moderate"
        else:
            return "🟢 Safe"

    if 'Days_to_Expiry' in display_df.columns:
        display_df['Expiry_Status'] = display_df['Days_to_Expiry'].apply(expiry_badge)

    st.dataframe(
        display_df.style.format({
            'Unit_Price': '₹{:.2f}',
            'Final_Price': '₹{:.2f}',
            'Quantity_in_Stock': '{:.0f}',
            'Days_to_Expiry': '{:.0f} days'
        }),
        use_container_width=True,
        hide_index=True,
        height=500
    )

    # Add/Edit product
    st.markdown("### ➕ Add New Product")
    with st.expander("Click to expand"):
        c1, c2 = st.columns(2)
        with c1:
            new_product_id = st.text_input("Product ID")
            new_product_name = st.text_input("Product Name")
            new_category = st.text_input("Sub-Category")
            new_brand = st.text_input("Brand")
            new_qty = st.number_input("Quantity in Stock", min_value=0, value=10)
        with c2:
            new_cost = st.number_input("Unit Cost (₹)", min_value=0.0, value=100.0)
            new_price = st.number_input("Unit Price (₹)", min_value=0.0, value=150.0)
            new_mfg_date = st.date_input("Manufacture Date")
            new_exp_date = st.date_input("Expiry Date")
        if st.button("Add Product", type="primary"):
            if new_product_id and new_product_name and new_category and new_brand:
                try:
                    products_collection = db['processed_dataset']
                    doc = {
                        'Product_ID': new_product_id,
                        'Product_Name': new_product_name,
                        'Sub_Category': new_category,
                        'Brand': new_brand,
                        'Quantity_in_Stock': int(new_qty),
                        'Unit_Cost': float(new_cost),
                        'Unit_Price': float(new_price),
                        'Manufacture_Date': new_mfg_date.strftime('%Y-%m-%d'),
                        'Expiry_Date': new_exp_date.strftime('%Y-%m-%d'),
                        'Days_to_Expiry': int((pd.to_datetime(new_exp_date) - pd.to_datetime(datetime.now().date())).days)
                    }
                    products_collection.insert_one(doc)
                    st.success(f"✅ Product '{new_product_name}' added successfully!")
                except Exception as e:
                    st.error(f"Failed to add product: {e}")
            else:
                st.error("Please fill all required fields!")

# -----------------------
# Near Expiry View
# -----------------------
def show_near_expiry(db):
    st.markdown("### ⚠️ Near Expiry Products")
    st.info("Products expiring within 90 days")

    products_df = load_products(db)
    if products_df.empty:
        st.warning("No products found.")
        return

    near_expiry_df = products_df[(products_df['Days_to_Expiry'] >= 0) & (products_df['Days_to_Expiry'] <= 90)].sort_values('Days_to_Expiry')
    if near_expiry_df.empty:
        st.success("✅ No products near expiry!")
        return

    critical = near_expiry_df[near_expiry_df['Days_to_Expiry'] <= 7]
    warning = near_expiry_df[(near_expiry_df['Days_to_Expiry'] > 7) & (near_expiry_df['Days_to_Expiry'] <= 30)]
    moderate = near_expiry_df[near_expiry_df['Days_to_Expiry'] > 30]

    c1, c2, c3 = st.columns(3)
    with c1:
        st.markdown(f"🔴 Critical: **{len(critical)}**")
    with c2:
        st.markdown(f"🟠 Warning: **{len(warning)}**")
    with c3:
        st.markdown(f"🟡 Moderate: **{len(moderate)}**")

    st.markdown(f"**{len(near_expiry_df)} products nearing expiry**")
    for _, row in near_expiry_df.iterrows():
        with st.container():
            a, b, c, d = st.columns([3, 2, 2, 2])
            days = int(row.get('Days_to_Expiry', 9999))
            risk_color = "#ef4444" if days <= 7 else "#f59e0b" if days <= 30 else "#fbbf24"
            with a:
                st.markdown(f"**{row.get('Product_Name','Unnamed')}**")
                st.caption(f"{row.get('Sub_Category','-')} - {row.get('Brand','-')}")
            with b:
                st.markdown(f"Stock: **{int(row.get('Quantity_in_Stock',0))}**")
                expiry_val = row.get('Expiry_Date')
                if not pd.isna(expiry_val):
                    st.caption(pd.to_datetime(expiry_val).strftime('%Y-%m-%d'))
            with c:
                st.markdown(f"<span style='color: {risk_color}; font-weight: 600;'>⏰ {days} days left</span>", unsafe_allow_html=True)
            with d:
                discount_percent = 50 if days <= 7 else 30 if days <= 30 else 15
                if st.button(f"Apply {discount_percent}% OFF", key=f"near_{row.get('Product_ID','id')}_{days}"):
                    try:
                        # Update product with discount
                        products_collection = db['processed_dataset']
                        product_id = row.get('Product_ID')
                        
                        # Calculate new price
                        original_price = float(row.get('Unit_Price', 0))
                        gst_percentage = float(row.get('GST_Percentage', 18))
                        original_with_gst = original_price * (1 + gst_percentage / 100)
                        discounted_price = original_with_gst * (1 - discount_percent / 100)
                        
                        # Update the product
                        products_collection.update_one(
                            {'Product_ID': product_id},
                            {
                                '$set': {
                                    'Discount_Available': True,
                                    'Discount_Percentage': discount_percent,
                                    'Final_Price': discounted_price,
                                    'Discount_Applied_At': datetime.now()
                                }
                            }
                        )
                        st.success(f"✅ Applied {discount_percent}% OFF to {row.get('Product_Name','product')}!")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to apply discount: {e}")
            st.markdown("---")

# -----------------------
# Analytics View
# -----------------------
def show_analytics(db):
    st.markdown("### 📈 Advanced Analytics")
    products_df = load_products(db)
    if products_df.empty:
        st.warning("No data available for analytics")
        return

    # Revenue by category
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("#### 💰 Revenue by Category")
        if 'Sub_Category' in products_df.columns:
            revenue_by_cat = products_df.groupby('Sub_Category')['Total_Value_in_Stock'].sum().sort_values(ascending=False)
            if not revenue_by_cat.empty:
                fig = px.bar(x=revenue_by_cat.index, y=revenue_by_cat.values)
                fig.update_layout(xaxis_title="Category", yaxis_title="Total Value (₹)", height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No revenue data.")
        else:
            st.info("No category column available.")

    with c2:
        st.markdown("#### 📊 Stock Turnover Ratio")
        if 'Units_Sold_Last_Month' in products_df.columns:
            products_df['Turnover'] = products_df['Units_Sold_Last_Month'] / (products_df['Quantity_in_Stock'] + 1)
            top_turnover = products_df.nlargest(10, 'Turnover')[['Product_Name', 'Turnover']]
            if not top_turnover.empty:
                fig = px.bar(top_turnover, x='Turnover', y='Product_Name', orientation='h')
                fig.update_layout(height=400, showlegend=False)
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No turnover data available.")
        else:
            st.info("Units sold data not available.")

    # Profit margins scatter
    st.markdown("#### 💸 Profit Analysis")
    if 'Unit_Cost' in products_df.columns and 'Unit_Price' in products_df.columns:
        if 'Final_Price' not in products_df.columns:
            products_df['Final_Price'] = products_df['Unit_Price']
        products_df['Profit_Per_Unit'] = products_df['Final_Price'] - products_df['Unit_Cost']
        fig = px.scatter(products_df, x='Unit_Cost', y='Final_Price', size='Quantity_in_Stock', hover_data=['Product_Name', 'Profit_Per_Unit'])
        fig.update_layout(height=500)
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("Cost/Price data not available for profit analysis.")

# -----------------------
# Discounts & Flash Sales
# -----------------------
def show_discount_management(db):
    st.markdown("### 🏷️ Discount Management")
    products_df = load_products(db)
    if products_df.empty:
        st.warning("No products found.")
        return

    tab1, tab2 = st.tabs(["Active Discounts", "Create Flash Sale"])
    with tab1:
        discounted = products_df[products_df.get('Discount_Available', False) == True]
        if discounted.empty:
            st.info("No active discounts")
        else:
            st.markdown(f"**{len(discounted)} products on discount**")
            for _, row in discounted.iterrows():
                c1, c2, c3, c4 = st.columns([3, 2, 2, 2])
                with c1:
                    st.markdown(f"**{row.get('Product_Name','-')}**")
                    st.caption(f"{row.get('Sub_Category','-')}")
                with c2:
                    original = float(row.get('Unit_Price', 0.0)) * (1 + float(row.get('GST_Percentage', 0.0)) / 100.0)
                    st.markdown(f"~~₹{original:.2f}~~ → **₹{float(row.get('Final_Price', 0.0)):.2f}**")
                with c3:
                    st.markdown(f"**{float(row.get('Discount_Percentage', 0.0)):.0f}% OFF**")
                with c4:
                    if st.button("Remove", key=f"remove_disc_{row.get('Product_ID','id')}"):
                        try:
                            products_collection = db['processed_dataset']
                            product_id = row.get('Product_ID')
                            
                            # Restore original price
                            original_price = float(row.get('Unit_Price', 0))
                            gst_percentage = float(row.get('GST_Percentage', 18))
                            original_with_gst = original_price * (1 + gst_percentage / 100)
                            
                            products_collection.update_one(
                                {'Product_ID': product_id},
                                {
                                    '$set': {
                                        'Discount_Available': False,
                                        'Discount_Percentage': 0,
                                        'Final_Price': original_with_gst,
                                        'Discount_Removed_At': datetime.now()
                                    },
                                    '$unset': {
                                        'Flash_Sale_ID': "",
                                        'Flash_Sale_Applied_At': ""
                                    }
                                }
                            )
                            st.success("✅ Discount removed!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to remove discount: {e}")
                st.markdown("---")

    with tab2:
        st.markdown("#### Create New Flash Sale")
        c1, c2 = st.columns(2)
        with c1:
            sale_title = st.text_input("Sale Title", placeholder="Weekend Mega Sale")
            sale_discount = st.slider("Discount Percentage", 5, 75, 25)
            start_date = st.date_input("Start Date")
        with c2:
            sale_description = st.text_area("Description", placeholder="Limited time offer...")
            end_date = st.date_input("End Date")

        st.markdown("**Select Products for Sale:**")
        categories = st.multiselect("Categories", products_df.get('Sub_Category', pd.Series([])).unique())
        selected_products = []
        if categories:
            available_products = products_df[products_df['Sub_Category'].isin(categories)]
            selected_products = st.multiselect("Products", available_products['Product_Name'].tolist())

        if st.button("Create Flash Sale", type="primary"):
            if sale_title and selected_products and start_date and end_date:
                try:
                    # Create flash sale document
                    flash_sale_id = f"FS{int(time.time())}"
                    flash_sale_doc = {
                        'sale_id': flash_sale_id,
                        'title': sale_title,
                        'description': sale_description,
                        'discount_percentage': sale_discount,
                        'start_date': start_date.isoformat(),
                        'end_date': end_date.isoformat(),
                        'products': selected_products,
                        'categories': categories,
                        'status': 'active',
                        'created_at': datetime.now(),
                        'created_by': 'admin'
                    }
                    
                    # Save flash sale
                    db['flash_sales'].insert_one(flash_sale_doc)
                    
                    # Update products with flash sale discount
                    products_collection = db['processed_dataset']
                    updated_count = 0
                    
                    for product_name in selected_products:
                        # Find product by name
                        product = products_df[products_df['Product_Name'] == product_name]
                        if not product.empty:
                            product_id = product.iloc[0]['Product_ID']
                            original_price = float(product.iloc[0]['Unit_Price'])
                            gst_percentage = float(product.iloc[0].get('GST_Percentage', 18))
                            original_with_gst = original_price * (1 + gst_percentage / 100)
                            discounted_price = original_with_gst * (1 - sale_discount / 100)
                            
                            products_collection.update_one(
                                {'Product_ID': product_id},
                                {
                                    '$set': {
                                        'Discount_Available': True,
                                        'Discount_Percentage': sale_discount,
                                        'Final_Price': discounted_price,
                                        'Flash_Sale_ID': flash_sale_id,
                                        'Flash_Sale_Applied_At': datetime.now()
                                    }
                                }
                            )
                            updated_count += 1
                    
                    st.success(f"✅ Flash Sale '{sale_title}' created with {updated_count} products!")
                    st.info(f"Sale ID: {flash_sale_id}")
                    st.rerun()
                    
                except Exception as e:
                    st.error(f"Failed to create flash sale: {e}")
            else:
                st.warning("Please fill all fields and select products")

# -----------------------
# Orders Management
# -----------------------
def show_orders(db):
    st.markdown("### 📋 Orders Management")
    try:
        orders_collection = db['orders']
        orders = list(orders_collection.find({}, {'_id': 0}).sort('ordered_at', -1))
    except Exception:
        orders = []

    if not orders:
        st.info("No orders yet")
        return

    st.markdown(f"**Total Orders: {len(orders)}**")
    
    # Order status filter
    status_filter = st.selectbox("Filter by Status", ["All", "processing", "shipped", "delivered", "cancelled"])
    
    filtered_orders = orders
    if status_filter != "All":
        filtered_orders = [order for order in orders if order.get('order_status') == status_filter]
    
    st.markdown(f"**Showing {len(filtered_orders)} orders**")
    
    for order in filtered_orders:
        with st.expander(f"📦 Order {order.get('order_id', 'N/A')} - ₹{order.get('total_amount', 0):.2f} - {order.get('order_status', 'Unknown').upper()}"):
            col1, col2, col3 = st.columns(3)
            
            with col1:
                st.write(f"**Customer:** {order.get('customer_email', 'N/A')}")
                st.write(f"**Order Date:** {order.get('ordered_at', 'N/A')}")
                st.write(f"**Tracking ID:** {order.get('tracking_id', 'N/A')}")
            
            with col2:
                st.write(f"**Status:** {order.get('order_status', 'Unknown').upper()}")
                st.write(f"**Total Amount:** ₹{order.get('total_amount', 0):.2f}")
                st.write(f"**Items:** {len(order.get('items', []))}")
            
            with col3:
                # Status update
                current_status = order.get('order_status', 'processing')
                new_status = st.selectbox(
                    "Update Status",
                    ["processing", "shipped", "delivered", "cancelled"],
                    index=["processing", "shipped", "delivered", "cancelled"].index(current_status) if current_status in ["processing", "shipped", "delivered", "cancelled"] else 0,
                    key=f"status_{order.get('order_id', 'unknown')}"
                )
                
                if st.button("Update Status", key=f"update_{order.get('order_id', 'unknown')}"):
                    try:
                        orders_collection.update_one(
                            {'order_id': order.get('order_id')},
                            {
                                '$set': {
                                    'order_status': new_status,
                                    'status_updated_at': datetime.now(),
                                    'status_updated_by': 'admin'
                                }
                            }
                        )
                        st.success(f"✅ Order status updated to {new_status.upper()}")
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to update status: {e}")
            
            # Order details
            st.markdown("---")
            st.markdown("**Order Items:**")
            for item in order.get('items', []):
                st.write(f"- {item.get('product_name', 'Unknown')} x {item.get('quantity', 0)} = ₹{item.get('price', 0) * item.get('quantity', 0):.2f}")
            
            # Shipping address
            if 'shipping_address' in order:
                st.markdown("**Shipping Address:**")
                addr = order['shipping_address']
                st.write(f"{addr.get('name', '')}, {addr.get('phone', '')}")
                st.write(f"{addr.get('street', '')}, {addr.get('city', '')}")
                st.write(f"{addr.get('state', '')} - {addr.get('pincode', '')}")
            
            st.markdown("---")

# -----------------------
# Tickets Management
# -----------------------
def show_tickets(db):
    st.markdown("### 🎫 Support Tickets")
    try:
        tickets_collection = db['tickets']
        tickets = list(tickets_collection.find({}, {'_id': 0}))
    except Exception:
        tickets = []

    if not tickets:
        st.info("No support tickets")
        return

    tickets_df = pd.DataFrame(tickets)
    for _, ticket in tickets_df.iterrows():
        with st.expander(f"🎫 {ticket.get('ticket_id','-')} - {ticket.get('subject','No subject')}"):
            st.write(f"**From:** {ticket.get('customer_email','-')}")
            st.write(f"**Status:** {ticket.get('status','-')}")
            st.write(f"**Date:** {ticket.get('created_at','-')}")
            st.markdown("---")
            st.write(f"**Message:** {ticket.get('message','')}")
            if ticket.get('status') == 'open':
                response = st.text_area("Your Response", key=f"response_{ticket.get('ticket_id','')}")
                col1, col2 = st.columns(2)
                
                with col1:
                    if st.button("Send Response", key=f"send_{ticket.get('ticket_id','')}"):
                        if response.strip():
                            try:
                                tickets_collection = db['tickets']
                                tickets_collection.update_one(
                                    {'ticket_id': ticket.get('ticket_id')},
                                    {
                                        '$set': {
                                            'admin_response': response,
                                            'status': 'resolved',
                                            'resolved_at': datetime.now(),
                                            'resolved_by': 'admin'
                                        }
                                    }
                                )
                                st.success("✅ Response sent and ticket marked as resolved!")
                                st.rerun()
                            except Exception as e:
                                st.error(f"Failed to send response: {e}")
                        else:
                            st.warning("Please enter a response")
                
                with col2:
                    if st.button("Mark as Resolved", key=f"resolve_{ticket.get('ticket_id','')}"):
                        try:
                            tickets_collection = db['tickets']
                            tickets_collection.update_one(
                                {'ticket_id': ticket.get('ticket_id')},
                                {
                                    '$set': {
                                        'status': 'resolved',
                                        'resolved_at': datetime.now(),
                                        'resolved_by': 'admin'
                                    }
                                }
                            )
                            st.success("✅ Ticket marked as resolved!")
                            st.rerun()
                        except Exception as e:
                            st.error(f"Failed to update ticket: {e}")

# -----------------------
# Feedback Management
# -----------------------
def show_feedback(db):
    st.markdown("### 💬 Customer Feedback")
    try:
        feedback_collection = db['feedbacks']
        feedbacks = list(feedback_collection.find({}, {'_id': 0}))
    except Exception:
        feedbacks = []

    if not feedbacks:
        st.info("No feedback yet")
        return

    feedback_df = pd.DataFrame(feedbacks)
    for _, fb in feedback_df.iterrows():
        with st.container():
            col1, col2 = st.columns([3, 1])
            with col1:
                st.markdown(f"**{fb.get('customer_email','anonymous')}** - Product: {fb.get('product_id','General')}")
                st.write(fb.get('comment', ''))
            with col2:
                rating = int(fb.get('rating', 0))
                st.markdown(f"**{'⭐' * rating}**")
                st.caption(f"{fb.get('created_at','-')}")
            st.markdown("---")

# -----------------------
# Low Stock Management
# -----------------------
def show_low_stock(db):
    st.markdown("### 📉 Low Stock Alert")
    st.info("Products below reorder level")

    products_df = load_products(db)
    if products_df.empty:
        st.warning("No products found.")
        return

    low_stock_df = products_df[products_df['Quantity_in_Stock'] <= products_df.get('Reorder_Level', -1)].sort_values('Quantity_in_Stock')
    if low_stock_df.empty:
        st.success("✅ All products are sufficiently stocked!")
        return

    st.markdown(f"**{len(low_stock_df)} products need reordering**")
    display_cols = ['Product_Name', 'Category', 'Quantity_in_Stock', 'Reorder_Level', 'Reorder_Quantity', 'Supplier_Name', 'Lead_Time_Days']
    display_df = low_stock_df.reindex(columns=[c for c in display_cols if c in low_stock_df.columns]).copy()
    st.dataframe(display_df.style.format({'Quantity_in_Stock': '{:.0f}', 'Reorder_Level': '{:.0f}', 'Reorder_Quantity': '{:.0f}'}), use_container_width=True, hide_index=True)

    # Quick reorder section
    for _, row in low_stock_df.iterrows():
        with st.expander(f"📦 {row.get('Product_Name','-')} - Current: {int(row.get('Quantity_in_Stock',0))} units"):
            c1, c2 = st.columns(2)
            with c1:
                st.write(f"**Reorder Level:** {int(row.get('Reorder_Level',0))}")
                st.write(f"**Suggested Quantity:** {int(row.get('Reorder_Quantity',0))}")
                st.write(f"**Supplier:** {row.get('Supplier_Name','-')}")
            with c2:
                st.write(f"**Lead Time:** {int(row.get('Lead_Time_Days',0))} days")
                reorder_qty = st.number_input("Quantity to reorder", min_value=1, value=int(row.get('Reorder_Quantity', 1)), key=f"reorder_{row.get('Product_ID','id')}")
            if st.button("Confirm Reorder", key=f"confirm_{row.get('Product_ID','id')}"):
                # TODO: create reorder entry / integration
                st.success(f"✅ Reorder placed for {reorder_qty} units!")


# -----------------------
# Simple Dashboard wrapper (optional)
# -----------------------
def run_admin_ui(db):
    """
    Simple wrapper to show main admin home and allow navigation.
    Use this function in your Streamlit app: run_admin_ui(db)
    """
    st.sidebar.title("Admin Panel")
    page = st.sidebar.selectbox("Go to", [
        "Dashboard Home",
        "Products Management",
        "Near Expiry",
        "Analytics",
        "Discounts",
        "Low Stock",
        "Orders",
        "Tickets",
        "Feedback"
    ])

    if page == "Dashboard Home":
        show_admin_dashboard_home(db)
    elif page == "Products Management":
        show_products_management(db)
    elif page == "Near Expiry":
        show_near_expiry(db)
    elif page == "Analytics":
        show_analytics(db)
    elif page == "Discounts":
        show_discount_management(db)
    elif page == "Low Stock":
        show_low_stock(db)
    elif page == "Orders":
        show_orders(db)
    elif page == "Tickets":
        show_tickets(db)
    elif page == "Feedback":
        show_feedback(db)
    else:
        st.info("Select a page from the sidebar.")

# If this file is run directly (for quick testing), the caller must set up a `db` object.
if __name__ == "__main__":
    st.warning("This module is intended to be imported and used inside a Streamlit app with a MongoDB `db` object.")
