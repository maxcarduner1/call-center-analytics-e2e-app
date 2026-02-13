# Databricks notebook source
# MAGIC %md
# MAGIC # 📞 Call Center Telephonic Outreach - Demo Data Setup
# MAGIC
# MAGIC ## Data Sources Created:
# MAGIC 1. **Historical Telephonic Outreach** - Past call attempts and outcomes

# COMMAND ----------

# MAGIC %md
# MAGIC ## Setup: Create Catalog and Schema

# COMMAND ----------

# MAGIC %run ../env

# COMMAND ----------

# DBTITLE 1,Untitled
# configure env file to set appropriate catalog/schema

# COMMAND ----------

# MAGIC %md
# MAGIC ## Import Libraries and Define Helper Functions

# COMMAND ----------

from pyspark.sql import functions as F
from pyspark.sql.types import *
import random
from datetime import datetime, timedelta
import uuid

# Set seed for reproducibility
random.seed(42)

# Helper function to generate random dates
def random_date(start_date, end_date):
    delta = end_date - start_date
    random_days = random.randint(0, delta.days)
    return start_date + timedelta(days=random_days)

# Generate member IDs
NUM_MEMBERS = 10000
member_ids = [f"MBR{str(i).zfill(8)}" for i in range(1, NUM_MEMBERS + 1)]

print(f"✅ Will generate data for {NUM_MEMBERS} members")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. Identified Member Data (18 months)
# MAGIC Core member demographic and enrollment information

# COMMAND ----------

# Member demographic data
first_names = ["James", "Mary", "John", "Patricia", "Robert", "Jennifer", "Michael", "Linda", "William", "Elizabeth",
               "David", "Barbara", "Richard", "Susan", "Joseph", "Jessica", "Thomas", "Sarah", "Charles", "Karen",
               "Maria", "Jose", "Juan", "Ana", "Luis", "Rosa", "Carlos", "Carmen", "Miguel", "Laura"]

last_names = ["Smith", "Johnson", "Williams", "Brown", "Jones", "Garcia", "Miller", "Davis", "Rodriguez", "Martinez",
              "Hernandez", "Lopez", "Gonzalez", "Wilson", "Anderson", "Thomas", "Taylor", "Moore", "Jackson", "Martin"]

states = ["CA", "TX", "FL", "NY", "PA", "IL", "OH", "GA", "NC", "MI", "NJ", "VA", "WA", "AZ", "MA"]

# Urban/Rural classification
urban_rural = ["Urban", "Suburban", "Rural"]

# Insurance types
insurance_types = ["Medicare", "Medicaid", "Dual Eligible", "Commercial", "Exchange"]

# Generate member data
member_data = []
end_date = datetime(2025, 5, 31)
start_date_18m = end_date - timedelta(days=548)  # ~18 months

for member_id in member_ids:
    age = random.choices(
        range(18, 95),
        weights=[1 if a < 30 else 2 if a < 50 else 4 if a < 65 else 6 if a < 75 else 4 if a < 85 else 2 for a in range(18, 95)]
    )[0]
    
    member_data.append({
        "member_id": member_id,
        "first_name": random.choice(first_names),
        "last_name": random.choice(last_names),
        "date_of_birth": (datetime.now() - timedelta(days=age*365 + random.randint(0, 364))).strftime("%Y-%m-%d"),
        "age": age,
        "gender": random.choices(["M", "F", "U"], weights=[48, 50, 2])[0],
        "state": random.choice(states),
        "zip_code": str(random.randint(10000, 99999)),
        "urban_rural": random.choices(urban_rural, weights=[50, 35, 15])[0],
        "insurance_type": random.choices(insurance_types, weights=[30, 25, 15, 20, 10])[0],
        "enrollment_date": random_date(start_date_18m, end_date).strftime("%Y-%m-%d"),
        "pcp_assigned": random.choices([True, False], weights=[75, 25])[0],
        "chronic_condition_count": random.choices([0, 1, 2, 3, 4, 5], weights=[15, 25, 25, 20, 10, 5])[0],
        "risk_score": round(random.uniform(0.5, 4.5), 2),
        "preferred_language": random.choices(
            ["English", "Spanish", "Chinese", "Vietnamese", "Korean", "Other"],
            weights=[70, 15, 5, 3, 2, 5]
        )[0],
        "has_email": random.choices([True, False], weights=[65, 35])[0],
        "has_mobile": random.choices([True, False], weights=[80, 20])[0],
        "has_landline": random.choices([True, False], weights=[45, 55])[0],
        "mail_opt_in": random.choices([True, False], weights=[70, 30])[0],
        "sms_opt_in": random.choices([True, False], weights=[55, 45])[0],
        "email_opt_in": random.choices([True, False], weights=[50, 50])[0]
    })

# Create DataFrame and save as Delta table
member_df = spark.createDataFrame(member_data)
member_df.write.mode("overwrite").saveAsTable(f"{CATALOG}.{SCHEMA}.identified_member_data")

print(f"✅ Created identified_member_data table with {member_df.count()} records")
display(member_df.limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. Historical Telephonic Outreach Data
# MAGIC Past 18 months of call attempts and outcomes

# COMMAND ----------

# Call outcomes with realistic distributions
call_outcomes = [
    "Connected - Completed",
    "Connected - Callback Requested", 
    "Connected - Refused",
    "Voicemail Left",
    "No Answer",
    "Busy Signal",
    "Wrong Number",
    "Disconnected Number",
    "Do Not Call"
]

# Call purposes
call_purposes = [
    "Annual Wellness Visit Scheduling",
    "Care Gap Closure",
    "Medication Adherence",
    "Post-Discharge Follow-up",
    "Chronic Care Management",
    "Health Risk Assessment",
    "Benefits Education",
    "Transportation Assistance",
    "Social Services Referral"
]

# Generate call history
call_data = []
call_id = 1

for member_id in member_ids:
    # Each member has 0-15 historical calls
    num_calls = random.choices(range(0, 16), weights=[10, 15, 15, 12, 10, 8, 7, 6, 5, 4, 3, 2, 1, 1, 0.5, 0.5])[0]
    
    for _ in range(num_calls):
        call_date = random_date(start_date_18m, end_date)
        call_time_hour = random.choices(range(8, 20), weights=[5, 10, 12, 10, 8, 6, 5, 8, 12, 10, 8, 6])[0]
        
        outcome = random.choices(
            call_outcomes,
            weights=[15, 8, 5, 25, 30, 5, 4, 5, 3]
        )[0]
        
        # Call duration based on outcome
        if "Connected" in outcome:
            duration_seconds = random.randint(120, 900)
        elif outcome == "Voicemail Left":
            duration_seconds = random.randint(30, 90)
        else:
            duration_seconds = random.randint(5, 30)
        
        call_data.append({
            "call_id": f"CALL{str(call_id).zfill(10)}",
            "member_id": member_id,
            "call_date": call_date.strftime("%Y-%m-%d"),
            "call_time": f"{call_time_hour:02d}:{random.randint(0,59):02d}:00",
            "call_day_of_week": call_date.strftime("%A"),
            "call_purpose": random.choice(call_purposes),
            "call_outcome": outcome,
            "call_duration_seconds": duration_seconds,
            "call_attempts_same_day": random.choices([1, 2, 3], weights=[70, 25, 5])[0],
            "agent_id": f"AGT{random.randint(100, 500)}",
            "phone_type_called": random.choices(["Mobile", "Landline"], weights=[65, 35])[0],
            "callback_scheduled": outcome == "Connected - Callback Requested",
            "notes": None
        })
        call_id += 1



# COMMAND ----------

# Define explicit schema to handle None values
from pyspark.sql.types import StructType, StructField, StringType, IntegerType, BooleanType

call_schema = StructType([
    StructField("call_id", StringType(), False),
    StructField("member_id", StringType(), False),
    StructField("call_date", StringType(), False),
    StructField("call_time", StringType(), False),
    StructField("call_day_of_week", StringType(), False),
    StructField("call_purpose", StringType(), False),
    StructField("call_outcome", StringType(), False),
    StructField("call_duration_seconds", IntegerType(), False),
    StructField("call_attempts_same_day", IntegerType(), False),
    StructField("agent_id", StringType(), False),
    StructField("phone_type_called", StringType(), False),
    StructField("callback_scheduled", BooleanType(), False),
    StructField("notes", StringType(), True)
])

call_df = spark.createDataFrame(call_data, schema=call_schema)
call_df.write.mode("overwrite").saveAsTable(f"{CATALOG}.{SCHEMA}.historical_telephonic_outreach")

print(f"✅ Created historical_telephonic_outreach table with {call_df.count()} records")
display(call_df.limit(10))

# COMMAND ----------

# MAGIC %md
# MAGIC ## Summary: Tables Created
# MAGIC
# MAGIC | Table Name | Description | Record Count |
# MAGIC |------------|-------------|--------------|
# MAGIC | `identified_member_data` | Core member demographics and enrollment | 10,000 |
# MAGIC | `historical_telephonic_outreach` | 18 months of call history | ~50,000 |
