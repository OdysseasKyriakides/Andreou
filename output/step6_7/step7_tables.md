# Step 7 - time and cost

Both LLMs run locally with Ollama (AMD RX 9070 XT, 16 GB), so the money cost is $0; cost is measured in tokens. LLM seconds exclude the time to load the model into the GPU (reported apart).

### LLM time to write the code, all attempts (s)

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 18.2 | 15.1 |
| **ML** | 48.1 | 66.9 |

### Input tokens

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 729 | 691 |
| **ML** | 7,616 | 8,017 |

### Output tokens

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 1,564 | 715 |
| **ML** | 4,462 | 3,192 |

### Total tokens

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 2,293 | 1,406 |
| **ML** | 12,078 | 11,209 |

### Output speed (tokens/s)

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 85.7 | 47.4 |
| **ML** | 92.8 | 47.7 |

### Retries

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0 | 0 |
| **ML** | 2 | 3 |

### Run time of the generated code (s)

| Method \ LLM | Gemma | Qwen |
|---|---|---|
| **Statistical** | 0.059 | 0.040 |
| **ML** | 0.080 | - |

### All LLM calls by step (from output/llm_usage.csv)

| step_group         | provider   |   calls |   seconds |   mean_s |   load_s |   input_tokens |   output_tokens |
|:-------------------|:-----------|--------:|----------:|---------:|---------:|---------------:|----------------:|
| Step 3 questions   | Gemma      |       5 |      20.7 |      4.1 |     38.8 |           2896 |             985 |
| Step 3 questions   | Qwen       |       5 |      27.2 |      5.4 |     36.9 |           2725 |             896 |
| Step 4 summaries   | Gemma      |       4 |      15.5 |      3.9 |     30.1 |           3954 |             543 |
| Step 4 summaries   | Qwen       |       4 |      17.7 |      4.4 |     29.4 |           3391 |             452 |
| Step 5 corrections | Gemma      |       4 |      66.3 |     16.6 |      7.7 |           8345 |            6026 |
| Step 5 corrections | Qwen       |       5 |      82   |     16.4 |      7.2 |           8708 |            3907 |

### Steps 3-4 per LLM (batch of 5 questions + 4 traces)

|   step | provider   |   items |   ok |   mean_s |   mean_in |   mean_out |
|-------:|:-----------|--------:|-----:|---------:|----------:|-----------:|
|      3 | Gemma      |       5 |    5 |      4.1 |     579.2 |      197   |
|      3 | Qwen       |       5 |    5 |      5.4 |     545   |      179.2 |
|      4 | Gemma      |       4 |    4 |      3.9 |     988.5 |      135.8 |
|      4 | Qwen       |       4 |    4 |      4.4 |     847.8 |      113   |
