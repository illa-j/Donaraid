# Donaraid ComfyUI worker (RunPod Serverless)

Один образ, один ComfyUI, один endpoint. Моделі Hunyuan 2.1 + PBR paint + SkinTokens + HY-Motion 1.0
запечені в `/opt/ComfyUI/models`; network volume не використовується. Custom nodes закріплені на точних
commit у `Dockerfile`.

## Що всередині

- ComfyUI `v0.50.0` (CUDA 12.8, Python 3.12)
- `infra/comfyui/custom_nodes/ComfyUI-AnimationBridge` — `LoadGLBFileFromPath`, `CharacterAnimationExport`
- `Aero-Ex/ComfyUI-HyMotion` — `HYMotionTextEncoderLoader`, `HYMotionDiTLoader`, `HYMotionSampler`,
  `HYMotionRetargetFBX`; `fbxsdkpy` встановлений для FBX retargeting
- `Aero-Ex/ComfyUI-SkinTokens` — `SkinTokensModelLoader`, `SkinTokensGenerator`
- `jethac/ComfyUI-Hunyuan3D-Paint` — `Hunyuan3DPaintModelLoader`, `Hunyuan3DPaintConditioning`,
  `Hunyuan3DPaintSplitLatent`, `Hunyuan3DBakeMultiView`
- `city96/ComfyUI-GGUF` — GGUF-завантаження Qwen3-8B для HY-Motion
- Blender 4.5.18 LTS

Моделі описані в `infra/comfyui/models/manifest.json` з точними розмірами й `sha256`; під час build
`download_models.py` їх завантажує та перевіряє, а `validate_install.py` перевіряє наявність нод і
workflow. Орієнтовний розмір образу — 35–40 ГБ, потрібно ~80–100 ГБ вільного диска для збірки.

## Збірка та пуш

З кореня репо:

```bash
export IMAGE_REPO=ghcr.io/<user>/donaraid-comfyui-worker
export IMAGE_TAG=0.1.0
./infra/comfyui/worker/build.sh
```

Або вручну:

```bash
docker buildx build --platform linux/amd64 \
  -f infra/comfyui/worker/Dockerfile \
  -t ghcr.io/<user>/donaraid-comfyui-worker:0.1.0 \
  --push .
```

Перед `--push` потрібен `docker login ghcr.io`. Для CI краще використовувати runner з великим диском.

## Деплой на RunPod Serverless

Worker не потребує S3/MinIO ключів чи endpoint-ів: вхідні фото/моделі приходять
base64 у job input, а результат завантажується напряму в backend через
короткоживучий підписаний токен. У змінних оточення RunPod достатньо
`ANIMATION_BRIDGE_BLENDER` (і опційних лімітів з `infra/comfyui/worker/env.example`).

```bash
export RUNPOD_API_KEY=...
export IMAGE=ghcr.io/<user>/donaraid-comfyui-worker:0.1.0
export GPU_ID="NVIDIA RTX A6000"   # точна назва з runpodctl gpu list; 48 GB безпечніше
```

Запусти:

```bash
./infra/comfyui/worker/deploy_runpod.sh
```

Скрипт створює serverless template і endpoint з `workers-min 0`, `workers-max 2`,
`idle-timeout 30`, `execution-timeout 3600`, FlashBoot і `min-cuda-version 12.8`, без network volume.
Для GPU 4090 24 ГБ можна спробувати, але для Hunyuan + HY-Motion + Blender краще 48 ГБ (A6000/A40).

Після створення endpoint додай у production `.env` бекенду:

```env
RUNPOD_API_KEY=...
RUNPOD_ENDPOINT_ID=<endpoint-id>
RUNPOD_API_BASE=https://api.runpod.ai/v2
RUNPOD_TIMEOUT_SECONDS=900
RUNPOD_SUBMIT_TIMEOUT_SECONDS=30
RUNPOD_WEBHOOK_SECRET=...
GENERATION_RESULT_UPLOAD_BASE_URL=https://api.example.com
GENERATION_RESULT_TOKEN_SECRET=change-me-at-least-32-chars
```

`GENERATION_RESULT_UPLOAD_BASE_URL` має бути публічно доступний з RunPod по HTTPS
і вести на backend API (nginx проксіює `/api/v1/internal/`).

Для довгих `character_generate` job (Hunyuan + rig + idle) підніми на бекенді
`GENERATION_STALE_SECONDS` вище за `EXECUTION_TIMEOUT` (наприклад, `3900`), щоб воркер не
позначив активну генерацію як stale.

## Перевірка

```bash
# health endpoint
runpodctl serverless health <endpoint-id>

# логи воркерів
runpodctl serverless logs <endpoint-id> --follow

# тестовий job через payload-файл (замініть base64 і result_upload_token на реальні)
runpodctl serverless run <endpoint-id> \
  --input-file infra/comfyui/worker/payloads/character_generate.json \
  --wait 20m
```

`payloads/character_generate.json` та `payloads/animation_generate.json` містять приклади
base64-полів. Для повного smoke-тесту створи generation через backend API (Hunyuan або animation)
і перевір, що job переходить у `COMPLETED`, а результат з'являється в MinIO backend'а.

## Локальна перевірка handler без RunPod

```bash
docker run --gpus all --rm \
  -v /tmp/donaraid:/tmp/donaraid \
  ghcr.io/<user>/donaraid-comfyui-worker:0.1.0 \
  python3 -u /opt/donaraid/handler.py \
  --test_input_file /opt/donaraid/payloads/character_generate.json
```

Задачі: `character_generate` (Hunyuan 2.1 → SkinTokens rig → idle HY-Motion) та
`animation_generate` (HY-Motion → retarget → merge). Після кожного job `/tmp/donaraid/<generation_id>`
видаляється.
