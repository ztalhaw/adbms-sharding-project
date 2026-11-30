from pymongo import MongoClient
import threading

# Connect to MongoDB
client = MongoClient("mongodb://localhost:27017/")

db = client["ecommerce"]
inventory = db["inventory"]

print("Connected to MongoDB successfully!")

# Test product with only 5 units
inventory.update_one(
    {
        "region": "NA",
        "product": "Concurrency Test Item"
    },
    {
        "$set": {"stock": 5}
    },
    upsert=True
)

successful = 0
failed = 0

lock = threading.Lock()


def purchase_item():

    global successful, failed

    result = inventory.update_one(
        {
            "region": "NA",
            "product": "Concurrency Test Item",
            "stock": {"$gte": 1}
        },
        {
            "$inc": {"stock": -1}
        }
    )

    with lock:

        if result.modified_count == 1:
            successful += 1
            print("Purchase successful")

        else:
            failed += 1
            print("Purchase rejected - Out of stock")


# Create 10 customer threads
threads = []

for i in range(10):

    thread = threading.Thread(target=purchase_item)

    threads.append(thread)
    thread.start()


# Wait for all threads
for thread in threads:
    thread.join()


# Display results
print("\n========== CONCURRENCY TEST ==========")
print("Total Customers:", 10)
print("Successful Purchases:", successful)
print("Rejected Purchases:", failed)

# Check remaining stock
item = inventory.find_one({
    "region": "NA",
    "product": "Concurrency Test Item"
})

print("Remaining Stock:", item["stock"])
print("=====================================")

client.close()