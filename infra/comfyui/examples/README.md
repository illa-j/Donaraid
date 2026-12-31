# Приклади генерації (реальний прогін, RTX 5070 12 ГБ)

Основний приклад — **Hunyuan3D 2.1** на стандартному `character.png` (робот):
- `character_generate` (Hunyuan): ~102 с → 46 045 трикутників, 3.94 МБ GLB, PBR base color + metallic/roughness 1024², preview 768×768.
- `character_rig`: seed 7 (seed 42 не знайшов кисті; seed 7/123/2024 працюють) → rigged GLB + FBX.
- `wave`: `"A person waves their right hand in greeting while standing."` (3 с, seed 123, loop=true).
- `dance`: `"A person performs a short celebratory dance, stepping side to side."` (3 с, seed 777, loop=false, додано поверх `wave`).

| Файл | Що це |
|---|---|
| `character_preview.png` | прев'ю Hunyuan-персонажа з `RenderMesh` |
| `compare_trellis2_vs_hunyuan.png` | порівняння: ліворуч TRELLIS.2 int8, праворуч Hunyuan3D 2.1 |
| `clip_wave_only.glb`, `clip_dance_only.glb` | animation-only GLB (~89 КБ, без меша/текстур) |
| `wave_contact_sheet.png`, `dance_contact_sheet.png` | 8 кадрів анімації (Blender EEVEE рендер із фінального GLB) |
| `wave_preview.gif`, `dance_preview.gif` | анімоване прев'ю |
| `metadata_wave.json`, `metadata_dance.json` | sidecar JSON від `CharacterAnimationExport` |

Повні бінарники Hunyuan-прикладу лежать у `~/Donaraid-examples/` (корінь) та
`~/ComfyUI-Shared/output/3d/donaraid_example/`:
статичний GLB 3.8 МБ, rigged GLB 4.5 МБ + FBX, `04_character_wave_dance.glb` 4.4 МБ з кліпами
`['dance', 'wave']` (по 90 кадрів / 2.967 с @ 30 fps). Старий набір TRELLIS.2 — у
`~/Donaraid-examples/trellis2/`.

Фінальна перевірка: обидва кліпи в `04_character_wave_dance.glb` мають однаковий таймінг
(90 семплів @ 30 fps), metadata: `duration_ms=3000`, `clips=['dance','wave']`.

Воркфлоу: `infra/comfyui/workflows/donaraid_character_generate.json` (Hunyuan, основний),
`donaraid_character_generate_trellis2.json` (альтернатива), `donaraid_character_rig.json`,
`donaraid_animation_generate.json`.
