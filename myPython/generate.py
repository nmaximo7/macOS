#!/usr/bin/env python3
"""Generate one image with Stable Diffusion 1.5 on a Colab T4."""

import torch
from diffusers import DiffusionPipeline

MODEL_ID = "stable-diffusion-v1-5/stable-diffusion-v1-5"
OUTPUT = "/content/futuristic_city.png"

if not torch.cuda.is_available():
    raise SystemExit("CUDA is not available. Did you provision a GPU session?")

print("GPU:", torch.cuda.get_device_name(0))
print(
    "VRAM:",
    round(torch.cuda.get_device_properties(0).total_memory / 1e9, 1),
    "GB",
)

pipe = DiffusionPipeline.from_pretrained(
    MODEL_ID,
    torch_dtype=torch.float16,
    use_safetensors=True,
)
pipe = pipe.to("cuda")

prompt = "a futuristic city at sunset, glass towers, flying cars, cinematic lighting, ultra detailed, digital art"
negative_prompt = "blurry, low quality, distorted, watermark, text"

generator = torch.Generator("cuda").manual_seed(42)

image = pipe(
    prompt,
    negative_prompt=negative_prompt,
    width=896,
    height=512,
    num_inference_steps=30,
    guidance_scale=7.5,
    generator=generator,
).images[0]

image.save(OUTPUT)
print(f"Saved {OUTPUT} ({image.size[0]}x{image.size[1]})")
