import pandas as pd
import numpy as np
from datetime import datetime, timedelta

np.random.seed(42)

num_rows = 250
warehouses = ['WH-North', 'WH-South', 'WH-East', 'WH-West', 'WH-Central']
products = ['Electronics', 'Home Decor', 'Industrial Tools', 'Office Supplies', 'Apparel']
shipping_modes = ['Standard', 'Express', 'Overnight']

start_date = datetime(2024, 1, 1)
order_dates = [start_date + timedelta(days=np.random.randint(0, 60)) for _ in range(num_rows)]

# Ship date is 1-3 days after order and delivery date is 1-10 days after shipping
ship_dates = [d + timedelta(days=np.random.randint(1, 4)) for d in order_dates]
delivery_dates = [d + timedelta(days=np.random.randint(1, 11)) for d in ship_dates]

data = {
    'Order_ID': [f'ORD-{1000+i}' for i in range(num_rows)],
    'Order_Date': [d.strftime('%Y-%m-%d') for d in order_dates],
    'Ship_Date': [d.strftime('%Y-%m-%d') for d in ship_dates], 
    'Delivery_Date': [d.strftime('%Y-%m-%d') for d in delivery_dates],
    'Warehouse_ID': np.random.choice(warehouses, num_rows),
    'Product_Category': np.random.choice(products, num_rows),
    'Shipping_Mode': np.random.choice(shipping_modes, num_rows),
    'Order_Quantity': np.random.randint(1, 50, num_rows),
    'Customer_Region': np.random.choice(['North America', 'Europe', 'Asia', 'LATAM'], num_rows)
}

df = pd.DataFrame(data)
df.to_csv('test_data_v4.csv', index=False)
print(f"Success! 'test_data_v4.csv' created with 'Delay_Days' column.")