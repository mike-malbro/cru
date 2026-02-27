# Environment Setup

## Required Environment Variables

Create a `.env` file in the project root with:

```
OPENAI_API_KEY=your_openai_api_key_here
```

## Getting an OpenAI API Key

1. Go to https://platform.openai.com/api-keys
2. Create a new API key
3. Add it to your `.env` file

## Usage

The GPT content generator will automatically load the API key from `.env`.

If no API key is found, the generator will run in dry-run mode with placeholder content.

