# Running the Web UI

## Quick Start

### 1. Install Dependencies (if you haven't already)

```bash
pip install -r requirements.txt
```

This installs Streamlit and other required packages.

### 2. Launch the Web UI

```bash
streamlit run app.py
```

The UI will automatically open in your browser at: `http://localhost:8501`

### 3. Use the Interface

1. **Enter your prompt** in the text box
   - Example: "Medieval fantasy sword with ornate handle"

2. **Adjust settings** in the sidebar (optional):
   - Model: Flash (fast) or Pro (high quality)
   - Aspect Ratio: 1:1, 16:9, etc.
   - White Background: On/Off

3. **Click "Generate Image"**
   - Wait 10-30 seconds
   - Image appears below with download button

4. **View history** of all generated images in the session

5. **Download** any image you like

## Features

### Text Input
- Large text area for detailed prompts
- Supports multi-line descriptions

### Settings Sidebar
- **Model Selection**: Choose between Fast and Pro models
- **Aspect Ratio**: 6 common ratios
- **White Background**: Toggle automatic white backgrounds
- **Tips**: Helpful hints for better prompts

### Image Display
- Shows all generated images in session
- Each image displays with:
  - Full image preview
  - Original prompt
  - Generation timestamp
  - File path where saved
  - Download button

### History
- Keeps all images from current session
- Newest images appear first
- Clear history button to start fresh

## Tips for Best Results

1. **Be Specific**: "Red apple with water droplets" beats "apple"

2. **Describe Style**: Add "photorealistic", "cartoon", "watercolor", etc.

3. **Wait Between Requests**: 3-5 seconds to avoid rate limits

4. **Use White Background**: Perfect for game assets and clean images

5. **Try Different Aspect Ratios**:
   - 1:1 for square icons
   - 16:9 for landscapes
   - 9:16 for portraits

## Handling Rate Limits

If you see a rate limit error:

1. **Wait 5-10 minutes** before trying again

2. **Check API status**:
   ```bash
   python check_api.py
   ```

3. **Read the guide**: See `RATE_LIMITS.md`

4. **Consider upgrading**: See `UPGRADE_GUIDE.md`

The UI will show helpful messages if you hit rate limits.

## Stopping the UI

Press `Ctrl+C` in the terminal where Streamlit is running.

## Troubleshooting

### UI won't start

```bash
# Reinstall dependencies
pip install -r requirements.txt

# Try running again
streamlit run app.py
```

### Import errors

Make sure you're in the project root directory:
```bash
cd /Users/vishnumano/NEW/Text2Gaussian
streamlit run app.py
```

### Rate limit errors

Wait 5-10 minutes and try again. The UI shows helpful error messages.

### Images not saving

Check that the `output/` directory exists:
```bash
ls -la output/
```

## Advanced Usage

### Change Port

```bash
streamlit run app.py --server.port 8080
```

### Run on Network

```bash
streamlit run app.py --server.address 0.0.0.0
```

Then access from other devices on your network.

### Dark Mode

Click the hamburger menu (☰) → Settings → Theme

## Comparison: CLI vs Web UI

### CLI (`generate.py`)
- ✅ Batch processing
- ✅ Scriptable
- ✅ Command-line automation
- ❌ No visual preview

### Web UI (`app.py`)
- ✅ Visual interface
- ✅ Instant image preview
- ✅ Easy downloads
- ✅ No command memorization
- ❌ One image at a time

**Recommendation**: Use Web UI for exploration and single images, CLI for batch processing.

## Screenshots

### Main Interface
- Clean, centered layout
- Large text input
- Settings in sidebar
- Generated images below

### Features
- Image history with all generations
- Download buttons for each image
- Timestamps and file paths
- Clear history option

---

**Have fun generating images!** 🎨

For help: Read `README.md` or `QUICKSTART.md`
