# Multi-Region Global E-Commerce Inventory & Order Routing Engine

## 1. Introduction

The growth of global e-commerce has increased the need for systems that can manage orders and inventory across multiple geographical regions. Traditional database systems may face performance and scalability challenges when handling large volumes of orders from different regions.

This project implements a multi-region e-commerce order management system using MongoDB Sharding. It simulates three geographical regions: North America (NA), Europe (EU), and Asia-Pacific (APAC).

The system uses MongoDB's sharding capabilities to distribute order data across three regional shards. Zone-based sharding is implemented to associate each region's data with its corresponding shard. A Python-based workload generator simulates concurrent customer orders, while inventory management ensures that orders are confirmed only when sufficient stock is available.

The project also evaluates query routing and performance using MongoDB's `explain("executionStats")` functionality.

## 2. Project Objectives

The main objectives of this project are:

1. Implement a MongoDB sharded cluster consisting of three regional shards.
2. Configure a compound shard key using `region` and `order_id`.
3. Implement zone-based sharding to organize regional order data.
4. Simulate e-commerce orders using a Python workload generator.
5. Implement inventory validation and stock deduction.
6. Handle concurrent purchase requests while preventing overselling.
7. Compare targeted queries with scatter-gather queries.
8. Analyze query execution using MongoDB execution statistics.
9. Evaluate how indexing affects query efficiency.

## 3. Technologies Used

The following technologies and tools were used to develop the project:

| Technology | Purpose |
|---|---|
| MongoDB 8.0 | NoSQL database management system |
| MongoDB Sharding | Distributes order data across multiple shards |
| MongoDB Replica Sets | Provides the replication structure for each shard |
| Mongos | Routes database queries to the appropriate shards |
| Config Server Replica Set | Stores cluster metadata and configuration |
| Docker | Runs MongoDB components in isolated containers |
| Docker Compose | Manages the MongoDB containers |
| Python | Implements the workload generator and concurrency tests |
| PyMongo | Connects Python applications to MongoDB |
| Ubuntu | Development operating system |
| VS Code | Code editing and project development |

## 4. System Architecture

The project uses a MongoDB sharded cluster architecture consisting of five Docker containers.

### 4.1 Main Components

**1. Config Server Replica Set**

The Config Server stores metadata about the sharded cluster, including shard information, chunk distribution, and zone configuration.

**2. Mongos Query Router**

Mongos acts as the entry point for database operations. Applications connect to Mongos, which determines which shard should receive a query.

**3. North America Shard (NA)**

This shard is configured as `naReplSet` and assigned the NA zone.

**4. Europe Shard (EU)**

This shard is configured as `euReplSet` and assigned the EU zone.

**5. Asia-Pacific Shard (APAC)**

This shard is configured as `apacReplSet` and assigned the APAC zone.

### 4.2 Architecture Overview

The architecture can be represented as follows:

```text
             Python Application
                     |
                     |
                  Mongos
                     |
          Config Server Replica Set
                     |
          -------------------------
          |           |           |
       NA Shard    EU Shard   APAC Shard
       naReplSet   euReplSet  apacReplSet
          |           |           |
          -------------------------
                     |
              Orders Collection
```

All five MongoDB containers run on the same physical machine using Docker. The three regional shards simulate geographical data distribution.

### 4.3 Database Structure

The project uses the `ecommerce` database, which contains two main collections:

**Orders Collection**

Stores customer order information, including:

- Region
- Order ID
- Product
- Quantity
- Order status
- Order date

This collection is sharded across the three regional shards.

**Inventory Collection**

Stores available product stock for each region. It contains:

- Region
- Product
- Stock quantity

The inventory collection is currently unsharded and is used for stock validation and deduction.


## 5. MongoDB Sharding Configuration

MongoDB Sharding was implemented to distribute the e-commerce order data across three regional shards.

### 5.1 Shard Registration

Three regional replica sets were registered with the MongoDB cluster through the Mongos router.

| Region | Replica Set Name | Docker Container |
|---|---|---|
| North America | naReplSet | shard-na |
| Europe | euReplSet | shard-eu |
| Asia-Pacific | apacReplSet | shard-apac |

The Config Server Replica Set was configured separately using the name `configReplSet`.

### 5.2 Database and Collection Creation

The database used in this project is named `ecommerce`.

Sharding was enabled on the database using:

```javascript
sh.enableSharding("ecommerce")
```

The `orders` collection was sharded using a compound shard key:

```javascript
sh.shardCollection(
    "ecommerce.orders",
    { region: 1, order_id: 1 }
)
```

The compound shard key consists of:

- `region`: Identifies the geographical region.
- `order_id`: Identifies an individual order within the region.

### 5.3 Zone-Based Sharding

MongoDB Zone Sharding was implemented to associate geographical regions with their respective shards.

The following zone tags were configured:

| Shard | Zone Tag |
|---|---|
| naReplSet | NA |
| euReplSet | EU |
| apacReplSet | APAC |

Zone ranges were defined for each region using `sh.addTagRange()`.

For example, the APAC range was configured as:

```javascript
sh.addTagRange(
    "ecommerce.orders",
    { region: "APAC", order_id: MinKey },
    { region: "APAC", order_id: MaxKey },
    "APAC"
)
```

Equivalent ranges were configured for NA and EU.

These ranges associate the regional shard-key values with their corresponding zones. MongoDB's balancer uses zone configuration when placing and migrating chunks.

### 5.4 Chunk Distribution

After configuring the zones and starting the balancer, the cluster reported the following chunk distribution:

| Shard | Number of Chunks |
|---|---:|
| NA | 5 |
| EU | 1 |
| APAC | 1 |
| **Total** | **7** |

The regional chunks were assigned to their corresponding shards. Additional chunks on NA cover shard-key ranges outside the three configured regional ranges.

The final distribution was verified using:

```javascript
sh.status()
```

The output confirmed the shard configuration, zone ranges, and chunk distribution.


## 6. Python Workload Generator

A Python-based workload generator was developed using the PyMongo library to simulate customer orders.

The application connects to MongoDB through the Mongos router using:

```python
client = MongoClient("mongodb://localhost:27017/")
```

It accesses the `orders` and `inventory` collections in the `ecommerce` database.

### 6.1 Order Simulation

The workload generator uses a predefined list of sample orders from the three geographical regions.

Each order contains:

- Region
- Product
- Requested quantity

Python threads are used to process multiple orders concurrently. Each order is handled independently.

When an order is processed, the application first checks whether sufficient inventory is available.

If sufficient stock exists:
1. The requested quantity is deducted from inventory.
2. An order document is created.
3. The order status is set to `Confirmed`.

If sufficient stock does not exist, the order is rejected.

### 6.2 Inventory Management

The inventory collection stores product availability for each region.

The following MongoDB update operation is used to validate and deduct stock:

```python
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
```

The `$gte` operator ensures that the available stock is greater than or equal to the requested quantity.

The `$inc` operator decreases the stock by the requested quantity.

The application checks `modified_count` to determine whether the stock reservation succeeded.

### 6.3 Concurrent Order Processing

Python's `threading` module is used to process multiple orders simultaneously.

Each order is assigned to a separate thread. The application waits for all threads to finish before displaying the final statistics.

A thread lock is used to protect the successful and failed order counters from simultaneous updates.

### 6.4 Workload Generator Results

During the initial workload test, the application processed 10 orders.

| Metric | Result |
|---|---:|
| Total Orders | 10 |
| Successful Orders | 10 |
| Failed Orders | 0 |

The test confirmed that the workload generator could successfully process concurrent order requests and update inventory.

### 6.5 Insufficient Stock Testing

An additional test was performed by requesting quantities greater than the available stock.

The test included:

- NA Laptop: 100 units requested.
- EU Keyboard: 2 units requested.
- APAC Laptop: 50 units requested.

The results were:

| Region | Product | Requested Quantity | Result |
|---|---|---:|---|
| NA | Laptop | 100 | Rejected |
| EU | Keyboard | 2 | Confirmed |
| APAC | Laptop | 50 | Rejected |

The application successfully rejected orders when sufficient inventory was unavailable.

This demonstrated that the stock validation condition was working correctly.

## 7. Concurrency Testing

A separate Python script named `concurrency_test.py` was developed to test how the inventory system handles simultaneous purchase requests.

### 7.1 Test Scenario

A test product named `Concurrency Test Item` was added to the inventory with an initial stock of 5 units.

Ten customer threads attempted to purchase one unit each at approximately the same time.

The MongoDB update operation used the following condition:

```python
{
    "region": "NA",
    "product": "Concurrency Test Item",
    "stock": {"$gte": 1}
}
```

The stock was decreased using:

```python
{"$inc": {"stock": -1}}
```

### 7.2 Test Results

| Metric | Result |
|---|---:|
| Initial Stock | 5 |
| Total Customers | 10 |
| Successful Purchases | 5 |
| Rejected Purchases | 5 |
| Remaining Stock | 0 |

The test demonstrated that only five purchases were successful, matching the initial available inventory.

The remaining five requests were rejected because no stock was available.

This demonstrates how MongoDB's atomic single-document updates can prevent overselling when multiple customers attempt to purchase the same product concurrently.

## 8. Query Performance Analysis

MongoDB's `explain("executionStats")` functionality was used to analyze query routing and execution.

Two types of queries were tested:

1. Targeted query using the shard key.
2. Scatter-gather query using a non-shard-key field.

### 8.1 Targeted Query

The following query searches for an order using both shard-key fields:

```javascript
db.orders.find({
    region: "EU",
    order_id: 2001
}).explain("executionStats")
```

The query returned:

| Metric | Result |
|---|---|
| Winning Plan | SINGLE_SHARD |
| Shard Contacted | euReplSet |
| Documents Returned | 1 |
| Documents Examined | 1 |
| Index Keys Examined | 1 |
| Execution Time | 4 ms |

The query was routed directly to the European shard because its shard-key values identified the relevant shard.

The execution plan used the compound index `region_1_order_id_1`.

### 8.2 Scatter-Gather Query

The following query searches for all orders containing the product Laptop:

```javascript
db.orders.find({
    product: "Laptop"
}).explain("executionStats")
```

Before creating a product index, the query produced:

| Metric | Result |
|---|---|
| Winning Plan | SHARD_MERGE |
| Shards Contacted | 3 |
| Documents Returned | 7 |
| Documents Examined | 17 |
| Index Keys Examined | 0 |
| Execution Time | 1 ms |
| Search Method | COLLSCAN |

The query contacted all three shards because the `product` field is not part of the shard key.

Each shard performed a collection scan to find matching documents.

### 8.3 Product Index Creation

An index was created on the product field:

```javascript
db.orders.createIndex({ product: 1 })
```

The same scatter-gather query was executed again.

The results were:

| Metric | Before Index | After Index |
|---|---:|---:|
| Winning Plan | SHARD_MERGE | SHARD_MERGE |
| Shards Contacted | 3 | 3 |
| Documents Returned | 7 | 7 |
| Documents Examined | 17 | 7 |
| Index Keys Examined | 0 | 7 |
| Execution Time | 1 ms | 5 ms |
| Search Method | COLLSCAN | IXSCAN |

### 8.4 Analysis

Creating the product index reduced the number of documents examined from 17 to 7, approximately a 58.8% reduction.

However, the query continued to contact all three shards because the product field is not part of the shard key.

This demonstrates the difference between indexing and sharding:

- **Indexing** improves how efficiently each shard searches its local data.
- **Sharding** determines how data is distributed and how queries are routed across shards.

The execution time increased from 1 ms to 5 ms in this small test. Therefore, the results demonstrate reduced document examination, not a measured improvement in overall execution time.

### 8.5 Targeted Query vs Scatter-Gather

The tests demonstrate two different routing behaviors:

| Feature | Targeted Query | Scatter-Gather Query |
|---|---|---|
| Query fields | Region and Order ID | Product |
| Shards contacted | 1 | 3 |
| Winning plan | SINGLE_SHARD | SHARD_MERGE |
| Documents examined | 1 | 17 before indexing |
| Search method | IXSCAN | COLLSCAN before indexing |

The targeted query accesses a specific shard, while the scatter-gather query searches across all three shards and combines the results.

## 9. Final Cluster Verification

After completing the implementation and testing, the MongoDB cluster was verified using `sh.status()`.

The final verification confirmed:

- Three registered regional shards: NA, EU, and APAC.
- Correct zone tags and regional zone ranges.
- Compound shard key `{ region: 1, order_id: 1 }`.
- Seven chunks distributed across the three shards.
- A total of 17 documents in the orders collection.
- Zero orphaned documents reported across the three regional shards.
- Three indexes in the orders collection.
- MongoDB balancer enabled with zero failed rounds in its last five attempts.

The final order distribution was:

| Shard | Orders |
|---|---:|
| NA | 6 |
| EU | 6 |
| APAC | 5 |
| **Total** | **17** |

## 10. Project Limitations

Although the project successfully demonstrates MongoDB sharding and concurrent inventory management, some limitations should be considered.

1. **Single Physical Machine:** All MongoDB containers run on one computer. The regional shards simulate geographical distribution but are not deployed in actual geographical locations.

2. **Single-Member Replica Sets:** Each replica set contains only one MongoDB member. Therefore, the implementation does not provide actual replication redundancy or automatic failover.

3. **Small Dataset:** The project uses a relatively small number of orders. Query performance results demonstrate routing and indexing behavior but are not sufficient for large-scale performance conclusions.

4. **Unsharded Inventory:** The inventory collection is not sharded. The main focus of regional sharding is the orders collection.

5. **Basic Order Processing:** The workload generator reserves inventory before inserting the order document. It does not implement a transaction or stock rollback if the order insertion fails.

## 11. Conclusion

The Multi-Region Global E-Commerce Inventory & Order Routing Engine was successfully implemented using MongoDB Sharding, Docker, Python, and PyMongo.

The project demonstrates how a sharded database can organize order data across multiple regional shards using a compound shard key and zone-based configuration.

A Python workload generator was developed to simulate concurrent customer orders and manage inventory. Stock validation and atomic updates successfully prevented overselling during the concurrency test.

Query execution analysis demonstrated the difference between targeted shard queries and scatter-gather queries. The product index also reduced the number of documents examined from 17 to 7, although the query continued to contact all three shards.

Overall, the project successfully demonstrates the fundamental concepts of distributed database management, regional data placement, concurrent inventory updates, query routing, and indexing using MongoDB.