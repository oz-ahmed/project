# Schema Evolution - POS Data Pipeline

This document outlines the schema evolution through the medallion architecture layers, showing how data transforms from raw JSON to analytics-ready tables.

## Overview Flow

```mermaid
graph TD
    A[Raw JSON Data] --> B[Bronze Layer<br/>Minimal Processing]
    B --> C[Silver Layer<br/>Normalized & Cleaned]
    C --> D[Gold Layer<br/>Analytics Ready]
    
    B --> B1[Delta Table<br/>bronze/transactions]
    C --> C1[Delta Table<br/>silver/data]
    D --> D1[Delta Table<br/>gold/data]
    
    B1 --> UC1[Unity Catalog<br/>pos_catalog.pos_data.bronze_transactions]
    C1 --> UC2[Unity Catalog<br/>pos_catalog.pos_data.silver_data]
    D1 --> UC3[Unity Catalog<br/>pos_catalog.pos_data.gold_data]
```

## 1. Raw JSON to Bronze Layer

### Input Schema (Raw JSON)
```mermaid
erDiagram
    RAW_JSON {
        string op "CDC operation type"
        timestamp ts_ms "Timestamp"
        object before "Previous state"
        object after "Current state"
    }
    
    AFTER_OBJECT {
        string TransactionID
        string StoreID
        string WorkstationID
        string StartDateTimestamp
        string EndDateTimestamp
        string TenderDateTimestamp
        long TransactionNumber
        string OperatorID
        array LineItem
    }
    
    LINE_ITEM {
        long SequenceNumber
        object SalesItem
        object Discount
    }
    
    SALES_ITEM {
        long ItemID
        string POSItemID
        string ItemDescription
        double Quantity
        double Amount
        string DepartmentID
        string AssortmentID
    }
    
    DISCOUNT {
        string DiscountID
        double DiscountAmount
        string DiscountDescription
        string DiscountType
    }
    
    RAW_JSON ||--|| AFTER_OBJECT : contains
    AFTER_OBJECT ||--o{ LINE_ITEM : has
    LINE_ITEM ||--|| SALES_ITEM : contains
    LINE_ITEM ||--o| DISCOUNT : may_have
```

### Bronze Layer Transformation

```mermaid
flowchart LR
    A[Raw JSON File] --> B[Schema Inference]
    B --> C[Delta Write]
    C --> D[Bronze Delta Table]
    D --> E[Register in Unity Catalog]
    
    F[Preservation Rules] --> B
    F --> |Keep original structure| C
    F --> |Minimal transformation| C
    F --> |Add metadata columns| C
```

### Bronze Schema Output
```
bronze_transactions:
├── op: string (CDC operation)
├── ts_ms: long (timestamp)
├── before: struct (previous state)
├── after: struct
│   ├── TransactionID: string
│   ├── StoreID: string
│   ├── WorkstationID: string
│   ├── StartDateTimestamp: string
│   ├── EndDateTimestamp: string
│   ├── TenderDateTimestamp: string
│   ├── TransactionNumber: long
│   ├── OperatorID: string
│   └── LineItem: array<struct>
│       ├── SequenceNumber: long
│       ├── SalesItem: struct
│       │   ├── ItemID: long
│       │   ├── POSItemID: string
│       │   ├── ItemDescription: string
│       │   ├── Quantity: double
│       │   ├── Amount: double
│       │   ├── DepartmentID: string
│       │   └── AssortmentID: string
│       └── Discount: struct (nullable)
│           ├── DiscountID: string
│           ├── DiscountAmount: double
│           ├── DiscountDescription: string
│           └── DiscountType: string
├── _ingestion_timestamp: timestamp
└── _source_file: string
```

## 2. Bronze to Silver Layer

### Transformation Flow

```mermaid
flowchart TD
    A[Bronze Delta Table] --> B[Extract Transactions]
    A --> C[Explode LineItems]
    
    B --> D[Convert Timestamps]
    B --> E[Validate Data Types]
    B --> F[Deduplicate by TransactionID]
    
    C --> G[Flatten SalesItem]
    C --> H[Flatten Discount]
    C --> I[Handle Nulls]
    
    D --> J[Join Operations]
    E --> J
    F --> J
    G --> J
    H --> J
    I --> J
    
    J --> K[Add Layer Metadata]
    K --> L[Silver Delta Table]
    L --> M[Register in Unity Catalog]
```

### Schema Transformation Rules

```mermaid
graph LR
    A[Nested Structure] --> B[Flat Structure]
    C[String Timestamps] --> D[Timestamp Data Type]
    E[Arrays] --> F[Individual Rows]
    G[Null Handling] --> H[Explicit Null Values]
    
    subgraph "Data Quality"
        I[Validation Rules]
        J[Deduplication]
        K[Type Conversion]
    end
    
    B --> I
    D --> J
    F --> K
```

### Silver Schema Output
```
silver_data:
├── transaction_id: string (PK)
├── store_id: string
├── workstation_id: string
├── start_timestamp: timestamp
├── end_timestamp: timestamp
├── tender_timestamp: timestamp
├── transaction_number: long
├── operator_id: string
├── sequence_number: long
├── item_id: long
├── pos_item_id: string
├── item_description: string
├── quantity: double
├── amount: double
├── department_id: string
├── assortment_id: string
├── discount_id: string (nullable)
├── discount_amount: double (nullable)
├── discount_description: string (nullable)
├── discount_type: string (nullable)
└── layer: string (metadata)
```

## 3. Silver to Gold Layer

### Aggregation Flow

```mermaid
flowchart TD
    A[Silver Delta Table] --> B[Date Partitioning]
    B --> C[Store Aggregations]
    B --> D[Item Aggregations]
    B --> E[Time-based Aggregations]
    
    C --> F[Revenue Calculations]
    D --> G[Product Performance]
    E --> H[Trend Analysis]
    
    F --> I[Business Metrics]
    G --> I
    H --> I
    
    I --> J[Data Quality Checks]
    J --> K[Gold Delta Table]
    K --> L[Register in Unity Catalog]
```

### Gold Aggregation Logic

```mermaid
erDiagram
    SILVER_DATA {
        string transaction_id
        timestamp start_timestamp
        string store_id
        long item_id
        double amount
        double discount_amount
    }
    
    GOLD_ANALYTICS {
        date transaction_date
        string store_id
        long item_id
        string department_id
        long total_transactions
        double total_revenue
        double total_discount
        double net_revenue
        double avg_transaction_value
        long total_items_sold
        double discount_percentage
    }
    
    SILVER_DATA ||--o{ GOLD_ANALYTICS : aggregates_to
```

### Gold Schema Output
```
gold_analytics:
├── transaction_date: date (Partition Key)
├── store_id: string
├── item_id: long
├── department_id: string
├── total_transactions: long
├── total_revenue: double
├── total_discount: double
├── net_revenue: double (calculated)
├── avg_transaction_value: double (calculated)
├── total_items_sold: long
├── discount_percentage: double (calculated)
├── created_at: timestamp (metadata)
└── layer: string (metadata)
```

## Schema Evolution Capabilities

### Handling Schema Changes

```mermaid
sequenceDiagram
    participant Source as Data Source
    participant Bronze as Bronze Layer
    participant Silver as Silver Layer
    participant Gold as Gold Layer
    participant UC as Unity Catalog
    
    Source->>Bronze: New field added
    Bronze->>Bronze: Auto-detect schema change
    Bronze->>Silver: Schema evolution triggered
    Silver->>Silver: Handle new column gracefully
    Silver->>Gold: Propagate if needed
    Gold->>UC: Update table metadata
    UC->>UC: Version schema history
```