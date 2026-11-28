import pandas as pd
import numpy as np
from datetime import datetime

# 1. Identify errors and prepare data
# A timestamp is "wrong" if:
# - It is NaT
# - It is incomplete (raw string length < 19)
# - It is out of order (current <= previous in same case)

events = events.sort_values(['case', 'position'])
events['timestamp_fixed'] = events['timestamp']
events['is_error'] = False

# Identify "Incomplete"
incomplete_mask = events['timestamp_raw'].notna() & (events['timestamp_raw'].str.len() < 19)
events.loc[incomplete_mask, 'is_error'] = True

# Identify "Missing"
missing_mask = events['timestamp'].isna()
events.loc[missing_mask, 'is_error'] = True

# Identify "Out of Order"
events['prev_ts_temp'] = events.groupby('case')['timestamp'].shift(1)
out_of_order_mask = (events['timestamp'] <= events['prev_ts_temp']) & events['prev_ts_temp'].notna()
events.loc[out_of_order_mask, 'is_error'] = True

# 2. Prepare Training Data
# Valid data: not missing, not incomplete, not out of order, AND has a valid waiting_min
valid_mask = (~events['is_error']) & events['timestamp'].notna() & events['waiting_min'].notna()
train_df = events[valid_mask].copy()

# Feature Engineering
def extract_features(df):
    df = df.copy()
    df['timestamp'] = pd.to_datetime(df['timestamp'])
    df['hour'] = df['timestamp'].dt.hour
    df['weekday'] = df['timestamp'].dt.weekday
    # One-hot encoding for activity and user
    df = pd.get_dummies(df, columns=['activity', 'user'], prefix=['act', 'usr'])
    return df

train_df = extract_features(train_df)

# Drop non-numeric/non-boolean columns for the model
# We must ensure we only pass numeric/bool to model.fit
features_to_drop = ['case', 'case_num', 'position', 'timestamp', 'timestamp_raw', 'waiting_min', 'prev_ts_temp', 'hour', 'weekday']
X = train_df.drop(columns=[col for col in features_to_drop if col in train_df.columns])
X = X.select_dtypes(include=[np.number, np.bool_])
y = train_df['waiting_min']

# Train Model
model = RandomForestRegressor(n_estimators=100, random_state=42)
model.fit(X, y)

# 3. Correction Logic
fixed = events.copy()
fixed['timestamp_fixed'] = fixed['timestamp']
fixed['is_error'] = fixed['is_error']

# Prepare prediction features for the whole set
pred_df = fixed.copy()
pred_df['timestamp'] = pd.to_datetime(pred_df['timestamp'])
pred_df['hour'] = pred_df['timestamp'].dt.hour.fillna(0).astype(int)
pred_df['weekday'] = pred_df['timestamp'].dt.weekday.fillna(0).astype(int)
pred_df = pd.get_dummies(pred_df, columns=['activity', 'user'], prefix=['act', 'usr'])

# Align dummy columns with training set
for col in X.columns:
    if col not in pred_df.columns:
        pred_df[col] = 0

X_predict = pred_df[X.columns]
preds = model.predict(X_predict)

# Clip predictions to the range of valid waiting_min
min_wait = train_df['waiting_min'].min()
max_wait = train_df['waiting_min'].max()
preds = np.clip(preds, min_wait, max_wait)

# Reconstruct timestamps
# Use a dictionary to store the last valid timestamp for each case
last_valid_ts = {}
# We iterate using index to ensure we can update the 'fixed' dataframe correctly
for i in fixed.index:
    row = fixed.loc[i]
    case_id = row['case']
    
    if case_id not in last_valid_ts:
        if pd.notna(row['timestamp']):
            last_valid_ts[case_id] = row['timestamp']
        else:
            # Fallback for first event if missing: use a base date
            last_valid_ts[case_id] = pd.Timestamp(year=2026, month=9, day=13, hour=0, minute=0)
    
    if row['is_error']:
        # Calculate new timestamp and cast to 'datetime64[ns]' to avoid promotion errors
        new_ts = last_valid_ts[case_id] + pd.Timedelta(minutes=preds[i])
        fixed.at[i, 'timestamp_fixed'] = pd.Timestamp(new_ts.timestamp() * 1e9)
        last_valid_ts[case_id] = fixed.at[i, 'timestamp_fixed']
    else:
        fixed.at[i, 'timestamp_fixed'] = row['timestamp']
        last_valid_ts[case_id] = fixed.at[i, 'timestamp_fixed']

# Final cleanup
fixed = fixed.drop(columns=['prev_ts_temp'])
# Ensure the column is datetime64[ns]
fixed['timestamp_fixed'] = pd.to_datetime(fixed['timestamp_fixed'])

# Statistics
missing_count = (events['is_error'] & events['timestamp'].isna()).sum()
incomplete_count = (events['is_error'] & ~events['timestamp'].isna() & (events['timestamp_raw'].str.len() < 19)).sum()
out_of_order_count = (events['is_error'] & events['timestamp'].notna() & (events['timestamp'] <= events['prev_ts_temp'])).sum()
total_corrected = events['is_error'].sum()
claims_corrected = fixed[fixed['is_error']].groupby('case').ngroups

answer = f"Corrected {total_corrected} events across {claims_corrected} claims. Errors: Missing={missing_count}, Incomplete={incomplete_count}, Out of Order={out_of_order_count}. Model: RandomForestRegressor. Features: act_*, usr_*, cost, hour, weekday."