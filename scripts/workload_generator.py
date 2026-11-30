from pymongo import MongoClient
from datetime import datetime
import random
import threading
import time


successful_orders = 0
failed_orders = 0

stats_lock = threading.Lock()

# Connect to MongoDB through mongos
client = MongoClient("mongodb://localhost:27017/")

# Access database
db = client["ecommerce"]

# Access collections
orders = db["orders"]
inventory = db["inventory"]

print("Connected to MongoDB successfully!")
def reserve_stock(region, product, quantity):

    result = inventory.update_one(
        {
            "region": region,
            "product": product,
            "stock": {"$gte": quantity}
        },
        {
            "$inc": {"stock": -quantity}
        }
    )

    if result.modified_count == 1:
        return True
    else:
        return False


def process_order(region, product, quantity):

    global successful_orders, failed_orders

    stock_available = reserve_stock(region, product, quantity)

    if stock_available:

        order = {
            "region": region,
            "order_id": int(time.time() * 1000000) + random.randint(1, 999),
            "product": product,
            "quantity": quantity,
            "status": "Confirmed",
            "order_date": datetime.now()
        }

        orders.insert_one(order)

        with stats_lock:
            successful_orders += 1

        print(region, "-", product, "- Order Confirmed")

    else:

        with stats_lock:
            failed_orders += 1

        print(region, "-", product, "- Insufficient Stock")

# Sample orders from different regions
sample_orders = [
    ("NA", "Laptop", 2),
    ("NA", "Mouse", 3),
    ("EU", "Laptop", 1),
    ("EU", "Keyboard", 2),
    ("APAC", "Laptop", 2),
    ("APAC", "Headphones", 1),
    ("NA", "Laptop", 1),
    ("EU", "Laptop", 2),
    ("APAC", "Headphones", 3),
    ("NA", "Mouse", 2)
]

# Create and start threads
threads = []

for region, product, quantity in sample_orders:

    thread = threading.Thread(
        target=process_order,
        args=(region, product, quantity)
    )

    threads.append(thread)
    thread.start()

# Wait for all threads to finish
for thread in threads:
    thread.join()

print("\n========== WORKLOAD SUMMARY ==========")
print("Total Orders:", len(sample_orders))
print("Successful Orders:", successful_orders)
print("Failed Orders:", failed_orders)
print("======================================")

client.close()

print("\nAll orders have been processed!")
