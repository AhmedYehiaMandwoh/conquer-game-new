# Turns one picture into a mesh. TripoSG (MIT), used only to make art, never shipped with the game.
FROM python:3.12-slim
RUN pip install --no-cache-dir torch==2.7.1 torchvision==0.22.1 --index-url https://download.pytorch.org/whl/cu128
RUN pip install --no-cache-dir "diffusers==0.33.1" "transformers==4.51.3" accelerate einops scikit-image "numpy<2.3" peft jaxtyping typeguard scipy pillow safetensors huggingface_hub
RUN pip install --no-cache-dir trimesh omegaconf opencv-python-headless
COPY repo /opt/triposg
ENV PYTHONPATH=/opt/triposg HF_HUB_DISABLE_TELEMETRY=1
