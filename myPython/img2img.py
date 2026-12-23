import os

import torch
from diffusers import StableDiffusionImg2ImgPipeline
from google.colab import drive
from PIL import Image

drive.mount("/content/drive", force_remount=False)

# Use Colab's fast local SSD for the Hugging Face cache (avoids Google Drive FUSE corruption)
HF_CACHE = "/tmp/hf-cache"
os.makedirs(HF_CACHE, exist_ok=True)
os.environ["HF_HOME"] = HF_CACHE
os.environ["HUGGINGFACE_HUB_CACHE"] = HF_CACHE

pipe = StableDiffusionImg2ImgPipeline.from_pretrained(
    "runwayml/stable-diffusion-v1-5",
    dtype=torch.float16,  # replaces deprecated torch_dtype
    use_safetensors=True,
).to("cuda")

init_image = Image.open("/content/drive/MyDrive/Imagenes/input.jpg").convert("RGB")
init_image = init_image.resize((1024, 576), Image.LANCZOS)  # 16:9

prompt = (
    "masterpiece, best quality, ultra detailed, sharp focus, "
    "vivid colors, enhanced background, 90s anime, "
    "high contrast, vibrant colors, detailed textures"
)
negative_prompt = "blurry, low quality, worst quality, distorted, deformed, noisy, artifacts, watermark, text"

result = pipe(
    prompt=prompt,
    negative_prompt=negative_prompt,
    image=init_image,
    strength=0.45,
    guidance_scale=7.5,
    num_inference_steps=40,
).images[0]

result.save("/content/drive/MyDrive/Imagenes/enhanced_16x9.png")
print("Saved to /content/drive/MyDrive/Imagenes/enhanced_16x9.png")
