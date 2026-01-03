# ⚠️ Mandatory Update: Google GenAI SDK

## What Changed?
The `google-generativeai` package has been deprecated by Google and is no longer supported. This application has been migrated to the new `google-genai` SDK.

## Actions Taken
1. **Dependencies**: Updated `requirements.txt` to replace `google-generativeai` with `google-genai`.
2. **Codebase**: Refactored `modules/llm.py` to use the new SDK:
   - Replaced `genai.GenerativeModel` with `genai.Client`.
   - Updated content generation and chat methods.
   - Updated tool/function calling configuration.

## Required One-Time Action
You need to install the new dependencies:
```bash
pip install -r requirements.txt
```
(I have already initiated this command for you in the terminal).

## Verification
After the installation completes, please restart the Streamlit app:
```bash
streamlit run app.py
```

## API Key
Your existing `GEMINI_API_KEY` configuration in the `.env` file works seamlessly with the new SDK. No changes are needed there.
