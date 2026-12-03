# Project Brief: Smart Food Wastage Management System (software prototype)

## About the developer
Beginner in Python and JavaScript, using Windows (16 GB RAM). Explain every step in simple language. Give exact commands for Windows PowerShell.

## Rules for the agent
1. Show a short plan first and wait for approval before writing code.
2. Do one small task at a time.
3. After each task, say how to run it and test it, and explain the code simply.
4. Never invent data. Label all simulated data as SIMULATED in files, database and UI.
5. Record the source of every real dataset in docs/DATA_SOURCES.md.
6. Commit to Git after each working task.

## Scope
No hardware yet. A Python simulator stands in for the ESP32 + load cell nodes and sends readings every 5 minutes (time can be accelerated).

Component A: shelf monitoring
- Store > aisle > shelf > product hierarchy
- API that receives readings: sensor_id, timestamp, weight_g
- Validation: missing, negative, duplicate, future timestamp
- Depletion rate and projected stock-out time (ignore restock intervals)
- Reorder suggestion when stock-out time is within supplier lead time (never auto-order)
- Spoilage-risk flag when depletion drops sharply below the expected sales rate
- Web dashboard

Component B: crop advisory
- Real secondary price data (Dambulla and Pettah vegetable prices)
- Scarcity score from price trend against seasonal baseline, 4 to 8 weeks ahead
- Natural-cycle filter (Maha / Yala, district), applied after the scarcity score
- Farmer matching: 2 to 3 ranked, non-mandatory suggestions with reasons
- Advisory web view and mock SMS text

Evaluation
- Unit tests for Component A using labelled simulated scenarios
- Backtest for Component B: use only past data at each date; report precision and recall against a simple seasonal baseline

## Stack
Python, FastAPI, SQLite, pandas, statsmodels, React (Vite), Git

## Folders
backend/  simulator/  frontend/  data/raw/  data/processed/  tests/  docs/  paper/
