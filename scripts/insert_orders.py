from pymongo import MongoClient

# Connect to MongoDB through mongos
client = MongoClient("mongodb://localhost:27017/")

# Access database and collection
db = client["ecommerce"]
orders = db["orders"]

# Sample orders
sample_orders = [
    {
        "region": "NA",
        "order_id": 1001,
        "customer": "John",
        "product": "Laptop",
        "quantity": 1
    },
    {
        "region": "NA",
        "order_id": 1002,
        "customer": "Mike",
        "product": "Mouse",
        "quantity": 2
    },
    {
        "region": "EU",
        "order_id": 2001,
        "customer": "David",
        "product": "Keyboard",
        "quantity": 1
    },
    {
        "region": "EU",
        "order_id": 2002,
        "customer": "Emma",
        "product": "Monitor",
        "quantity": 1
    },
    {
        "region": "APAC",
        "order_id": 3001,
        "customer": "Ali",
        "product": "Laptop",
        "quantity": 2
    },
    {
        "region": "APAC",
        "order_id": 3002,
        "customer": "Sara",
        "product": "Headphones",
        "quantity": 1
    }
]

# Insert orders
result = orders.insert_many(sample_orders)

print("Successfully inserted", len(result.inserted_ids), "orders!")

client.close()
