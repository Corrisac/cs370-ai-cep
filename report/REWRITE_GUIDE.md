# Rewrite guide

Write each section in your own words, from your own understanding. Work in `CS370_CEP_Report_v2.docx`.

**How to do one section:** read it, close it, answer the questions below out loud, then write. Look back only to check numbers.

**Do not change:** numbers, table values, reference numbers like [7], rule names (R1, NeedEligible), figure and table numbers.

**Split so that everyone writes what they can defend:** Ali 1, 2, 3, 6, 12. Ameer 4, 5, 7. Aashir 8, 9, 10, 11. Do 13 and the abstract together at the end. Swap if you like.

| Section | The point it must make | Answer these in your own words |
|---|---|---|
| Abstract | Problem, what we compared, our design, main result, honest limit | What would you tell a friend in one minute? |
| 1 Introduction | AI can repeat old unfairness at large scale | What went wrong in the UK in 2020? What three questions do we answer? |
| 2 The Problem | The system is an agent in a hard environment; the data is biased, incomplete and unbalanced | Why is it partially observable? What is a proxy? Why can the same marks mean different ability? |
| 3 How We Tested | Generated data lets us know who is truly qualified; 20 datasets; final test on new data | What is the difference between "agrees with the past" and "correct"? Why did we need new datasets at the end? |
| 4 Four Approaches | How each works, what it did in our test, its use for admission and for scholarships | Can you do the forward-chaining example by hand? Why is a GA not a predictor? Why do ensembles help? |
| 5 Comparison | All four copied the bias; the usual accuracy misleads | Why is the most "accurate" model a bad choice here? |
| 6 Our Choice | Rules + GA + logistic regression + context seats, and why | Why are context seats needed? Why not the ensemble? What does the GA really add? |
| 7 Scholarships | Two funds with rules; missing income is a question | Why not learn from past awards? |
| 8 Ethics | Six issues in order; safeguards for seven principles | Why is unfair treatment first? Can you give one software and one organisational safeguard for each principle? |
| 9 Architecture | Six parts; sensitive data leaves the vault only three ways | Can you follow one applicant through the diagram? Who sees each case? |
| 10 Risks | What could go wrong, who owns it, what remains | Which risk worries you most after the safeguards? |
| 11 Accuracy and Ethics | What we gave up, what we gained, who paid | Who lost a seat, and how would you defend that to them? When would you use the plain formula? |
| 12 Real Records | Fair, but only slightly better than the grade alone | Why do the other models look better here? |
| 13 Limits and Conclusion | What we cannot claim; trial before use | What would you test next? |

**When you are done,** send me the Word file. I will check numbers, facts, references and unclear grammar, and I will not rewrite your style.

**Before you submit:** check the course's rule on AI tools, and right-click the contents page > Update Field.
