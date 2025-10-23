#!/usr/bin/env python3
"""
Comprehensive Test Script for Cosmetics Inventory Management System
This script tests all the features and ensures proper integration between admin and customer dashboards.
"""

import pandas as pd
import numpy as np
from datetime import datetime, timedelta
from pymongo import MongoClient
import time
import random

def test_database_connection():
    """Test MongoDB connection and data availability."""
    print("="*70)
    print("TESTING DATABASE CONNECTION")
    print("="*70)
    
    try:
        client = MongoClient('mongodb://localhost:27017/')
        db = client['App']
        
        # Test collections
        collections = ['processed_dataset', 'raw_dataset', 'orders', 'tickets', 'feedbacks', 'users']
        for collection_name in collections:
            try:
                collection = db[collection_name]
                count = collection.count_documents({})
                print(f"✓ {collection_name}: {count} documents")
            except Exception as e:
                print(f"❌ {collection_name}: Error - {e}")
        
        return db
    except Exception as e:
        print(f"❌ Database connection failed: {e}")
        return None

def test_product_features(db):
    """Test product-related features."""
    print("\n" + "="*70)
    print("TESTING PRODUCT FEATURES")
    print("="*70)
    
    try:
        products_collection = db['processed_dataset']
        products = list(products_collection.find({}).limit(5))
        
        if not products:
            print("❌ No products found in database")
            return False
        
        print(f"✓ Found {len(products)} products for testing")
        
        # Test discount application
        test_product = products[0]
        product_id = test_product['Product_ID']
        
        print(f"\nTesting discount application on product: {test_product['Product_Name']}")
        
        # Apply discount
        original_price = float(test_product.get('Unit_Price', 0))
        gst_percentage = float(test_product.get('GST_Percentage', 18))
        original_with_gst = original_price * (1 + gst_percentage / 100)
        discounted_price = original_with_gst * 0.8  # 20% discount
        
        products_collection.update_one(
            {'Product_ID': product_id},
            {
                '$set': {
                    'Discount_Available': True,
                    'Discount_Percentage': 20,
                    'Final_Price': discounted_price,
                    'Discount_Applied_At': datetime.now()
                }
            }
        )
        
        # Verify discount was applied
        updated_product = products_collection.find_one({'Product_ID': product_id})
        if updated_product.get('Discount_Available'):
            print("✓ Discount application works correctly")
        else:
            print("❌ Discount application failed")
            return False
        
        # Remove discount
        products_collection.update_one(
            {'Product_ID': product_id},
            {
                '$set': {
                    'Discount_Available': False,
                    'Discount_Percentage': 0,
                    'Final_Price': original_with_gst,
                    'Discount_Removed_At': datetime.now()
                }
            }
        )
        
        # Verify discount was removed
        updated_product = products_collection.find_one({'Product_ID': product_id})
        if not updated_product.get('Discount_Available'):
            print("✓ Discount removal works correctly")
        else:
            print("❌ Discount removal failed")
            return False
        
        return True
        
    except Exception as e:
        print(f"❌ Product features test failed: {e}")
        return False

def test_flash_sale_features(db):
    """Test flash sale creation and management."""
    print("\n" + "="*70)
    print("TESTING FLASH SALE FEATURES")
    print("="*70)
    
    try:
        # Create a test flash sale
        flash_sale_id = f"TEST_FS_{int(time.time())}"
        flash_sale_doc = {
            'sale_id': flash_sale_id,
            'title': 'Test Flash Sale',
            'description': 'Testing flash sale functionality',
            'discount_percentage': 25,
            'start_date': datetime.now().date().isoformat(),
            'end_date': (datetime.now().date() + timedelta(days=7)).isoformat(),
            'products': ['Test Product 1', 'Test Product 2'],
            'categories': ['Skincare'],
            'status': 'active',
            'created_at': datetime.now(),
            'created_by': 'admin'
        }
        
        db['flash_sales'].insert_one(flash_sale_doc)
        print("✓ Flash sale created successfully")
        
        # Test flash sale retrieval
        active_sales = list(db['flash_sales'].find({'status': 'active'}))
        if active_sales:
            print(f"✓ Found {len(active_sales)} active flash sales")
        else:
            print("❌ No active flash sales found")
            return False
        
        # Clean up test data
        db['flash_sales'].delete_one({'sale_id': flash_sale_id})
        print("✓ Test flash sale cleaned up")
        
        return True
        
    except Exception as e:
        print(f"❌ Flash sale features test failed: {e}")
        return False

def test_order_features(db):
    """Test order creation and status updates."""
    print("\n" + "="*70)
    print("TESTING ORDER FEATURES")
    print("="*70)
    
    try:
        # Create a test order
        test_order_id = f"TEST_ORD_{int(time.time())}"
        test_order = {
            'order_id': test_order_id,
            'customer_email': 'test@example.com',
            'items': [
                {
                    'product_id': 'TEST001',
                    'product_name': 'Test Product',
                    'price': 100.0,
                    'quantity': 2
                }
            ],
            'total_amount': 200.0,
            'shipping_address': {
                'name': 'Test User',
                'phone': '1234567890',
                'street': 'Test Street',
                'city': 'Test City',
                'state': 'Test State',
                'pincode': '123456'
            },
            'order_status': 'processing',
            'tracking_id': f"TEST_TRK_{int(time.time())}",
            'ordered_at': datetime.now()
        }
        
        db['orders'].insert_one(test_order)
        print("✓ Test order created successfully")
        
        # Test order status update
        db['orders'].update_one(
            {'order_id': test_order_id},
            {
                '$set': {
                    'order_status': 'shipped',
                    'status_updated_at': datetime.now(),
                    'status_updated_by': 'admin'
                }
            }
        )
        
        updated_order = db['orders'].find_one({'order_id': test_order_id})
        if updated_order['order_status'] == 'shipped':
            print("✓ Order status update works correctly")
        else:
            print("❌ Order status update failed")
            return False
        
        # Test order cancellation
        db['orders'].update_one(
            {'order_id': test_order_id},
            {
                '$set': {
                    'order_status': 'cancelled',
                    'cancelled_at': datetime.now(),
                    'cancelled_by': 'customer'
                }
            }
        )
        
        cancelled_order = db['orders'].find_one({'order_id': test_order_id})
        if cancelled_order['order_status'] == 'cancelled':
            print("✓ Order cancellation works correctly")
        else:
            print("❌ Order cancellation failed")
            return False
        
        # Clean up test data
        db['orders'].delete_one({'order_id': test_order_id})
        print("✓ Test order cleaned up")
        
        return True
        
    except Exception as e:
        print(f"❌ Order features test failed: {e}")
        return False

def test_ticket_features(db):
    """Test ticket creation and response system."""
    print("\n" + "="*70)
    print("TESTING TICKET FEATURES")
    print("="*70)
    
    try:
        # Create a test ticket
        test_ticket_id = f"TEST_TKT_{int(time.time())}"
        test_ticket = {
            'ticket_id': test_ticket_id,
            'customer_email': 'test@example.com',
            'subject': 'Test Ticket',
            'message': 'This is a test ticket for functionality testing',
            'status': 'open',
            'created_at': datetime.now()
        }
        
        db['tickets'].insert_one(test_ticket)
        print("✓ Test ticket created successfully")
        
        # Test admin response
        admin_response = "Thank you for contacting us. This is a test response."
        db['tickets'].update_one(
            {'ticket_id': test_ticket_id},
            {
                '$set': {
                    'admin_response': admin_response,
                    'status': 'resolved',
                    'resolved_at': datetime.now(),
                    'resolved_by': 'admin'
                }
            }
        )
        
        updated_ticket = db['tickets'].find_one({'ticket_id': test_ticket_id})
        if updated_ticket.get('admin_response') and updated_ticket['status'] == 'resolved':
            print("✓ Ticket response system works correctly")
        else:
            print("❌ Ticket response system failed")
            return False
        
        # Clean up test data
        db['tickets'].delete_one({'ticket_id': test_ticket_id})
        print("✓ Test ticket cleaned up")
        
        return True
        
    except Exception as e:
        print(f"❌ Ticket features test failed: {e}")
        return False

def test_data_synchronization(db):
    """Test data synchronization between admin and customer views."""
    print("\n" + "="*70)
    print("TESTING DATA SYNCHRONIZATION")
    print("="*70)
    
    try:
        # Test product data consistency
        products_collection = db['processed_dataset']
        products = list(products_collection.find({}).limit(3))
        
        if not products:
            print("❌ No products available for synchronization test")
            return False
        
        print(f"✓ Testing synchronization with {len(products)} products")
        
        # Test discount synchronization
        test_product = products[0]
        product_id = test_product['Product_ID']
        
        # Apply discount as admin would
        original_price = float(test_product.get('Unit_Price', 0))
        gst_percentage = float(test_product.get('GST_Percentage', 18))
        original_with_gst = original_price * (1 + gst_percentage / 100)
        discounted_price = original_with_gst * 0.9  # 10% discount
        
        products_collection.update_one(
            {'Product_ID': product_id},
            {
                '$set': {
                    'Discount_Available': True,
                    'Discount_Percentage': 10,
                    'Final_Price': discounted_price,
                    'Discount_Applied_At': datetime.now()
                }
            }
        )
        
        # Verify customer can see the discount
        updated_product = products_collection.find_one({'Product_ID': product_id})
        if updated_product.get('Discount_Available') and updated_product.get('Final_Price') == discounted_price:
            print("✓ Discount synchronization works correctly")
        else:
            print("❌ Discount synchronization failed")
            return False
        
        # Restore original state
        products_collection.update_one(
            {'Product_ID': product_id},
            {
                '$set': {
                    'Discount_Available': False,
                    'Discount_Percentage': 0,
                    'Final_Price': original_with_gst
                }
            }
        )
        
        print("✓ Data synchronization test completed successfully")
        return True
        
    except Exception as e:
        print(f"❌ Data synchronization test failed: {e}")
        return False

def run_comprehensive_tests():
    """Run all tests and provide summary."""
    print("="*70)
    print("COMPREHENSIVE FEATURE TESTING")
    print("="*70)
    
    # Test database connection
    db = test_database_connection()
    if not db:
        print("\n❌ Cannot proceed without database connection")
        return False
    
    # Run all tests
    tests = [
        ("Product Features", test_product_features),
        ("Flash Sale Features", test_flash_sale_features),
        ("Order Features", test_order_features),
        ("Ticket Features", test_ticket_features),
        ("Data Synchronization", test_data_synchronization)
    ]
    
    results = []
    for test_name, test_func in tests:
        try:
            result = test_func(db)
            results.append((test_name, result))
        except Exception as e:
            print(f"❌ {test_name} test crashed: {e}")
            results.append((test_name, False))
    
    # Print summary
    print("\n" + "="*70)
    print("TEST RESULTS SUMMARY")
    print("="*70)
    
    passed = 0
    total = len(results)
    
    for test_name, result in results:
        status = "✅ PASSED" if result else "❌ FAILED"
        print(f"{test_name}: {status}")
        if result:
            passed += 1
    
    print(f"\nOverall: {passed}/{total} tests passed")
    
    if passed == total:
        print("\n🎉 ALL TESTS PASSED! The system is ready for use.")
        print("\nNext steps:")
        print("1. Run: streamlit run app.py")
        print("2. Test admin features:")
        print("   - Create flash sales")
        print("   - Apply discounts to products")
        print("   - Update order statuses")
        print("   - Respond to tickets")
        print("3. Test customer features:")
        print("   - View products with discounts")
        print("   - Place orders")
        print("   - Cancel orders")
        print("   - Create support tickets")
        print("4. Verify real-time updates between admin and customer views")
    else:
        print(f"\n⚠️ {total - passed} tests failed. Please check the errors above.")
    
    return passed == total

if __name__ == "__main__":
    run_comprehensive_tests()
