# Mask Generation Plan

## Goal
Generate a binary mask for each image where:
- **Object pixels = WHITE (255)**
- **Background pixels = BLACK (0)**

## Use Cases
- 3D reconstruction (Text2Gaussian - the project name!)
- Segmentation for training
- Compositing in game engines
- Alpha matte generation
- Object isolation

## Implementation Approach

### Option 1: Simple Threshold (Recommended)
Since we're generating with white backgrounds:

```
For each pixel (R, G, B):
  if R > 240 AND G > 240 AND B > 240:
    mask_pixel = BLACK (0)    # Background
  else:
    mask_pixel = WHITE (255)  # Object
```

**Pros:**
- Fast, simple, no dependencies
- Works well with clean white backgrounds
- Predictable results

**Cons:**
- Might miss very light object parts
- Hard edges (no gradients)

### Option 2: Edge Detection + Morphology (Better Quality)
1. Detect edges using Canny or Sobel
2. Find largest contour (the main object)
3. Fill contour with white
4. Apply morphological operations to clean up
5. Background = black

**Pros:**
- More accurate object detection
- Handles complex shapes better
- Can smooth edges

**Cons:**
- Requires OpenCV
- Slightly slower
- More complex

### Option 3: GrabCut Algorithm (Best Quality)
OpenCV's GrabCut for automatic foreground/background separation:

```python
import cv2
import numpy as np

# Assume center region contains object
mask = cv2.grabCut(image, ...)
# Refine with iterations
```

**Pros:**
- State-of-the-art segmentation
- Handles shadows, gradients
- Very accurate

**Cons:**
- Requires OpenCV
- Slower (1-2 seconds per image)
- May need parameter tuning

## Recommended Implementation

**Start with Option 1 (Simple Threshold)**
- Fast, reliable for white backgrounds
- Can upgrade to Option 2/3 later if needed

**File Output:**
```
output/
  20241122_120000_sword.png        # Original image
  20241122_120000_sword_mask.png   # Binary mask (object=white, bg=black)
  20241122_120000_sword.json       # Metadata
```

## Code Structure

### 1. Add Function to utils.py
```python
def generate_mask(image_data: bytes, threshold: int = 240) -> bytes:
    """
    Generate binary mask from image with white background.

    Args:
        image_data: Original image bytes
        threshold: RGB threshold for background (default 240)

    Returns:
        Mask image bytes (grayscale PNG)
    """
    # Implementation here
```

### 2. Update ImageGenerator
```python
class ImageGenerator:
    def __init__(self, ..., generate_masks: bool = False):
        self.generate_masks = generate_masks

    def generate(self, ...):
        # After generating image
        if self.generate_masks:
            mask_data = generate_mask(image_data)
            # Save mask alongside image
```

### 3. CLI Integration
```bash
python generate.py "Medieval sword" --mask
python generate.py --batch prompts.txt --mask
```

### 4. UI Integration
```python
# Checkbox in sidebar
generate_mask = st.checkbox("Generate Mask", value=False)

# Display both image and mask
col1, col2 = st.columns(2)
with col1:
    st.image(original, caption="Original")
with col2:
    st.image(mask, caption="Mask")
```

## File Naming Convention

```
Original:  YYYYMMDD_HHMMSS_prompt.png
Mask:      YYYYMMDD_HHMMSS_prompt_mask.png
Metadata:  YYYYMMDD_HHMMSS_prompt.json
```

## Metadata Updates

Add to JSON:
```json
{
  "prompt": "...",
  "model": "...",
  "has_mask": true,
  "mask_path": "output/20241122_120000_sword_mask.png",
  "mask_method": "threshold",
  "mask_threshold": 240
}
```

## Advanced Options (Future)

### Adjustable Threshold
```bash
python generate.py "sword" --mask --mask-threshold 230
```

### Mask Quality Options
```bash
python generate.py "sword" --mask --mask-quality high  # Uses GrabCut
python generate.py "sword" --mask --mask-quality fast  # Simple threshold
```

### Mask Refinement
- Edge smoothing with Gaussian blur
- Morphological closing to fill holes
- Erosion/dilation for size adjustment

## Testing Plan

1. Generate simple object (apple, sword)
2. Check mask quality
3. Test with complex objects (detailed patterns)
4. Test batch generation with masks
5. Verify file naming and metadata

## Dependencies

**Option 1 (Simple):**
- ✅ Pillow (already installed)

**Option 2/3 (Advanced):**
- opencv-python
- numpy

**Recommendation:** Start with Option 1, add opencv-python to requirements.txt as optional

## Implementation Priority

1. ✅ **Phase 1**: Simple threshold-based mask
   - Fast implementation
   - Good enough for most cases
   - No new dependencies

2. **Phase 2** (Optional): Advanced options
   - Add OpenCV support
   - Implement GrabCut
   - Add quality settings

## Expected Results

For "Medieval fantasy sword with white background":

**Original Image:**
- Sword with details on white background

**Mask:**
- Sword shape in white
- Clean black background
- Sharp edges defining sword silhouette

Perfect for:
- 3D reconstruction pipelines
- Training segmentation models
- Game asset processing
- Text2Gaussian workflows!
