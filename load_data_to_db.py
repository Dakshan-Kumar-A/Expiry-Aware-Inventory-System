#!/usr/bin/env python3
"""
Data Loading Script for Cosmetics Inventory Management System
This script loads data from Excel files into MongoDB collections.
"""

import pandas as pd
import numpy as np
from datetime import datetime
from pymongo import MongoClient
import os
import sys

def load_data_to_mongodb():
    """Load data from Excel files into MongoDB collections."""
    
    print("="*70)
    print("LOADING DATA INTO MONGODB")
    print("="*70)
    
    # MongoDB Connection
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db = client['App']
        print("✓ Connected to MongoDB (Database: App)")
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        print("Please ensure MongoDB is running on localhost:27017")
        return False
    
    # Check if Excel files exist
    raw_file = 'cosmetics_inventory_raw_dataset.xlsx'
    processed_file = 'cosmetics_inventory_processed_dataset.xlsx'
    
    if not os.path.exists(raw_file):
        print(f"❌ Raw dataset file not found: {raw_file}")
        print("Please run data_generation/data.py first to generate the dataset.")
        return False
    
    # Load raw data
    print(f"\n[1] Loading raw data from {raw_file}...")
    try:
        df_raw = pd.read_excel(raw_file)
        print(f"   ✓ Loaded {len(df_raw)} records")
        
        # Store in MongoDB
        raw_collection = db['raw_dataset']
        raw_collection.delete_many({})  # Clear existing data
        
        # Convert to records and handle data types
        raw_records = df_raw.to_dict('records')
        for record in raw_records:
            for key, value in record.items():
                if pd.isna(value):
                    record[key] = None
                elif isinstance(value, (pd.Timestamp, datetime)):
                    record[key] = value.isoformat()
                elif isinstance(value, np.integer):
                    record[key] = int(value)
                elif isinstance(value, np.floating):
                    record[key] = float(value)
        
        raw_collection.insert_many(raw_records)
        print(f"   ✓ Stored {len(raw_records)} records in 'raw_dataset' collection")
        
    except Exception as e:
        print(f"   ❌ Error loading raw data: {e}")
        return False
    
    # Load processed data if available
    if os.path.exists(processed_file):
        print(f"\n[2] Loading processed data from {processed_file}...")
        try:
            df_processed = pd.read_excel(processed_file)
            print(f"   ✓ Loaded {len(df_processed)} records")
            
            # Store in MongoDB
            processed_collection = db['processed_dataset']
            processed_collection.delete_many({})  # Clear existing data
            
            # Convert to records and handle data types
            processed_records = df_processed.to_dict('records')
            for record in processed_records:
                for key, value in record.items():
                    if pd.isna(value):
                        record[key] = None
                    elif isinstance(value, (pd.Timestamp, datetime)):
                        record[key] = value.isoformat()
                    elif isinstance(value, np.integer):
                        record[key] = int(value)
                    elif isinstance(value, np.floating):
                        record[key] = float(value)
                    elif isinstance(value, bool):
                        record[key] = bool(value)
            
            processed_collection.insert_many(processed_records)
            print(f"   ✓ Stored {len(processed_records)} records in 'processed_dataset' collection")
            
        except Exception as e:
            print(f"   ❌ Error loading processed data: {e}")
            return False
    else:
        print(f"\n[2] Processed dataset file not found: {processed_file}")
        print("   Raw data is available, but processed data will be generated on-the-fly")
    
    # Verify data was loaded
    print(f"\n[3] Verifying data in MongoDB...")
    try:
        raw_count = db['raw_dataset'].count_documents({})
        processed_count = db['processed_dataset'].count_documents({})
        
        print(f"   ✓ Raw dataset: {raw_count} records")
        print(f"   ✓ Processed dataset: {processed_count} records")
        
        if raw_count > 0:
            print("\n✅ Data loading completed successfully!")
            print("You can now run the Streamlit app and both admin and customer dashboards should work.")
            return True
        else:
            print("\n❌ No data found in MongoDB collections")
            return False
            
    except Exception as e:
        print(f"   ❌ Error verifying data: {e}")
        return False

def main():
    """Main function."""
    success = load_data_to_mongodb()
    
    if success:
        print("\n" + "="*70)
        print("DATA LOADING COMPLETE")
        print("="*70)
        print("\nNext steps:")
        print("1. Run: streamlit run app.py")
        print("2. Login as admin (use secret code: COSM2025ADMIN)")
        print("3. Check the admin dashboard - products should now be visible")
        print("4. Login as customer to verify customer dashboard works")
        print("="*70)
    else:
        print("\n" + "="*70)
        print("DATA LOADING FAILED")
        print("="*70)
        print("\nTroubleshooting:")
        print("1. Ensure MongoDB is running: mongod")
        print("2. Generate dataset first: python data_generation/data.py")
        print("3. Check file permissions and paths")
        print("="*70)
        sys.exit(1)

if __name__ == "__main__":
    main()
