# Project notes: EPL Data Assistant

Working log: what I tried, what failed, what I changed, and my scores.
I use it to fill in the README, my resume bullets and my interview stories.
Replace every TODO with my own result.

## 1. Data cleaning
- **Problem:** the Score column had a hidden control character between the two numbers, so goals could not be read (it displayed as "11", "21", "50").
- **Fix:** split it into Home_Goals and Away_Goals, added a Result column (H/D/A), and converted dates to YYYY-MM-DD.
- **Checks:** 1,900 rows, 380 matches per season, every team plays 38 games a season, no duplicates. Attendance is missing for the COVID seasons (real, not an error).
- **Lesson:** check the data before blaming the AI.

## 2. Text-to-SQL assistant
- **First run:** TODO questions asked, which ones were wrong, and why.
- **Fixes I made:** column notes (what each column means and exact team names), a rule for ties (no LIMIT 1 on "highest" questions), SQL cleaning, and safety checks (read-only database, single SELECT, blocked words, row limit, one retry).
- **Evaluation (10 questions):** first run TODO/10, after fixes TODO/10.

| Question | What went wrong | Fix |
|---|---|---|
| TODO | TODO | TODO |

## 3. RAG (retrieval-augmented generation)
- **Course notes (5 ideas):**
  1. Embedding: TODO in my own words
  2. Chunking: TODO
  3. Top-k retrieval: TODO
  4. RAG prompt: TODO
  5. Citations: TODO
- **Design choices:** reports are generated from my own data, split into chunks of about 60 words with one sentence of overlap, embedded by Chroma, and filtered by team and season.
- **Evaluation (10 questions):** without filters TODO/10 found the right report and TODO/10 fully correct; with filters TODO/10 and TODO/10.
- **Top 3 failures and my fixes:** TODO
- **Limitation:** RAG cannot count or rank across many reports, so SQL handles those.

## 4. ML refresh
- **Regression (goals from expected goals):** R2 TODO, error TODO goals.
- **Classification (home win from pre-match odds):** baseline TODO, logistic regression TODO, random forest TODO, ROC-AUC TODO, cross-validation spread TODO.
- **In my own words:**
  - Precision: TODO
  - Recall: TODO
  - F1: TODO
  - ROC-AUC: TODO
  - Cross-validation: TODO
- **Lessons:** always compare with a baseline; F1 alone can look good for a useless model; split by time so the model never learns from the future; xG is only known after a match.

## 5. Agent (LangGraph) and tracing (Langfuse)
- **Course notes (5 ideas):** TODO
- **Design:** two tools (SQL and report search), a loop between the model and the tools, and a loop limit.
- **Evaluation (12 questions):** first run TODO/12, after fixes TODO/12.
- **What the traces showed me (top 3):** TODO

## 6. Deployment and Docker
- **Live app link:** TODO
- **Problems and fixes:** TODO
- **Docker commands I used:** TODO

## 7. Interview stories (situation, what I did, result)
1. **Messy data:** hidden character in the score column. TODO
2. **Testing found a bug:** "highest scoring match" returned only one of six tied matches. TODO
3. **Retrieval fix:** the search mixed up seasons until I added filters. TODO
4. **Metrics:** the "always home win" baseline had almost the same F1 as my model, so I used ROC-AUC. TODO

## 8. Daily log
| Date | What I did | Next |
|---|---|---|
| TODO | TODO | TODO |