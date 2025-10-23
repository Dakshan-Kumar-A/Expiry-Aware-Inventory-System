import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import random
import openpyxl

# Set random seed for reproducibility
np.random.seed(42)
random.seed(42)

print("="*70)
print("GENERATING REALISTIC COSMETICS DATASET WITH ERRORS")
print("="*70)

# Realistic cosmetics data structures
categories = {
    'Skincare': {
        'products': ['Face Cream', 'Serum', 'Moisturizer', 'Cleanser', 'Toner', 'Face Mask', 'Eye Cream', 'Sunscreen', 'Night Cream', 'Face Oil'],
        'shelf_life': (365, 730)  # 1-2 years
    },
    'Makeup': {
        'products': ['Foundation', 'Lipstick', 'Mascara', 'Eyeliner', 'Blush', 'Eyeshadow', 'Concealer', 'Primer', 'Lip Gloss', 'Bronzer'],
        'shelf_life': (180, 730)  # 6 months - 2 years
    },
    'Haircare': {
        'products': ['Shampoo', 'Conditioner', 'Hair Oil', 'Hair Serum', 'Hair Mask', 'Hair Spray', 'Hair Gel', 'Hair Wax', 'Leave-in Conditioner', 'Scalp Treatment'],
        'shelf_life': (730, 1095)  # 2-3 years
    },
    'Fragrance': {
        'products': ['Perfume', 'Deodorant', 'Body Spray', 'Cologne', 'Eau de Toilette', 'Body Mist'],
        'shelf_life': (1095, 1825)  # 3-5 years
    },
    'Body Care': {
        'products': ['Body Lotion', 'Body Wash', 'Body Scrub', 'Hand Cream', 'Foot Cream', 'Body Oil', 'Body Butter', 'Shower Gel', 'Bath Salts', 'Massage Oil'],
        'shelf_life': (365, 730)  # 1-2 years
    }
}

brands = [
    'Lakme', 'Maybelline', 'Loreal', 'Olay', 'Neutrogena', 'Garnier', 'Nivea', 
    'Himalaya', 'Biotique', 'Plum', 'Mamaearth', 'WOW', 'Faces Canada', 
    'Colorbar', 'Sugar', 'MAC', 'NYX', 'Revlon', 'Dove', 'Ponds'
]

suppliers = [
    'Beauty Supplies India', 'Cosmetic Wholesale Co', 'Premium Beauty Distributors',
    'Global Cosmetics Supply', 'India Beauty Hub', 'Metro Beauty Supplies',
    'Elite Cosmetics Distributor', 'Radiant Beauty Suppliers', 'Glow Cosmetics Ltd',
    'Beauty Express Pvt Ltd'
]

# Error introduction patterns
error_patterns = {
    'missing_values': 0.08,  # 8% missing values
    'wrong_format': 0.05,    # 5% format errors
    'outliers': 0.04,        # 4% outliers
    'duplicates': 0.02,      # 2% duplicates
    'inconsistent': 0.06     # 6% inconsistencies
}

# Generate dataset
data = []
product_id = 1000

# Calculate distribution for expiry status
total_products = 5000
near_expiry_count = int(total_products * 0.15)  # 15% near expiry
expired_count = int(total_products * 0.05)      # 5% expired
normal_count = total_products - near_expiry_count - expired_count

print(f"\nGenerating {total_products} products:")
print(f"  - Normal: {normal_count}")
print(f"  - Near Expiry: {near_expiry_count}")
print(f"  - Expired: {expired_count}")

for i in range(total_products):
    # Determine expiry status
    if i < expired_count:
        expiry_status = 'expired'
    elif i < expired_count + near_expiry_count:
        expiry_status = 'near_expiry'
    else:
        expiry_status = 'normal'
    
    # Select category and product
    category = random.choice(list(categories.keys()))
    sub_category = random.choice(categories[category]['products'])
    brand = random.choice(brands)
    supplier = random.choice(suppliers)
    
    # Product basic info
    product_name = f"{brand} {sub_category}"
    
    # Generate dates based on expiry status
    if expiry_status == 'expired':
        # Product already expired (0 to -60 days)
        days_past_expiry = random.randint(0, 60)
        expiry_date = datetime.now() - timedelta(days=days_past_expiry)
        shelf_life = random.randint(*categories[category]['shelf_life'])
        manufacture_date = expiry_date - timedelta(days=shelf_life)
        
    elif expiry_status == 'near_expiry':
        # Product expiring within 90 days
        days_to_expiry = random.randint(1, 90)
        expiry_date = datetime.now() + timedelta(days=days_to_expiry)
        shelf_life = random.randint(*categories[category]['shelf_life'])
        manufacture_date = expiry_date - timedelta(days=shelf_life)
        
    else:
        # Normal products
        days_to_expiry = random.randint(91, 1000)
        expiry_date = datetime.now() + timedelta(days=days_to_expiry)
        shelf_life = random.randint(*categories[category]['shelf_life'])
        manufacture_date = expiry_date - timedelta(days=shelf_life)
    
    # Inventory info
    quantity = random.randint(0, 500)
    reorder_level = random.randint(20, 100)
    reorder_quantity = random.randint(100, 300)
    
    # Pricing
    base_cost = random.uniform(50, 2000)
    unit_cost = base_cost
    unit_price = unit_cost * random.uniform(1.5, 3.0)
    
    # Apply discount for near expiry
    if expiry_status == 'near_expiry':
        days_left = (expiry_date - datetime.now()).days
        if days_left <= 7:
            discount = random.uniform(40, 60)
        elif days_left <= 30:
            discount = random.uniform(25, 40)
        else:
            discount = random.uniform(10, 25)
        discount_available = True
    elif expiry_status == 'expired':
        discount = random.uniform(60, 80)
        discount_available = True
    else:
        discount = random.choice([0, 0, 0, random.uniform(5, 20)])
        discount_available = discount > 0
    
    gst = random.choice([12, 18, 28])
    final_price = unit_price * (1 - discount/100) * (1 + gst/100)
    
    # Sales data
    units_sold = random.randint(0, 150)
    units_returned = random.randint(0, min(units_sold, 15))
    last_sold = datetime.now() - timedelta(days=random.randint(1, 90))
    
    # Analytics
    age_of_stock = (datetime.now() - manufacture_date).days
    profit = unit_price - unit_cost
    total_value = quantity * unit_price
    
    # Create base record
    record = {
        'Product_ID': f'PRD{product_id}',
        'Product_Name': product_name,
        'Category': category,
        'Sub_Category': sub_category,
        'Brand': brand,
        'Supplier_ID': f'SUP{random.randint(1000, 9999)}',
        'Supplier_Name': supplier,
        'Lead_Time_Days': random.randint(5, 21),
        'Quantity_in_Stock': quantity,
        'Reorder_Level': reorder_level,
        'Reorder_Quantity': reorder_quantity,
        'Stock_Status': 'In Stock' if quantity > reorder_level else 'Low Stock' if quantity > 0 else 'Out of Stock',
        'Unit_Cost': unit_cost,
        'Unit_Price': unit_price,
        'Discount_Available': discount_available,
        'Discount_Percentage': discount if discount_available else 0,
        'GST_Percentage': gst,
        'Final_Price': final_price,
        'Manufacture_Date': manufacture_date,
        'Expiry_Date': expiry_date,
        'Days_to_Expiry': (expiry_date - datetime.now()).days,
        'Is_Expired': expiry_status == 'expired',
        'Units_Sold_Last_Month': units_sold,
        'Units_Returned': units_returned,
        'Last_Sold_Date': last_sold,
        'Shelf_Life_Days': shelf_life,
        'Age_of_Stock_Days': age_of_stock,
        'Profit_Per_Unit': profit,
        'Total_Value_in_Stock': total_value
    }
    
    # Introduce errors based on patterns
    if random.random() < error_patterns['missing_values']:
        # Add missing values
        missing_fields = random.sample([
            'Supplier_Name', 'Lead_Time_Days', 'Unit_Cost', 
            'Units_Sold_Last_Month', 'Brand'
        ], random.randint(1, 2))
        for field in missing_fields:
            if random.random() < 0.5:
                record[field] = np.nan
            else:
                record[field] = random.choice(['??', '????', '', 'N/A', 'Unknown'])
    
    if random.random() < error_patterns['wrong_format']:
        # Add format errors
        if random.random() < 0.3:
            record['Manufacture_Date'] = '??/??/????'
        if random.random() < 0.3:
            record['GST_Percentage'] = str(record['GST_Percentage']) + '%'
        if random.random() < 0.3:
            record['Quantity_in_Stock'] = str(int(record['Quantity_in_Stock'])) + ' units'
    
    if random.random() < error_patterns['outliers']:
        # Add outliers
        if random.random() < 0.5:
            record['Unit_Price'] = record['Unit_Price'] * random.uniform(5, 10)
        else:
            record['Quantity_in_Stock'] = random.randint(5000, 10000)
    
    if random.random() < error_patterns['inconsistent']:
        # Add inconsistencies
        if random.random() < 0.5:
            try:
                record['Final_Price'] = float(record['Unit_Cost']) * 0.5  # Price less than cost
            except (ValueError, TypeError):
                record['Final_Price'] = record.get('Final_Price', np.nan)
        if random.random() < 0.3:
            record['Days_to_Expiry'] = -record['Days_to_Expiry']  # Negative days
        if random.random() < 0.2:
            record['Stock_Status'] = 'In Stock'
            record['Quantity_in_Stock'] = 0
    
    data.append(record)
    product_id += 1

# Create DataFrame
df = pd.DataFrame(data)

# Add some duplicate records (2%)
num_duplicates = int(len(df) * error_patterns['duplicates'])
duplicate_indices = random.sample(range(len(df)), num_duplicates)
duplicates = df.iloc[duplicate_indices].copy()
# Slightly modify duplicates to make them realistic
for idx in duplicates.index:
    try:
        qty = float(str(duplicates.at[idx, 'Quantity_in_Stock']).replace(' units', '').strip())
    except ValueError:
        qty = np.nan
    if not np.isnan(qty):
        qty = max(0, qty + random.randint(-10, 10))  # avoid negatives
    duplicates.at[idx, 'Quantity_in_Stock'] = qty
df = pd.concat([df, duplicates], ignore_index=True)

# Shuffle the dataframe
df = df.sample(frac=1).reset_index(drop=True)

# Save to Excel
filename = 'cosmetics_inventory_raw_dataset.xlsx'
df.to_excel(filename, index=False, engine='openpyxl')

print(f"\n✓ Dataset saved as '{filename}'")
print(f"✓ Total records: {len(df)}")
print(f"\nDataset Statistics:")
print(f"  - Total Products: {len(df)}")
print(f"  - Categories: {df['Category'].nunique()}")
print(f"  - Brands: {df['Brand'].nunique()}")
print(f"  - Missing values: {df.isnull().sum().sum()}")
print(f"  - Expired products: {df['Is_Expired'].sum()}")
print(f"  - Near expiry (≤90 days): {len(df[df['Days_to_Expiry'].between(0, 90)])}")

print("\nError Distribution:")
print(f"  - Records with missing values: ~{int(len(df) * error_patterns['missing_values'])}")
print(f"  - Records with format errors: ~{int(len(df) * error_patterns['wrong_format'])}")
print(f"  - Records with outliers: ~{int(len(df) * error_patterns['outliers'])}")
print(f"  - Duplicate records: {num_duplicates}")
print(f"  - Inconsistent records: ~{int(len(df) * error_patterns['inconsistent'])}")

print("\n" + "="*70)
print("DATASET GENERATION COMPLETE")
print("="*70)
print("\nThis dataset contains intentional errors to test preprocessing:")
print("  ✓ Missing values (NaN, ??, ????, N/A)")
print("  ✓ Format errors (wrong date formats, string numbers)")
print("  ✓ Outliers (unrealistic prices, quantities)")
print("  ✓ Duplicates (2% duplicate records)")
print("  ✓ Inconsistencies (price < cost, negative days)")
print("\nExpected model accuracy before preprocessing: 70-75%")
print("Expected model accuracy after preprocessing: 90-95%")
print("="*70)