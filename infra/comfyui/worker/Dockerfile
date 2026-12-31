# Donaraid ComfyUI worker image (RunPod Serverless, baked models, no network volume).
# Hunyuan 2.1 + PBR paint + SkinTokens rig + HY-Motion 1.0 weights live in
# /opt/ComfyUI/models; custom nodes are pinned to exact commits.
FROM nvidia/cuda:12.8.1-cudnn-runtime-ubuntu24.04

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    COMFYUI_DIR=/opt/ComfyUI \
    MODELS_DIR=/opt/ComfyUI/models \
    ANIMATION_BRIDGE_BLENDER=/opt/blender/blender

ARG COMFYUI_REF=v0.50.0
ARG HY_MOTION_COMMIT=898dd8bf3af3b12d82e514729524eb586f256531
ARG SKINTOKENS_COMMIT=c02e93548cc39fd09e5156e551d171b62e9c225f
ARG HY3D_PAINT_COMMIT=799f275bcb0b308ef6dfb55c0b41bd62d362a30c
ARG COMFYUI_GGUF_COMMIT=6ea2651e7df66d7585f6ffee804b20e92fb38b8a
ARG FBXSDK_WHEEL_URL=https://gitlab.inria.fr/api/v4/projects/18692/packages/pypi/files/b69fbe69fe954e29462a4f79689193abdf81778dfc81b10f8503bd874f8dd28c/fbxsdkpy-2020.1.post2-cp312-cp312-manylinux2014_x86_64.manylinux_2_17_x86_64.whl
ARG HY_MOTION_ASSETS_REVISION=7d81be2d8f85c06f60ca2f90fbbf6bff1db82b6a

RUN apt-get update && apt-get install -y --no-install-recommends \
      python3 python3-dev python3-pip python3-venv \
      git ffmpeg xz-utils \
      libgl1 libglib2.0-0 libgomp1 libsm6 libxext6 libxrender1 \
      libx11-6 libxi6 libxfixes3 libxxf86vm1 libxkbcommon0 libice6 \
      libegl1 libgles2 libopengl0 \
      curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# PyTorch cu128 wheels for Python 3.12 (Ubuntu 24.04 default).
RUN python3 -m pip install --break-system-packages --no-cache-dir \
      torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128

# ComfyUI pinned release.
RUN git clone --depth 1 --branch "${COMFYUI_REF}" \
      https://github.com/comfyanonymous/ComfyUI.git /opt/ComfyUI \
    && python3 -m pip install --break-system-packages --no-cache-dir \
      -r /opt/ComfyUI/requirements.txt \
    && python3 -m pip install --break-system-packages --no-cache-dir \
      boto3 httpx runpod

# Blender 4.5.18 LTS for rig FBX and animation merge/export.
RUN curl -fsSL -o /tmp/blender.tar.xz \
      https://download.blender.org/release/Blender4.5/blender-4.5.18-linux-x64.tar.xz \
    && mkdir -p /opt/blender \
    && tar -xJf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 \
    && ln -sf /opt/blender/blender /usr/local/bin/blender \
    && rm /tmp/blender.tar.xz

# Local Donaraid nodes (FBX/GLB bridge + CharacterAnimationExport).
COPY infra/comfyui/custom_nodes/ComfyUI-AnimationBridge /opt/ComfyUI/custom_nodes/ComfyUI-AnimationBridge

# HY-Motion 1.0 modular nodes. fbxsdkpy provides the `fbx` module used by
# HYMotionRetargetFBX; install the cp312 manylinux wheel explicitly.
RUN git init /opt/ComfyUI/custom_nodes/ComfyUI-HyMotion \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-HyMotion remote add origin \
      https://github.com/Aero-Ex/ComfyUI-HyMotion.git \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-HyMotion fetch --depth 1 origin \
      "${HY_MOTION_COMMIT}" \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-HyMotion checkout --detach FETCH_HEAD \
    && python3 -m pip install --break-system-packages --no-cache-dir \
      --no-deps "${FBXSDK_WHEEL_URL}" \
    && python3 -m pip install --break-system-packages --no-cache-dir \
      -r /opt/ComfyUI/custom_nodes/ComfyUI-HyMotion/requirements.txt \
    && python3 -c "from huggingface_hub import snapshot_download; snapshot_download('Aero-Ex/Hy-Motion1.0', revision='${HY_MOTION_ASSETS_REVISION}', allow_patterns=['assets/*'], local_dir='/opt/ComfyUI/custom_nodes/ComfyUI-HyMotion')"

# SkinTokens auto-rig nodes (no extra Python deps).
RUN git init /opt/ComfyUI/custom_nodes/ComfyUI-SkinTokens \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-SkinTokens remote add origin \
      https://github.com/Aero-Ex/ComfyUI-SkinTokens.git \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-SkinTokens fetch --depth 1 origin \
      "${SKINTOKENS_COMMIT}" \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-SkinTokens checkout --detach FETCH_HEAD

# Hunyuan3D 2.1 PBR paint nodes (pure PyTorch, no extra deps).
RUN git init /opt/ComfyUI/custom_nodes/ComfyUI-Hunyuan3D-Paint \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-Hunyuan3D-Paint remote add origin \
      https://github.com/jethac/ComfyUI-Hunyuan3D-Paint.git \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-Hunyuan3D-Paint fetch --depth 1 origin \
      "${HY3D_PAINT_COMMIT}" \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-Hunyuan3D-Paint checkout --detach FETCH_HEAD

# GGUF loader used by HY-Motion for the Qwen3-8B text encoder.
RUN git init /opt/ComfyUI/custom_nodes/ComfyUI-GGUF \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-GGUF remote add origin \
      https://github.com/city96/ComfyUI-GGUF.git \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-GGUF fetch --depth 1 origin \
      "${COMFYUI_GGUF_COMMIT}" \
    && git -C /opt/ComfyUI/custom_nodes/ComfyUI-GGUF checkout --detach FETCH_HEAD \
    && python3 -m pip install --break-system-packages --no-cache-dir \
      -r /opt/ComfyUI/custom_nodes/ComfyUI-GGUF/requirements.txt

# Pinned Donaraid API workflows and RunPod handler.
COPY infra/comfyui/workflows /opt/ComfyUI/donaraid_workflows
COPY infra/comfyui/models/manifest.json /opt/donaraid/manifest.json
COPY infra/comfyui/worker/scripts/download_models.py /opt/donaraid/scripts/download_models.py
COPY infra/comfyui/worker/scripts/validate_install.py /opt/donaraid/scripts/validate_install.py
COPY infra/comfyui/worker/handler.py /opt/donaraid/handler.py

# Bake all model weights into a single reusable image layer; verify sizes and sha256.
RUN python3 /opt/donaraid/scripts/download_models.py \
      --manifest /opt/donaraid/manifest.json \
    && python3 /opt/donaraid/scripts/validate_install.py

WORKDIR /opt/donaraid
CMD ["python3", "-u", "/opt/donaraid/handler.py"]
