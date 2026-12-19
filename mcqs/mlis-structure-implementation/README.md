# Laboratory Information Systems: Structure and Implementation

**Subject:** Laboratory Information Systems and Informatics
**Chapter ID:** `mlis-structure-implementation`
**Starter questions in this folder:** 5
**App path:** Exam Centre → Downloaded MCQ packs → Sync now

This folder is this chapter's own MCQ pack. The app downloads it from GitHub
once and stores it on the phone, so it keeps working offline.

বাংলা: নিচের প্রম্পটটি কপি করে ChatGPT, Gemini, Claude বা যেকোনো AI-তে দিন।
প্রশ্নসংখ্যা বদলাতে চাইলে শুধু `[NUMBER]` বদলান। পাওয়া JSON-এর `questions`
অ্যারে এই ফোল্ডারের `questions.json`-এ বসিয়ে push করুন।

## Add questions with any AI

Copy the prompt below into any AI. It already contains this chapter's name and
ID — change only `[NUMBER]` if you want more or fewer questions.

```text
You are an expert BMLT (Bachelor of Medical Laboratory Technology) teacher.
Write [NUMBER] single-best-answer MCQs for this chapter.

Chapter: Laboratory Information Systems: Structure and Implementation
Subject: Laboratory Information Systems and Informatics
chapter_id: mlis-structure-implementation

Rules:
1. Four options per question, exactly one correct answer.
2. Cover the chapter's core theory, laboratory procedure, reference values,
   clinical significance and common errors.
3. Keep every question medically accurate, unambiguous and at BMLT level.
4. Explanation: 1-2 sentences.
5. difficulty must be "easy", "medium" or "hard".
6. Do not use markdown, comments or trailing commas.
7. Give every question a unique id starting with "ai-".

Return ONLY a valid JSON object in exactly this shape:

{
  "schema": 1,
  "chapter_id": "mlis-structure-implementation",
  "title": "Laboratory Information Systems: Structure and Implementation",
  "questions": [
    {
      "id": "ai-01",
      "stem": "Question text?",
      "options": ["Option A", "Option B", "Option C", "Option D"],
      "correct_index": 0,
      "explanation": "Why this answer is correct.",
      "difficulty": "medium",
      "marks": 1
    }
  ]
}
```

## Put the result in this folder

1. Open `questions.json` in this folder.
2. Paste the AI's `questions` array inside the existing file (keep
   `chapter_id` and `title`).
3. Commit and push to the `main` branch.
4. In the app: **Exam Centre → Downloaded MCQ packs → Sync now**.

The starter questions in this folder are copies of the app's bundled bank.
The app skips exact duplicates, so only your new questions appear in the
downloaded pack.
