# MarketPulse AI storytelling outline

How can an AI agent turn financial news into useful and reliable market sentiment analysis?

The main talk lasts 30 minutes, including 4 minutes for the interface and demo.
There are 24 topics across 30 physical main slides. Press Next to advance the builds on topics 10, 14, 16 and 17.
Eight appendix slides follow the conclusion and are outside the planned time.

## 1. MarketPulse AI

**Time:** 0:35 · **Physical slides:** 1

**Question:** What problem are we solving?

**Takeaway:** Make financial news easier to interpret and check.

**Transition:** First, where does the information come from?

## 2. Where Does Financial Information Come From?

**Time:** 0:50 · **Physical slides:** 1

**Question:** What kinds of evidence are available?

**Takeaway:** Different sources provide different kinds of evidence.

**Transition:** How can we collect them in one place?

## 3. How Do We Collect Financial Information?

**Time:** 0:55 · **Physical slides:** 1

**Question:** How can one system use news and disclosures?

**Takeaway:** GDELT supplies headlines. EDGAR supplies filing context.

**Transition:** Now that we have sources, what do we want to understand in a headline?

## 4. What Are We Trying to Understand?

**Time:** 1:00 · **Physical slides:** 1

**Question:** What should the system read from a headline?

**Takeaway:** The model labels the tone in selected financial news.

**Transition:** Which of the documents we collect can we actually use?

## 5. Can We Analyze Every Document?

**Time:** 1:15 · **Physical slides:** 1

**Question:** Which documents should reach the model?

**Takeaway:** Screen for company, time, duplicates and usable text.

**Transition:** We now have cleaner evidence. How can a machine understand its tone?

## 6. Can a Machine Read Financial Sentiment?

**Time:** 1:05 · **Physical slides:** 1

**Question:** Why use FinBERT?

**Takeaway:** Financial context can change the label.

**Transition:** Let us follow one real prediction from the project.

## 7. How Does FinBERT Make a Prediction?

**Time:** 1:35 · **Physical slides:** 1

**Question:** Where do the label, score and confidence come from?

**Takeaway:** The probabilities support three distinct outputs.

**Transition:** This works for a headline. What happens when the evidence is missing or already scored?

## 8. Is a Sentiment Classifier Enough?

**Time:** 0:55 · **Physical slides:** 1

**Question:** What work remains after classification?

**Takeaway:** The application must respond to the evidence it has.

**Transition:** Should we always run every step, or decide what is needed first?

## 9. Why Not Use a Fixed Pipeline?

**Time:** 1:00 · **Physical slides:** 1

**Question:** Can we skip work that has already been done?

**Takeaway:** Inspection lets the workflow choose a useful action.

**Transition:** LangGraph gives us a way to make those rules visible.

## 10. How Does the Workflow Decide?

**Time:** 1:30 · **Physical slides:** 2

**Question:** How does the system pick a next step?

**Takeaway:** LangGraph reads the state and follows preset rules.

**Transition:** Once we have sentiment results, how can we explain them to a user?

## 11. We Have Numbers. What Do They Mean?

**Time:** 0:55 · **Physical slides:** 1

**Question:** How do we explain the sentiment results?

**Takeaway:** Qwen3 writes a readable explanation from selected evidence.

**Transition:** Can we run this model on a laptop without paying for an API?

## 12. Why Run Qwen3 Locally?

**Time:** 1:05 · **Physical slides:** 1

**Question:** Why run Qwen3 through Ollama on the laptop?

**Takeaway:** A compact quantized model avoids paid inference.

**Transition:** If the model can write a report, what stops it from adding information?

## 13. What If Qwen3 Invents Information?

**Time:** 0:55 · **Physical slides:** 1

**Question:** What can go wrong when the model writes?

**Takeaway:** A fluent claim can go beyond the headline.

**Transition:** What can the application check before showing a report?

## 14. How Do We Check the Generated Report?

**Time:** 1:20 · **Physical slides:** 3

**Question:** What happens when a report fails a check?

**Takeaway:** The graph can accept, repair once, or record a failure.

**Transition:** These checks help when we have evidence. What if the news is hard to get?

## 15. What If We Cannot Find Enough News?

**Time:** 1:05 · **Physical slides:** 1

**Question:** What did we try when live coverage fell short?

**Takeaway:** A fixed dataset solves a reproducibility problem.

**Transition:** How do we set the period and keep that evidence separate from live news?

## 16. Can We Analyze News Without Live Requests?

**Time:** 1:15 · **Physical slides:** 2

**Question:** Can the same analysis run on a fixed past window?

**Takeaway:** Imported evidence supports a repeatable NVIDIA analysis.

**Transition:** Now we can follow one request through the full system.

## 17. How Does Everything Work Together?

**Time:** 1:45 · **Physical slides:** 3

**Question:** How do all the parts work on one request?

**Takeaway:** Follow a fixed NVIDIA window from the dashboard to evidence and the saved report.

**Transition:** The pieces fit together. The next question is what the tests show.

## 18. Does FinBERT Actually Work?

**Time:** 1:20 · **Physical slides:** 1

**Question:** How well did FinBERT match reference labels?

**Takeaway:** Accuracy was 76.5% on the selected 200 headlines.

**Transition:** That tests the classifier. Did the workflow itself choose the right routes?

## 19. Does the Workflow Adapt Correctly?

**Time:** 1:05 · **Physical slides:** 1

**Question:** Did the tested runs follow their expected paths?

**Takeaway:** All five tested routes matched.

**Transition:** A workflow can choose the right path and still receive a weak report draft. What did we see?

## 20. Can We Trust the Generated Reports?

**Time:** 1:25 · **Physical slides:** 1

**Question:** Does a valid draft always have supported claims?

**Takeaway:** Only one of five reports passed. Claim support is a separate check.

**Transition:** When a result has already passed and still matches, can we save time?

## 21. Why Reuse Previous Results?

**Time:** 1:00 · **Physical slides:** 1

**Question:** What changes when the same work can be reused?

**Takeaway:** Reuse avoids repeat inference on matching inputs.

**Transition:** Let us see how the user sees those results in the application.

## 22. From the Idea to the Application

**Time:** 0:45 · **Physical slides:** 1

**Question:** Where can a reader inspect the result?

**Takeaway:** The dashboard links sentiment, evidence, runs and reports.

**Transition:** Let us run the historical example and check the trace.

## 23. Can We See the Agent in Action?

**Time:** 3:15 · **Physical slides:** 1

**Question:** Can we reproduce a cached historical run?

**Takeaway:** The demo reuses 31 NVIDIA predictions and opens the saved report.

**Transition:** We have seen the agent choose what to do. How much autonomy does that really give it?

## 24. Is MarketPulse AI truly autonomous, or is it an adaptive workflow?

**Time:** 2:10 · **Physical slides:** 1

**Question:** How much can the workflow decide for itself?

**Takeaway:** It adapts within goals, actions and rules defined in advance.

**Transition:** End on the autonomy answer. Use the appendix if asked for details.
