import streamlit as st
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import pymongo
from pymongo import MongoClient
import bcrypt
import plotly.express as px
import plotly.graph_objects as go
from PIL import Image
import io
import pickle
import json
import time

from admin import (
    show_admin_dashboard_home, show_orders, show_analytics, show_discount_management,
    show_feedback, show_low_stock, show_near_expiry, show_products_management,
    show_tickets)
from customer import (
    show_cart, show_checkout, show_customer_feedback, show_customer_home, show_my_orders,
    show_product_details, show_support, st)

# Page configuration
st.set_page_config(
    page_title="Cosmetics Inventory Management System",
    page_icon="🧴",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for beautiful UI
def load_css():
    st.markdown("""
        <style>
        /* Main theme colors */
        :root {
            --primary: #667eea;
            --secondary: #764ba2;
            --success: #10b981;
            --danger: #ef4444;
            --warning: #f59e0b;
        }
        
        /* Hide Streamlit branding */
        #MainMenu {visibility: hidden;}
        footer {visibility: hidden;}
        
        /* Custom header */
        .main-header {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            padding: 2rem;
            border-radius: 10px;
            color: white;
            text-align: center;
            margin-bottom: 2rem;
            box-shadow: 0 4px 15px rgba(0,0,0,0.2);
        }
        
        /* Stat cards */
        .stat-card {
            background: white;
            padding: 1.5rem;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
            text-align: center;
            border-left: 4px solid #667eea;
        }
        
        .stat-value {
            font-size: 2.5rem;
            font-weight: 700;
            color: #667eea;
        }
        
        .stat-label {
            color: #666;
            font-size: 0.9rem;
            margin-top: 0.5rem;
        }
        
        /* Login/Register forms */
        .auth-container {
            max-width: 500px;
            margin: 0 auto;
            padding: 2rem;
            background: white;
            border-radius: 15px;
            box-shadow: 0 10px 40px rgba(0,0,0,0.1);
        }
        
        /* Badges */
        .badge-critical {
            background: #ef4444;
            color: white;
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
        }
        
        .badge-warning {
            background: #f59e0b;
            color: white;
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
        }
        
        .badge-safe {
            background: #10b981;
            color: white;
            padding: 0.25rem 0.75rem;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 600;
        }
        
        /* Sidebar */
        .css-1d391kg {
            background: linear-gradient(180deg, #1f2937 0%, #111827 100%);
        }
        
        /* Buttons */
        .stButton>button {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            border: none;
            border-radius: 8px;
            padding: 0.5rem 2rem;
            font-weight: 600;
            transition: transform 0.2s;
        }
        
        .stButton>button:hover {
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(102, 126, 234, 0.4);
        }
        
        /* Product cards */
        .product-card {
            background: white;
            border-radius: 10px;
            padding: 1rem;
            box-shadow: 0 2px 8px rgba(0,0,0,0.1);
            margin-bottom: 1rem;
            border: 1px solid #eee;
        }
        
        .product-card:hover {
            box-shadow: 0 4px 16px rgba(0,0,0,0.15);
            transform: translateY(-2px);
            transition: all 0.3s;
        }
        
        /* Tables */
        .dataframe {
            border: none !important;
            border-radius: 10px;
            overflow: hidden;
        }
        
        .dataframe thead tr {
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%) !important;
            color: white !important;
        }
        
        /* Success message */
        .success-message {
            background: #d1fae5;
            border-left: 4px solid #10b981;
            padding: 1rem;
            border-radius: 8px;
            color: #065f46;
        }
        
        /* Error message */
        .error-message {
            background: #fee2e2;
            border-left: 4px solid #ef4444;
            padding: 1rem;
            border-radius: 8px;
            color: #991b1b;
        }
        </style>
    """, unsafe_allow_html=True)

# MongoDB Connection
@st.cache_resource
def get_database():
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db = client['App']  # Changed from 'Data' to 'App'
        return db
    except Exception as e:
        st.error(f"Database connection failed: {e}")
        return None

# Initialize session state
def init_session_state():
    if 'authenticated' not in st.session_state:
        st.session_state.authenticated = False
    if 'user_role' not in st.session_state:
        st.session_state.user_role = None
    if 'user_email' not in st.session_state:
        st.session_state.user_email = None
    if 'user_name' not in st.session_state:
        st.session_state.user_name = None
    if 'cart' not in st.session_state:
        st.session_state.cart = []
    if 'page' not in st.session_state:
        st.session_state.page = 'login'

# Hash password
def hash_password(password):
    return bcrypt.hashpw(password.encode('utf-8'), bcrypt.gensalt())

# Verify password
def verify_password(password, hashed):
    return bcrypt.checkpw(password.encode('utf-8'), hashed)

# Load ML Model
@st.cache_resource
def load_ml_model():
    try:
        with open('expiry_prediction_model.pkl', 'rb') as f:
            model = pickle.load(f)
        with open('model_metadata.pkl', 'rb') as f:
            metadata = pickle.load(f)
        with open('preprocessors.pkl', 'rb') as f:
            preprocessors = pickle.load(f)
        return model, metadata, preprocessors
    except Exception as e:
        st.warning(f"ML Model not loaded: {e}")
        return None, None, None

# Predict expiry for new product
def predict_expiry(product_data, model, preprocessors):
    try:
        from datetime import datetime
        
        # Extract feature names
        feature_names = preprocessors['feature_names']
        
        # Calculate derived features
        expiry_date = pd.to_datetime(product_data['Expiry_Date'])
        manufacture_date = pd.to_datetime(product_data['Manufacture_Date'])
        days_to_expiry = (expiry_date - datetime.now()).days
        age_of_stock = (datetime.now() - manufacture_date).days
        
        # Calculate additional features
        profit_margin = ((product_data['Unit_Price'] - product_data['Unit_Cost']) / 
                        product_data['Unit_Price'] * 100)
        stock_turnover = (product_data.get('Units_Sold_Last_Month', 0) / 
                         (product_data['Quantity_in_Stock'] + 1))
        
        # Encode expiry risk
        if days_to_expiry <= 0:
            risk_encoded = 0  # Expired
        elif days_to_expiry <= 7:
            risk_encoded = 1  # Critical
        elif days_to_expiry <= 30:
            risk_encoded = 4  # Warning
        elif days_to_expiry <= 90:
            risk_encoded = 2  # Moderate
        else:
            risk_encoded = 3  # Safe
        
        # Encode stock age
        if age_of_stock <= 30:
            age_encoded = 2  # New
        elif age_of_stock <= 90:
            age_encoded = 1  # Medium
        else:
            age_encoded = 0  # Old
        
        # Create feature array
        features = {
            'Quantity_in_Stock': product_data['Quantity_in_Stock'],
            'Days_to_Expiry': days_to_expiry,
            'Units_Sold_Last_Month': product_data.get('Units_Sold_Last_Month', 0),
            'Age_of_Stock_Days': age_of_stock,
            'Profit_Margin': profit_margin,
            'Stock_Turnover_Ratio': stock_turnover,
            'Expiry_Risk_Encoded': risk_encoded,
            'Stock_Age_Encoded': age_encoded,
            'Unit_Cost': product_data['Unit_Cost'],
            'Unit_Price': product_data['Unit_Price']
        }
        
        # Create feature vector in correct order
        feature_vector = np.array([[features.get(f, 0) for f in feature_names]])
        
        # Make prediction
        prediction = model.predict(feature_vector)[0]
        probability = model.predict_proba(feature_vector)[0]
        
        # Determine risk level
        if days_to_expiry <= 0:
            risk_level = "EXPIRED"
            color_code = "red"
        elif days_to_expiry <= 7:
            risk_level = "CRITICAL"
            color_code = "red"
        elif days_to_expiry <= 30:
            risk_level = "WARNING"
            color_code = "orange"
        elif days_to_expiry <= 90:
            risk_level = "MODERATE"
            color_code = "yellow"
        else:
            risk_level = "SAFE"
            color_code = "green"
        
        return {
            'prediction': 'Will Expire Soon' if prediction == 1 else 'Safe',
            'expiry_probability': probability[1],
            'safe_probability': probability[0],
            'days_to_expiry': days_to_expiry,
            'risk_level': risk_level,
            'color_code': color_code,
            'needs_discount': days_to_expiry <= 90 and product_data['Quantity_in_Stock'] > 0
        }
    except Exception as e:
        st.error(f"Prediction error: {e}")
        return None

# Authentication functions
def register_user(db, full_name, email, password, role, phone=None, address=None, secret_code=None):
    try:
        users_collection = db['users']
        
        # Check if user exists
        if users_collection.find_one({'email': email}):
            return False, "Email already registered"
        
        # Verify admin secret code
        if role == 'admin':
            if secret_code != 'COSM2025ADMIN':
                return False, "Invalid admin secret code"
        
        # Hash password
        hashed_pwd = hash_password(password)
        
        # Create user document
        user_doc = {
            'fullName': full_name,
            'email': email,
            'password': hashed_pwd,
            'role': role,
            'phone': phone,
            'address': address,
            'registeredAt': datetime.now(),
            'isActive': True
        }
        
        users_collection.insert_one(user_doc)
        return True, "Registration successful!"
        
    except Exception as e:
        return False, f"Registration failed: {str(e)}"

def login_user(db, email, password, role):
    try:
        users_collection = db['users']
        user = users_collection.find_one({'email': email, 'role': role, 'isActive': True})
        
        if user and verify_password(password, user['password']):
            st.session_state.authenticated = True
            st.session_state.user_role = role
            st.session_state.user_email = email
            st.session_state.user_name = user['fullName']
            return True, "Login successful!"
        else:
            return False, "Invalid credentials"
            
    except Exception as e:
        return False, f"Login failed: {str(e)}"

def logout():
    st.session_state.authenticated = False
    st.session_state.user_role = None
    st.session_state.user_email = None
    st.session_state.user_name = None
    st.session_state.cart = []
    st.session_state.page = 'login'

# Load products from database
@st.cache_data(ttl=300)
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
                # Process and use raw data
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
            numeric_cols = ['Quantity_in_Stock', 'Unit_Price', 'Final_Price', 'Days_to_Expiry']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0)
            return df
        return pd.DataFrame()
        
    except Exception as e:
        st.error(f"Error loading products: {e}")
        return pd.DataFrame()

# Main application
def main():
    load_css()
    init_session_state()
    
    db = get_database()
    if db is None:
        st.error("Failed to connect to database. Please check MongoDB connection.")
        return
    
    # Show authentication page or dashboard based on login status
    if not st.session_state.authenticated:
        show_auth_page(db)
    else:
        if st.session_state.user_role == 'admin':
            show_admin_dashboard(db)
        else:
            show_customer_dashboard(db)

# Authentication Page
def show_auth_page(db):
    st.markdown("""
        <div class="main-header">
            <h1>🧴 Cosmetics Inventory Management System</h1>
            <p>Expiry Aware • AI-Powered • Real-time Analytics</p>
        </div>
    """, unsafe_allow_html=True)
    
    col1, col2, col3 = st.columns([1, 2, 1])
    
    with col2:
        tab1, tab2 = st.tabs(["🔐 Login", "📝 Register"])
        
        with tab1:
            st.markdown("### Login to Your Account")
            
            role = st.selectbox("Select Role", ["customer", "admin"], key="login_role")
            email = st.text_input("Email Address", key="login_email")
            password = st.text_input("Password", type="password", key="login_password")
            
            if st.button("Login", key="login_btn", use_container_width=True):
                if email and password:
                    success, message = login_user(db, email, password, role)
                    if success:
                        st.success(message)
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(message)
                else:
                    st.warning("Please fill in all fields")
        
        with tab2:
            st.markdown("### Create New Account")
            
            reg_role = st.selectbox("Select Role", ["customer", "admin"], key="reg_role")
            reg_name = st.text_input("Full Name", key="reg_name")
            reg_email = st.text_input("Email Address", key="reg_email")
            reg_password = st.text_input("Password", type="password", key="reg_password")
            
            if reg_role == "customer":
                reg_phone = st.text_input("Phone Number", key="reg_phone")
                reg_address = st.text_area("Address", key="reg_address")
                reg_secret = None
            else:
                reg_phone = None
                reg_address = None
                reg_secret = st.text_input("Admin Secret Code", type="password", key="reg_secret")
                st.info("🔒 Admin secret code required: COSM2025ADMIN")
            
            if st.button("Register", key="reg_btn", use_container_width=True):
                if reg_name and reg_email and reg_password:
                    success, message = register_user(
                        db, reg_name, reg_email, reg_password, reg_role, 
                        reg_phone, reg_address, reg_secret
                    )
                    if success:
                        st.success(message)
                        st.info("Please login with your credentials")
                    else:
                        st.error(message)
                else:
                    st.warning("Please fill in all required fields")

# Admin Dashboard
def show_admin_dashboard(db):
    # Sidebar
    with st.sidebar:
        st.markdown(f"""
            <div style='text-align: center; padding: 1rem; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 10px; margin-bottom: 1rem;'>
                <h2 style='color: white; margin: 0;'>🧴 Admin Panel</h2>
            </div>
            <div style='text-align: center; padding: 0.5rem; background: #f3f4f6; border-radius: 8px; margin-bottom: 1rem;'>
                <p style='margin: 0; color: #666; font-size: 0.9rem;'>Welcome,</p>
                <p style='margin: 0; font-weight: 600; color: #333;'>{st.session_state.user_name}</p>
                <p style='margin: 0; color: #667eea; font-size: 0.85rem;'>Administrator</p>
            </div>
        """, unsafe_allow_html=True)
        
        menu = st.radio(
            "Navigation",
            ["📊 Dashboard", "📦 Products", "⚠️ Near Expiry", "📉 Low Stock", 
             "🏷️ Sales & Discounts", "📋 Orders", "🎫 Tickets", "💬 Feedback", "📈 Analytics"],
            key="admin_menu"
        )
        
        st.markdown("---")
        
        if st.button("🚪 Logout", use_container_width=True):
            logout()
            st.rerun()
    
    # Main content based on menu selection
    if menu == "📊 Dashboard":
        show_admin_dashboard_home(db)
    elif menu == "📦 Products":
        show_products_management(db)
    elif menu == "⚠️ Near Expiry":
        show_near_expiry(db)
    elif menu == "📉 Low Stock":
        show_low_stock(db)
    elif menu == "🏷️ Sales & Discounts":
        show_discount_management(db)
    elif menu == "📋 Orders":
        show_orders(db)
    elif menu == "🎫 Tickets":
        show_tickets(db)
    elif menu == "💬 Feedback":
        show_feedback(db)
    elif menu == "📈 Analytics":
        show_analytics(db)

# Customer Dashboard  
def show_customer_dashboard(db):
    # Sidebar
    with st.sidebar:
        st.markdown(f"""
            <div style='text-align: center; padding: 1rem; background: linear-gradient(135deg, #ff6b9d 0%, #c44569 100%); border-radius: 10px; margin-bottom: 1rem;'>
                <h2 style='color: white; margin: 0;'>🛍️ Shop</h2>
            </div>
            <div style='text-align: center; padding: 0.5rem; background: #f3f4f6; border-radius: 8px; margin-bottom: 1rem;'>
                <p style='margin: 0; color: #666; font-size: 0.9rem;'>Welcome,</p>
                <p style='margin: 0; font-weight: 600; color: #333;'>{st.session_state.user_name}</p>
                <p style='margin: 0; color: #ff6b9d; font-size: 0.85rem;'>Customer</p>
            </div>
        """, unsafe_allow_html=True)
        
        menu = st.radio(
            "Navigation",
            ["🏠 Home", "🛒 Cart", "📦 My Orders", "🎫 Support", "💬 Feedback"],
            key="customer_menu"
        )
        
        st.markdown("---")
        
        cart_count = len(st.session_state.cart)
        st.markdown(f"### 🛒 Cart ({cart_count})")
        
        st.markdown("---")
        
        if st.button("🚪 Logout", use_container_width=True):
            logout()
            st.rerun()
    
    # Main content
    if menu == "🏠 Home":
        show_customer_home(db)
    elif menu == "🛒 Cart":
        show_cart(db)
    elif menu == "📦 My Orders":
        show_my_orders(db)
    elif menu == "🎫 Support":
        show_support(db)
    elif menu == "💬 Feedback":
        show_customer_feedback(db)

# Continue in next part...
if __name__ == "__main__":
    main()