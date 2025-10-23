import streamlit as st
import pandas as pd
from datetime import datetime
import time

# Customer Home - Shopping
def show_customer_home(db):
    st.markdown("""
        <div class="main-header" style="background: linear-gradient(135deg, #ff6b9d 0%, #c44569 100%);">
            <h1>🛍️ Welcome to Cosmetics Store</h1>
            <p>Shop Premium Beauty Products with Smart Pricing</p>
        </div>
    """, unsafe_allow_html=True)
    
    # Check for active flash sales
    try:
        flash_sales_collection = db['flash_sales']
        active_sales = list(flash_sales_collection.find({
            'status': 'active',
            'start_date': {'$lte': datetime.now().date().isoformat()},
            'end_date': {'$gte': datetime.now().date().isoformat()}
        }))
        
        if active_sales:
            st.markdown("### 🔥 Active Flash Sales")
            for sale in active_sales:
                st.markdown(f"""
                    <div style="background: linear-gradient(135deg, #ff6b9d 0%, #c44569 100%); 
                                padding: 1rem; border-radius: 10px; margin: 1rem 0; color: white;">
                        <h3>🔥 {sale.get('title', 'Flash Sale')}</h3>
                        <p>{sale.get('description', '')}</p>
                        <p><strong>{sale.get('discount_percentage', 0)}% OFF</strong> on selected products!</p>
                        <p>Valid until: {sale.get('end_date', 'N/A')}</p>
                    </div>
                """, unsafe_allow_html=True)
    except Exception:
        pass  # Flash sales not available
    
    products_df = load_products(db)
    
    if products_df.empty:
        st.warning("No products available at the moment.")
        return
    
    # Search and filters
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        search = st.text_input("🔍 Search", placeholder="Product name...")
    
    with col2:
        categories = ['All'] + list(products_df['Sub_Category'].unique())
        category = st.selectbox("📁 Category", categories)
    
    with col3:
        sort = st.selectbox("🔄 Sort by", ["Name", "Price: Low to High", "Price: High to Low", "Discount"])
    
    with col4:
        filter_stock = st.checkbox("✅ In Stock Only", value=True)
    
    # Apply filters
    filtered_df = products_df.copy()
    
    if search:
        filtered_df = filtered_df[
            filtered_df['Product_Name'].str.contains(search, case=False, na=False) |
            filtered_df['Brand'].str.contains(search, case=False, na=False)
        ]
    
    if category != 'All':
        filtered_df = filtered_df[filtered_df['Sub_Category'] == category]
    
    if filter_stock:
        filtered_df = filtered_df[filtered_df['Quantity_in_Stock'] > 0]
    
    # Sort
    if sort == "Price: Low to High":
        filtered_df = filtered_df.sort_values('Final_Price')
    elif sort == "Price: High to Low":
        filtered_df = filtered_df.sort_values('Final_Price', ascending=False)
    elif sort == "Discount":
        filtered_df = filtered_df.sort_values('Discount_Percentage', ascending=False)
    else:
        filtered_df = filtered_df.sort_values('Product_Name')
    
    st.markdown(f"### Showing {len(filtered_df)} products")
    
    # Display products in grid
    cols = st.columns(3)
    
    for idx, (_, product) in enumerate(filtered_df.iterrows()):
        with cols[idx % 3]:
            display_product_card(product, db)

def display_product_card(product, db):
    """Display individual product card"""
    
    is_out_of_stock = product.get('Quantity_in_Stock', 0) <= 0
    has_discount = product.get('Discount_Available', False) and product.get('Discount_Percentage', 0) > 0
    is_ml_predicted = 'Predicted_Risk' in product  # Check if ML predicted
    
    with st.container():
        # Product image placeholder
        st.markdown(f"""
            <div style="background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%); 
                        height: 200px; border-radius: 10px; display: flex; 
                        align-items: center; justify-content: center; margin-bottom: 1rem; position: relative;">
                <span style="font-size: 4rem;">🧴</span>
            </div>
        """, unsafe_allow_html=True)
        
        # Badges row
        badge_html = ""
        if has_discount:
            badge_html += f"""
                <span style="background: #fbbf24; color: white; padding: 0.25rem 0.75rem; 
                            border-radius: 20px; display: inline-block; font-weight: 600; 
                            font-size: 0.85rem; margin-right: 0.5rem;">
                    {product['Discount_Percentage']:.0f}% OFF
                </span>
            """
        
        if is_ml_predicted:
            badge_html += """
                <span style="background: #667eea; color: white; padding: 0.25rem 0.75rem; 
                            border-radius: 20px; display: inline-block; font-weight: 600; 
                            font-size: 0.85rem;">
                    🤖 AI Analyzed
                </span>
            """
        
        if badge_html:
            st.markdown(f'<div style="margin-bottom: 0.5rem;">{badge_html}</div>', unsafe_allow_html=True)
        
        # Product info
        st.markdown(f"**{product['Product_Name']}**")
        st.caption(f"{product['Sub_Category']} - {product['Brand']}")

        # Show ML prediction if available
        if is_ml_predicted:
            risk_color = {
                'CRITICAL': '#ef4444',
                'WARNING': '#f59e0b',
                'MODERATE': '#fbbf24',
                'SAFE': '#10b981'
            }.get(product.get('Predicted_Risk', 'SAFE'), '#10b981')
            
            st.markdown(f"""
                <div style="background: {risk_color}20; border-left: 3px solid {risk_color}; 
                            padding: 0.5rem; border-radius: 5px; margin: 0.5rem 0; font-size: 0.85rem;">
                    <strong style="color: {risk_color};">Risk: {product.get('Predicted_Risk', 'N/A')}</strong><br>
                    Expiry Confidence: {product.get('Expiry_Probability', 0):.0%}
                </div>
            """, unsafe_allow_html=True)
        
        # Price
        col1, col2 = st.columns(2)
        with col1:
            if has_discount:
                original_price = product.get('Unit_Price', 0) * (1 + product.get('GST_Percentage', 18)/100)
                st.markdown(f"<span style='text-decoration: line-through; color: #999;'>₹{original_price:.2f}</span>", unsafe_allow_html=True)
            st.markdown(f"<span style='font-size: 1.5rem; font-weight: 700; color: #ff6b9d;'>₹{product.get('Final_Price', 0):.2f}</span>", unsafe_allow_html=True)
        
        with col2:
            days_to_expiry = product.get('Days_to_Expiry', 365)
            if days_to_expiry <= 90:
                st.caption(f"⏰ {days_to_expiry:.0f} days")
        
        # Stock status
        if is_out_of_stock:
            st.error("❌ Out of Stock")
        else:
            stock_qty = product.get('Quantity_in_Stock', 0)
            st.success(f"✅ {stock_qty:.0f} in stock")
        
        # Add to cart button
        col1, col2 = st.columns(2)
        
        with col1:
            if not is_out_of_stock:
                if st.button("🛒 Add to Cart", key=f"add_{product['Product_ID']}", use_container_width=True):
                    add_to_cart(product)
                    st.success("Added to cart!")
                    time.sleep(0.5)
                    st.rerun()
        
        with col2:
            if st.button("👁️ Details", key=f"view_{product['Product_ID']}", use_container_width=True):
                show_product_details(product)
        
        st.markdown("---")

def add_to_cart(product):
    """Add product to cart"""
    cart_item = {
        'product_id': product['Product_ID'],
        'product_name': product['Product_Name'],
        'price': product['Final_Price'],
        'quantity': 1,
        'max_stock': product['Quantity_in_Stock']
    }
    
    # Check if already in cart
    existing = False
    for item in st.session_state.cart:
        if item['product_id'] == product['Product_ID']:
            if item['quantity'] < product['Quantity_in_Stock']:
                item['quantity'] += 1
            existing = True
            break
    
    if not existing:
        st.session_state.cart.append(cart_item)

@st.dialog("Product Details")
def show_product_details(product):
    """Show detailed product information"""
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown(f"### {product['Product_Name']}")
        st.write(f"**Brand:** {product['Brand']}")
        st.write(f"**Category:** {product['Sub_Category']}")
        
    
    with col2:
        st.write(f"**Price:** ₹{product['Final_Price']:.2f}")
        st.write(f"**Stock:** {product['Quantity_in_Stock']:.0f} units")
        st.write(f"**Expiry:** {pd.to_datetime(product['Expiry_Date']).strftime('%Y-%m-%d')}")
        st.write(f"**Days to Expiry:** {product['Days_to_Expiry']:.0f}")
    
    st.markdown("---")
    st.write(f"**Description:** Premium {product['Sub_Category']} product from {product['Brand']}")

# Shopping Cart
def show_cart(db):
    st.markdown("### 🛒 Shopping Cart")
    
    if not st.session_state.cart:
        st.info("Your cart is empty. Start shopping!")
        return
    
    # Display cart items
    total = 0
    
    for idx, item in enumerate(st.session_state.cart):
        with st.container():
            col1, col2, col3, col4 = st.columns([3, 2, 2, 1])
            
            with col1:
                st.markdown(f"**{item['product_name']}**")
            
            with col2:
                st.write(f"₹{item['price']:.2f}")
            
            with col3:
                # Quantity controls
                col_a, col_b, col_c = st.columns(3)
                
                with col_a:
                    if st.button("➖", key=f"dec_{idx}"):
                        if item['quantity'] > 1:
                            item['quantity'] -= 1
                            st.rerun()
                
                with col_b:
                    st.markdown(f"<center>{item['quantity']}</center>", unsafe_allow_html=True)
                
                with col_c:
                    if st.button("➕", key=f"inc_{idx}"):
                        if item['quantity'] < item['max_stock']:
                            item['quantity'] += 1
                            st.rerun()
            
            with col4:
                if st.button("🗑️", key=f"del_{idx}"):
                    st.session_state.cart.pop(idx)
                    st.rerun()
            
            item_total = item['price'] * item['quantity']
            st.caption(f"Subtotal: ₹{item_total:.2f}")
            total += item_total
            
            st.markdown("---")
    
    # Cart summary
    col1, col2 = st.columns([2, 1])
    
    with col2:
        st.markdown("### Summary")
        
        subtotal = total
        shipping = 0 if total > 500 else 50
        tax = subtotal * 0.18
        grand_total = subtotal + shipping + tax
        
        st.write(f"**Subtotal:** ₹{subtotal:.2f}")
        st.write(f"**Shipping:** ₹{shipping:.2f}")
        st.write(f"**Tax (18%):** ₹{tax:.2f}")
        st.markdown(f"### Total: ₹{grand_total:.2f}")
        
        if st.button("🛍️ Proceed to Checkout", type="primary", use_container_width=True):
            show_checkout(db, grand_total)

@st.dialog("Checkout")
def show_checkout(db, total):
    """Checkout process"""
    
    st.markdown("### 📦 Shipping Information")
    
    name = st.text_input("Full Name", value=st.session_state.user_name)
    email = st.text_input("Email", value=st.session_state.user_email)
    phone = st.text_input("Phone Number")
    
    address = st.text_area("Shipping Address")
    city = st.text_input("City")
    
    col1, col2 = st.columns(2)
    with col1:
        state = st.text_input("State")
    with col2:
        pincode = st.text_input("Pincode")
    
    st.markdown("---")
    st.markdown(f"### Total Amount: ₹{total:.2f}")
    
    if st.button("Place Order", type="primary", use_container_width=True):
        if name and email and phone and address and city and state and pincode:
            # Create order
            order_id = f"ORD{int(time.time())}"
            
            order_doc = {
                'order_id': order_id,
                'customer_email': email,
                'items': st.session_state.cart,
                'total_amount': total,
                'shipping_address': {
                    'name': name,
                    'phone': phone,
                    'street': address,
                    'city': city,
                    'state': state,
                    'pincode': pincode
                },
                'order_status': 'processing',
                'tracking_id': f"TRK{int(time.time())}",
                'ordered_at': datetime.now()
            }
            
            db['orders'].insert_one(order_doc)
            
            # Clear cart
            st.session_state.cart = []
            
            st.success(f"✅ Order placed successfully! Order ID: {order_id}")
            st.info(f"📧 Confirmation sent to {email}")
            time.sleep(2)
            st.rerun()
        else:
            st.warning("Please fill all fields")

# My Orders
def show_my_orders(db):
    st.markdown("### 📦 My Orders")
    
    orders_collection = db['orders']
    orders = list(orders_collection.find(
        {'customer_email': st.session_state.user_email},
        {'_id': 0}
    ).sort('ordered_at', -1))
    
    if not orders:
        st.info("No orders yet. Start shopping!")
        return
    
    for order in orders:
        with st.expander(f"📦 Order {order['order_id']} - ₹{order['total_amount']:.2f}"):
            col1, col2 = st.columns(2)
            
            with col1:
                st.write(f"**Status:** {order['order_status'].upper()}")
                st.write(f"**Tracking ID:** {order.get('tracking_id', 'N/A')}")
                st.write(f"**Order Date:** {order['ordered_at']}")
            
            with col2:
                st.write(f"**Items:** {len(order['items'])}")
                st.write(f"**Total:** ₹{order['total_amount']:.2f}")
            
            st.markdown("#### Items:")
            for item in order['items']:
                st.write(f"- {item['product_name']} x {item['quantity']} = ₹{item['price'] * item['quantity']:.2f}")
            
            if order['order_status'] not in ['delivered', 'cancelled']:
                if st.button("❌ Cancel Order", key=f"cancel_{order['order_id']}"):
                    try:
                        # Update order status in database
                        orders_collection = db['orders']
                        orders_collection.update_one(
                            {'order_id': order['order_id']},
                            {
                                '$set': {
                                    'order_status': 'cancelled',
                                    'cancelled_at': datetime.now(),
                                    'cancelled_by': 'customer'
                                }
                            }
                        )
                        st.success("✅ Order cancelled successfully!")
                        st.info("Your refund will be processed within 3-5 business days.")
                        time.sleep(2)
                        st.rerun()
                    except Exception as e:
                        st.error(f"Failed to cancel order: {e}")

# Support Tickets
def show_support(db):
    st.markdown("### 🎫 Customer Support")
    
    tab1, tab2 = st.tabs(["My Tickets", "Create New Ticket"])
    
    with tab1:
        tickets_collection = db['tickets']
        tickets = list(tickets_collection.find(
            {'customer_email': st.session_state.user_email},
            {'_id': 0}
        ).sort('created_at', -1))
        
        if not tickets:
            st.info("No support tickets")
        else:
            for ticket in tickets:
                status_color = "🟢" if ticket['status'] == 'resolved' else "🟡"
                with st.expander(f"{status_color} {ticket['ticket_id']} - {ticket['subject']}"):
                    st.write(f"**Status:** {ticket['status'].upper()}")
                    st.write(f"**Created:** {ticket['created_at']}")
                    st.markdown("---")
                    st.write(f"**Your Message:**")
                    st.info(ticket['message'])
                    
                    if ticket.get('admin_response'):
                        st.write(f"**Support Response:**")
                        st.success(ticket['admin_response'])
    
    with tab2:
        st.markdown("#### Raise a New Ticket")
        
        subject = st.text_input("Subject")
        message = st.text_area("Describe your issue")
        
        if st.button("Submit Ticket", type="primary"):
            if subject and message:
                ticket_id = f"TKT{int(time.time())}"
                
                ticket_doc = {
                    'ticket_id': ticket_id,
                    'customer_email': st.session_state.user_email,
                    'subject': subject,
                    'message': message,
                    'status': 'open',
                    'created_at': datetime.now()
                }
                
                db['tickets'].insert_one(ticket_doc)
                st.success(f"✅ Ticket created: {ticket_id}")
                time.sleep(1)
                st.rerun()
            else:
                st.warning("Please fill all fields")

# Customer Feedback
def show_customer_feedback(db):
    st.markdown("### 💬 Product Feedback")
    
    tab1, tab2 = st.tabs(["My Reviews", "Write Review"])
    
    with tab1:
        feedback_collection = db['feedbacks']
        feedbacks = list(feedback_collection.find(
            {'customer_email': st.session_state.user_email},
            {'_id': 0}
        ).sort('created_at', -1))
        
        if not feedbacks:
            st.info("You haven't reviewed any products yet")
        else:
            for fb in feedbacks:
                with st.container():
                    col1, col2 = st.columns([3, 1])
                    
                    with col1:
                        st.write(f"**Product ID:** {fb.get('product_id', 'General')}")
                        st.write(fb['comment'])
                    
                    with col2:
                        rating = "⭐" * fb['rating']
                        st.markdown(f"**{rating}**")
                    
                    st.caption(f"Posted: {fb['created_at']}")
                    st.markdown("---")
    
    with tab2:
        st.markdown("#### Write a Review")
        
        products_df = load_products(db)
        
        if not products_df.empty:
            product_options = products_df['Product_Name'].tolist()
            selected_product = st.selectbox("Select Product", product_options)
            
            if selected_product:
                product = products_df[products_df['Product_Name'] == selected_product].iloc[0]
                
                rating = st.slider("Rating", 1, 5, 5)
                comment = st.text_area("Your Review")
                
                if st.button("Submit Review", type="primary"):
                    if comment:
                        feedback_doc = {
                            'customer_email': st.session_state.user_email,
                            'product_id': product['Product_ID'],
                            'rating': rating,
                            'comment': comment,
                            'created_at': datetime.now()
                        }
                        
                        db['feedbacks'].insert_one(feedback_doc)
                        st.success("✅ Review submitted successfully!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.warning("Please write a comment")

# Helper function to load products
def load_products(db):
    try:
        # Try processed_dataset first
        products_collection = db['processed_dataset']
        products = list(products_collection.find({}, {'_id': 0}))
        
        if len(products) == 0:
            # Try raw_dataset
            raw_collection = db['raw_dataset']
            raw_products = list(raw_collection.find({}, {'_id': 0}))
            
            if len(raw_products) > 0:
                # Process raw data
                today = datetime.now()
                processed = []
                
                for p in raw_products:
                    try:
                        # Parse dates
                        if isinstance(p.get('Expiry_Date'), str):
                            expiry_date = pd.to_datetime(p.get('Expiry_Date'))
                        else:
                            expiry_date = p.get('Expiry_Date')
                        
                        if isinstance(p.get('Manufacture_Date'), str):
                            manufacture_date = pd.to_datetime(p.get('Manufacture_Date'))
                        else:
                            manufacture_date = p.get('Manufacture_Date')
                        
                        days_to_expiry = (expiry_date - today).days if expiry_date else 0
                        
                        p['Days_to_Expiry'] = days_to_expiry
                        p['Is_Expired'] = days_to_expiry < 0
                        p['Expiry_Date'] = expiry_date
                        p['Manufacture_Date'] = manufacture_date
                        processed.append(p)
                    except:
                        continue
                
                products = processed
        
        # Convert to DataFrame
        if products:
            df = pd.DataFrame(products)
            # Ensure numeric columns
            numeric_cols = ['Quantity_in_Stock', 'Unit_Price', 'Final_Price', 'Days_to_Expiry', 
                           'Discount_Percentage', 'GST_Percentage']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            return df
        return pd.DataFrame()
        
    except Exception as e:
        st.error(f"Error loading products: {e}")
        return pd.DataFrame()