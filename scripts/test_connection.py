from pymongo import MongoClient

# Connect Python to MongoDB
client = MongoClient("mongodb://localhost:27017/")

# Test the connection
try:
    client.admin.command("ping")
    print("Successfully connected to MongoDB!")

except Exception as e:
    print("Connection failed:", e)

finally:
    client.close()
