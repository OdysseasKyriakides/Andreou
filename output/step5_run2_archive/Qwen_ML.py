import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_squared_error
from datetime import timedelta

# Prepare the data for training the model
valid_events = events.dropna(subset=['timestamp', 'waiting_min'])
valid_events['hour'] = valid_events['timestamp'].dt.hour
valid_events['weekday'] = valid_events['timestamp'].dt.weekday
valid_events = pd.get_dummies(valid_events, columns=['activity', 'user'])

# Features and target
X = valid_events[['hour', 'weekday', 'cost'] + [col for col in valid_events.columns if 'activity_' in col or 'user_' in col]]
y = valid_events['waiting_min']

# Split the data
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)

# Train the model
model = RandomForestRegressor(random_state=42)
model.fit(X_train, y_train)

# Evaluate the model
y_pred = model.predict(X_test)
mse = mean_squared_error(y_test, y_pred)
print(f'Model Mean Squared Error: {mse}')

# Correct the timestamps
events['hour'] = events['timestamp'].dt.hour.fillna(0).astype(int)
events['weekday'] = events['timestamp'].dt.weekday.fillna(0).astype(int)
events = pd.get_dummies(events, columns=['activity', 'user'])

# Ensure all dummy columns are present in X_all
all_columns = X.columns
for col in all_columns:
    if col not in events.columns:
        events[col] = 0

# Reorder columns to match the order used during training
events = events[all_columns]

# Predict waiting times for all events
X_all = events[all_columns]
predicted_waiting = model.predict(X_all)

# Initialize new columns
events['is_error'] = False
events['timestamp_fixed'] = events['timestamp']

# Correct timestamps
for case in events['case'].unique():
    case_events = events[events['case'] == case].sort_values('position')
    valid_timestamps = case_events[case_events['timestamp'].notna()]['timestamp'].tolist()
    for i, row in case_events.iterrows():
        if pd.isna(row['timestamp']):
            events.at[row.name, 'is_error'] = True
            if valid_timestamps:
                last_valid_timestamp = valid_timestamps[-1]
                predicted_wait = predicted_waiting[i]
                new_timestamp = last_valid_timestamp + timedelta(minutes=predicted_wait)
                events.at[row.name, 'timestamp_fixed'] = new_timestamp
            else:
                # If no valid timestamp in the case, set to the first event's timestamp
                first_timestamp = case_events.iloc[0]['timestamp']
                events.at[row.name, 'timestamp_fixed'] = first_timestamp
        else:
            valid_timestamps.append(row['timestamp'])

# Summary
num_errors = events['is_error'].sum()
num_corrected_claims = events[events['is_error']].drop_duplicates(subset='case').shape[0]
num_missing = events[events['timestamp'].isna()]['is_error'].sum()
num_incomplete = events[events['timestamp_raw'].str.contains(r'^\d{4}-\d{2}-\d{2}T\d{2}$', na=False)]['is_error'].sum()
num_out_of_order = events[events['waiting_min'] < 0]['is_error'].sum()

answer = (
    f"Corrected {num_errors} events across {num_corrected_claims} claims. "
    f"Missing: {num_missing}, Incomplete: {num_incomplete}, Out of Order: {num_out_of_order}. "
    f"Used RandomForestRegressor with features: hour, weekday, cost, activity, user."
)

# Assign the result
fixed = events.copy()