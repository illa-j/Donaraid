# Donaraid · ComfyUI workflows

Набір параметризованих шаблонів під один RunPod Serverless endpoint (один образ, один ComfyUI,
кілька API-воркфлоу). TRELLIS видалено; network volume не використовується — моделі запечені в образ.

```
фото ──▶ donaraid_character_generate (Hunyuan3D 2.1) ──▶ static GLB + preview PNG
                                                          │
                                                          ▼
                          donaraid_character_rig (SkinTokens, seeds 7/123/2024) ──▶ rigged GLB + FBX
                                                          │
                                                          ▼
prompt ──▶ donaraid_animation_generate (HY-Motion 1.0) ──▶ merged GLB + clip-only GLB + metadata JSON
```

Production-деплой воркера (збірка образу, RunPod Serverless endpoint, конфіг S3) описаний у
[`worker/README.md`](worker/README.md).

## Файли

- `workflows/donaraid_character_generate.json` + `.api.json` — Hunyuan3D 2.1: фото → PBR-пейнт, 48k
  трикутників, preview 768×768.
- `workflows/donaraid_character_rig.json` + `.api.json` — SkinTokens: статичний GLB → rigged GLB (Mixamo) + FBX.
  Seed за замовчуванням 7; при невдачі воркер пробує 123 і 2024.
- `workflows/donaraid_animation_generate.json` + `.api.json` — HY-Motion 1.0 → ретаргет на скелет →
  іменований кліп (`clip_name`) вшивається в GLB персонажа зі збереженням існуючих кліпів.
- `build_workflows.py` — генератор UI/API JSON (перевіряє схеми нод через `/object_info`).
- `custom_nodes/ComfyUI-AnimationBridge/` — `LoadGLBFileFromPath`, `CharacterAnimationExport` та Blender-скрипти.
- `models/manifest.json` + `worker/scripts/download_models.py` — завантаження й перевірка моделей у
  `/opt/ComfyUI/models` під час збірки образу.
- `worker/` — `Dockerfile`, `handler.py` та локальні payload-приклади.

## Параметри для RunPod-хендлера (API JSON)

| Workflow | Нода (title) | id | Поля |
|---|---|---|---|
| `character_generate` | `PARAM · INPUT PHOTO` | 2 | `image` (`uploads/gen_<id>.png`) |
| | `PARAM · SEED shape` / `PARAM · SEED paint` | 11 / 21 | `seed` |
| | `PARAM · web face budget` | 16 | `target_face_count` (48000) |
| | `PARAM · OUTPUT_L static character` | 27 | `filename_prefix` |
| | `PARAM · OUTPUT_L preview` | 29 | `filename_prefix` |
| `character_rig` | `PARAM · INPUT static character GLB` | 2 | `model_file` |
| | `PARAM · rig seed / skeleton` | 4 | `seed`, `bone_names`, `skeleton_style` |
| | `PARAM · OUTPUT_L rigged GLB + FBX` | 5 | `filename_prefix` |
| `animation_generate` | `PARAM · text encoders` | 2 | `device` |
| | `PARAM · MOTION PROMPT` | 3 | `text` |
| | `PARAM · duration / seed` | 5 | `duration`, `seed` |
| | `PARAM · retarget to rigged character FBX` | 6 | `target_fbx`, `filename_prefix`, `fps` |
| | `PARAM · clip name / loop / base GLB` | 7 | `character_glb`, `clip_name`, `loop`, `filename_prefix`, `filename_prefix_clip`, `fps` |

## Обмеження

- **Авториг:** риг винесено окремим кроком; при невдачі статичний GLB лишається, а генерація позначається
  `rig.ok=false` з поясненням у `rig.error`.
- **Анімації:** HY-Motion робить лише body-motion гуманоїда; не-гуманоїдам потрібні процедурні кліпи.
- **Ліцензії:** HY-Motion 1.0 Community License не діє в EU/UK/Південній Кореї; перевір ліцензії Hunyuan3D
  і HY-Motion перед комерційним запуском.
