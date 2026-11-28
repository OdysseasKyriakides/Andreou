# Step 6 - error tables (rows: correction method, columns: LLM)

Real log: detection is compared with the 22 claims found by code in Step 1 (ground truth). Synthetic: the same generated code is run on 5 copies of the log with 20 injected errors each (known true timestamps), so the correction itself can be scored.

### Code ran (valid output)

_Did the generated code run and return the required output, within 3 retries?_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | yes | yes |
| **ML** | yes | no |

### Accuracy (real log)

_Claim-level detection vs the 22 Step 1 claims: (TP+TN)/100_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0.93 | 0.87 |
| **ML** | 0.93 | - |

### Precision (real log)

_Of the claims the code changed, share that are in the Step 1 list_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 1.00 | 1.00 |
| **ML** | 1.00 | - |

### Recall (real log)

_Of the 22 Step 1 claims, share the code found_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0.68 | 0.41 |
| **ML** | 0.68 | - |

### F1 (real log)

_Harmonic mean of precision and recall (real log)_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0.81 | 0.58 |
| **ML** | 0.81 | - |

### Claims in normative order after fix

_Correctness: share of the 100 claims whose corrected timestamps follow Register > Verify > Evaluate > Approve > Close_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 93% | 92% |
| **ML** | 93% | - |

### Accuracy (synthetic)

_Event-level detection, 5 synthetic logs with 20 known errors each_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0.99 | 0.97 |
| **ML** | 0.99 | - |

### Precision (synthetic)

_Event-level precision, synthetic logs_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 1.00 | 1.00 |
| **ML** | 1.00 | - |

### Recall (synthetic)

_Event-level recall, synthetic logs_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0.80 | 0.53 |
| **ML** | 0.80 | - |

### F1 (synthetic)

_Event-level F1, synthetic logs_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0.89 | 0.69 |
| **ML** | 0.89 | - |

### MAE of corrected timestamps (min)

_Mean absolute error between corrected and true timestamp (synthetic)_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 44 | 42 |
| **ML** | 2,160 | - |

### Median absolute error (min)

_Median of the same error: less sensitive to a few very wrong repairs_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 36 | 36 |
| **ML** | 40 | - |

### Repairs within 60 min of truth

_Share of corrected events that land within one hour of the true time_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 64% | 67% |
| **ML** | 60% | - |

### Order restored (synthetic)

_Share of altered claims whose order is normative after the fix_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 85% | 89% |
| **ML** | 81% | - |

### Hallucination rate

_Share of failed checks: code failed, timestamps left empty, timestamps changed without being flagged, numbers in the LLM's summary that do not match its own output_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0% | 12% |
| **ML** | 0% | 100% |

### Retries needed

_Times the code had to be sent back with the error message (max 3)_

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0 | 0 |
| **ML** | 2 | 3 |

### MAE per error type, synthetic (min)

A = missing, B = hour only, C = Approve shifted 15 min before Evaluate, D = Evaluate/Approve swapped

| LLM / method | A | B | C | D |
|---|---|---|---|---|
| **Gemma / ML** | 10,593 | 31 | 29 | 75 |
| **Qwen / ML** | - | - | - | - |
| **Gemma / Statistical** | 24 | 23 | 26 | 73 |
| **Qwen / Statistical** | 16 | 37 | 70 | 39 |

### Hallucination checks, raw counts

| LLM / method | ok | nat_left | silent_changes | syn_runs_failed | answer_numbers | answer_unverified |
|---|---|---|---|---|---|---|
| **Gemma / ML** | True | 0 | 0 | 0 | 2 | 0 |
| **Qwen / ML** | False | 0 | 0 | 0 | 0 | 0 |
| **Gemma / Statistical** | True | 0 | 0 | 0 | 2 | 0 |
| **Qwen / Statistical** | True | 1 | 0 | 0 | 1 | 0 |
