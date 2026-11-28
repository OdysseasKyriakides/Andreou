import pandas as pd
import numpy as np
from datetime import timedelta

# Step 1: Compute typical waiting times between consecutive activities
valid_events = events.dropna(subset=['timestamp'])
valid_events['next_timestamp'] = valid_events.groupby('case')['timestamp'].shift(-1)
valid_events['waiting_time'] = valid_events['next_timestamp'] - valid_events['timestamp']
valid_events['activity_pair'] = valid_events['activity'] + '_' + valid_events['activity'].shift(-1)

# Compute median waiting times for each activity pair
median_waiting_times = valid_events.groupby('activity_pair')['waiting_time'].median().to_dict()

# Step 2: Detect and correct wrong timestamps
events['timestamp_fixed'] = events['timestamp']
events['is_error'] = False

for i, row in events.iterrows():
    if pd.isna(row['timestamp']):
        # Missing timestamp: interpolate from neighboring valid timestamps
        prev_event = events[(events['case'] == row['case']) & (events['position'] < row['position'])].tail(1)
        next_event = events[(events['case'] == row['case']) & (events['position'] > row['position'])].head(1)
        
        if not prev_event.empty and not next_event.empty:
            prev_timestamp = prev_event['timestamp'].iloc[0]
            next_timestamp = next_event['timestamp'].iloc[0]
            events.at[i, 'timestamp_fixed'] = prev_timestamp + (next_timestamp - prev_timestamp) / 2
            events.at[i, 'is_error'] = True
    elif row['timestamp_raw'].split('T')[1].count(':') == 1:
        # Incomplete timestamp: add missing minutes using median waiting time
        prev_activity = events[(events['case'] == row['case']) & (events['position'] < row['position'])].tail(1)['activity'].iloc[0]
        activity_pair = prev_activity + '_' + row['activity']
        
        if activity_pair in median_waiting_times:
            median_waiting_time = median_waiting_times[activity_pair]
            events.at[i, 'timestamp_fixed'] = row['timestamp'] + median_waiting_time
            events.at[i, 'is_error'] = True
    elif i > 0 and events.at[i, 'timestamp'] <= events.at[i-1, 'timestamp']:
        # Out of order timestamp: correct to be after the previous timestamp
        events.at[i, 'timestamp_fixed'] = events.at[i-1, 'timestamp'] + timedelta(minutes=1)
        events.at[i, 'is_error'] = True

# Step 3: Summary
fixed = events.copy()
num_errors = fixed['is_error'].sum()
num_claims = fixed['case_num'].nunique()
num_missing = fixed[fixed['timestamp'].isna()]['is_error'].sum()
num_incomplete = fixed[fixed['timestamp_raw'].str.split('T').str[1].str.count(':') == 1]['is_error'].sum()
num_out_of_order = fixed[fixed['timestamp'] <= fixed['timestamp'].shift(1)]['is_error'].sum()

answer = (
    f"Corrected {num_errors} events across {num_claims} claims. "
    f"Missing: {num_missing}, Incomplete: {num_incomplete}, Out of Order: {num_out_of_order}. "
    f"Used median waiting times for interpolation."
)