#!/usr/bin/env python3
"""
Simple Web UI for Text-to-Image Generation
Run with: streamlit run app.py
"""
import streamlit as st
from PIL import Image
import io
from datetime import datetime

from src.image_generator import ImageGenerator
from src.gemini_client import GeminiAPIError

# Page configuration
st.set_page_config(
    page_title="Text to Image Generator",
    page_icon="🎨",
    layout="centered"
)

# Title and description
st.title("🎨 Text to Image Generator")
st.markdown("Generate images from text using Gemini AI (NanoBanana)")
st.markdown("---")

# Initialize session state
if 'generated_images' not in st.session_state:
    st.session_state.generated_images = []

# Sidebar for settings
with st.sidebar:
    st.header("⚙️ Settings")

    model = st.selectbox(
        "Model",
        options=['flash', 'pro'],
        index=0,  # Default to 'flash'
        help="Flash = Fast (10s), Pro = High Quality (slower)"
    )

    aspect_ratio = st.selectbox(
        "Aspect Ratio",
        options=['1:1', '16:9', '9:16', '4:3', '3:4', '21:9'],
        index=0
    )

    white_bg = st.checkbox(
        "White Background",
        value=True,
        help="Automatically add white background to prompts"
    )

    generate_mask = st.checkbox(
        "Generate Mask",
        value=False,
        help="Generate binary mask (object=white, background=black) using Gemini AI"
    )

    st.markdown("---")
    st.markdown("### 💡 Tips")
    st.markdown("""
    - Be specific in your prompts
    - Describe style, lighting, mood
    - Wait 3-5 seconds between generations
    - Check rate limits if errors occur
    """)

# Main content area
st.header("Generate Image")

# Text input
prompt = st.text_area(
    "Enter your prompt",
    placeholder="e.g., Medieval fantasy sword with ornate handle",
    height=100,
    help="Describe the image you want to generate"
)

# Generate button
col1, col2, col3 = st.columns([1, 1, 1])
with col2:
    generate_button = st.button("✨ Generate Image", type="primary", use_container_width=True)

# Generation logic
if generate_button:
    if not prompt.strip():
        st.error("Please enter a prompt!")
    else:
        with st.spinner(f"Generating image... This may take 10-30 seconds"):
            try:
                # Initialize generator
                generator = ImageGenerator(
                    model=model,
                    force_white_background=white_bg,
                    generate_masks=generate_mask
                )

                # Generate image
                results = generator.generate(
                    prompt=prompt,
                    aspect_ratio=aspect_ratio,
                    save=True
                )

                if results and len(results) > 0:
                    result = results[0]

                    # Convert bytes to PIL Image
                    image = Image.open(io.BytesIO(result['image_data']))

                    # Load mask if it exists
                    mask_image = None
                    if 'mask_path' in result:
                        try:
                            mask_image = Image.open(result['mask_path'])
                        except Exception as e:
                            print(f"Error loading mask: {e}")

                    # Store in session state
                    st.session_state.generated_images.insert(0, {
                        'image': image,
                        'mask': mask_image,
                        'prompt': prompt,
                        'path': result.get('path', 'Not saved'),
                        'mask_path': result.get('mask_path', None),
                        'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
                    })

                    st.success("✅ Image generated successfully!")
                    st.balloons()
                else:
                    st.error("No image was generated. Please try again.")

            except GeminiAPIError as e:
                error_msg = str(e)

                if "rate limit" in error_msg.lower():
                    st.error("⚠️ Rate Limit Exceeded")
                    st.info("""
                    You've hit the API rate limit. Please:
                    1. Wait 5-10 minutes
                    2. Run `python check_api.py` to check status
                    3. Consider upgrading to paid tier (see UPGRADE_GUIDE.md)
                    """)
                else:
                    st.error(f"❌ Error: {error_msg}")

            except Exception as e:
                st.error(f"❌ Unexpected error: {e}")

# Display generated images
if st.session_state.generated_images:
    st.markdown("---")
    st.header("📸 Generated Images")

    for idx, img_data in enumerate(st.session_state.generated_images):
        with st.container():
            st.markdown(f"### Image {idx + 1}")

            # Display image and mask side-by-side if mask exists
            if img_data.get('mask') is not None:
                col1, col2 = st.columns(2)
                with col1:
                    st.image(
                        img_data['image'],
                        caption="Original",
                        use_column_width=True
                    )
                with col2:
                    st.image(
                        img_data['mask'],
                        caption="Mask (Object=White, BG=Black)",
                        use_column_width=True
                    )
            else:
                # Display only image
                st.image(
                    img_data['image'],
                    caption=img_data['prompt'],
                    use_column_width=True
                )

            # Display metadata
            col1, col2 = st.columns(2)
            with col1:
                st.text(f"⏰ {img_data['timestamp']}")
            with col2:
                st.text(f"💾 {img_data['path']}")

            # Download buttons
            col1, col2 = st.columns(2)

            # Download image
            with col1:
                buf = io.BytesIO()
                img_data['image'].save(buf, format='PNG')
                buf.seek(0)

                st.download_button(
                    label="⬇️ Download Image",
                    data=buf,
                    file_name=f"generated_{idx}.png",
                    mime="image/png"
                )

            # Download mask if available
            with col2:
                if img_data.get('mask') is not None:
                    mask_buf = io.BytesIO()
                    img_data['mask'].save(mask_buf, format='PNG')
                    mask_buf.seek(0)

                    st.download_button(
                        label="⬇️ Download Mask",
                        data=mask_buf,
                        file_name=f"generated_{idx}_mask.png",
                        mime="image/png"
                    )

            st.markdown("---")

    # Clear history button
    if st.button("🗑️ Clear History"):
        st.session_state.generated_images = []
        st.rerun()

# Footer
st.markdown("---")
st.markdown("""
<div style='text-align: center; color: #666;'>
    <p>Built with Gemini AI • Check <code>README.md</code> for more info</p>
</div>
""", unsafe_allow_html=True)
