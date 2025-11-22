# Understanding Rate Limits

## What Are Rate Limits?

Rate limits are restrictions on how many API requests you can make in a given time period. The Gemini API has these limits to prevent abuse and ensure fair usage.

## Common Rate Limit Scenarios

### Error Message
```
Rate limit exceeded. Please try again later.
```

### Why This Happens

1. **Free Tier Limits**: If you're using a free API key, you have:
   - Limited requests per minute (RPM)
   - Limited requests per day (RPD)
   - The exact limits depend on your API tier

2. **Too Many Requests**: Making multiple requests quickly can trigger rate limits

3. **Shared Quota**: If the API key is used in multiple places simultaneously

## Solutions

### 1. Wait It Out (Recommended)

Rate limits typically reset after:
- **60 seconds** for per-minute limits
- **24 hours** for daily limits

**What to do:**
```bash
# Wait 5-10 minutes, then try again
python generate.py "Red apple"
```

### 2. Check Your API Key Status

```bash
python check_api.py
```

This will tell you if your API key is valid and if you're currently rate limited.

### 3. Use Batch Mode with Delays

Our batch mode automatically adds delays between requests:

```bash
python generate.py --batch examples/prompts.txt
```

- Waits 3 seconds between each request
- Helps avoid hitting rate limits
- Better for generating multiple images

### 4. Reduce Request Frequency

If doing manual requests:
- Wait at least 3-5 seconds between requests
- Don't run multiple instances simultaneously
- Be patient with free tier limits

### 5. Upgrade Your API Tier

Visit: https://aistudio.google.com/app/apikey

Options:
- **Free tier**: Basic limits
- **Paid tier**: Higher limits
- Check current quota and usage

## Checking Your Quota

1. Visit: https://aistudio.google.com/app/apikey
2. Select your API key
3. View quota and usage statistics

## Our Built-in Rate Limit Handling

The code includes automatic handling:

- **5 retry attempts** with exponential backoff
- **60+ second waits** when rate limited
- **3 second delays** between batch requests
- **Helpful error messages** with tips

## Tips to Avoid Rate Limits

1. **Don't spam requests**: Wait between attempts
2. **Use batch mode**: It has built-in delays
3. **Check API status first**: Run `python check_api.py`
4. **Be patient**: Free tiers have generous but finite limits
5. **Monitor usage**: Check your quota regularly

## Current Configuration

Our settings in `config/settings.py`:

```python
DEFAULT_TIMEOUT = 120      # 2 minutes per request
MAX_RETRIES = 5            # 5 retry attempts
RETRY_DELAY = 5            # 5 second initial delay
BATCH_DELAY = 3            # 3 seconds between batch requests
RATE_LIMIT_BACKOFF = 60    # 60 seconds when rate limited
```

## Still Having Issues?

1. **Check API key validity**:
   ```bash
   python check_api.py
   ```

2. **Wait longer**: Sometimes you need to wait 10-15 minutes

3. **Verify your tier**: Check https://aistudio.google.com/app/apikey

4. **Try a single request**: Test with one simple prompt
   ```bash
   python generate.py "simple test"
   ```

5. **Check Google's status**: https://status.cloud.google.com/

## References

- [Gemini API Rate Limits](https://ai.google.dev/gemini-api/docs/rate-limits)
- [API Key Management](https://aistudio.google.com/app/apikey)
- [Gemini API Documentation](https://ai.google.dev/gemini-api/docs)
