import type {
  AnimationDto,
  CharacterDto,
  CollectionDto,
  GenerationDto,
  GenerationOptionsDto,
  LiveChannelDto,
  LiveEventDto,
  LiveTriggerDto,
  OverlayActionDto,
  OverlayDto,
  PaymentDto,
  PublicOverlayDto,
  TransactionDto,
  UploadPresignResponseDto,
  UserDto,
  WalletDto,
} from '@/app/(dashboard)/_lib/api/schemas';

export const TEST_DATE = '2026-12-29T10:00:00.000Z';

export function makeUser(overrides: Partial<UserDto> = {}): UserDto {
  return {
    id: 'user-1',
    first_name: 'Dev',
    last_name: 'Creator',
    username: 'dev_creator',
    language_code: 'en',
    photo_url: null,
    telegram_id: 900001,
    google_sub: null,
    google_email: null,
    is_blocked: false,
    last_active_at: TEST_DATE,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeWallet(overrides: Partial<WalletDto> = {}): WalletDto {
  return {
    id: 'wallet-1',
    user_id: 'user-1',
    balance: 100,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeCharacter(
  overrides: Partial<CharacterDto> = {},
): CharacterDto {
  return {
    id: 'char-1',
    user_id: 'user-1',
    name: 'Bolt',
    description: 'Friendly studio robot',
    model_url: 'https://cdn.donaraid.example/characters/bolt.glb',
    preview_url: 'https://cdn.donaraid.example/characters/bolt-cutout.webp',
    rig_fbx_url: 'https://cdn.donaraid.example/characters/bolt.fbx',
    rigged_model_url: 'https://cdn.donaraid.example/characters/bolt-rigged.glb',
    is_rigged: true,
    is_public: true,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeAnimation(
  overrides: Partial<AnimationDto> = {},
): AnimationDto {
  return {
    id: 'anim-1',
    character_id: 'char-1',
    name: 'Wave hello',
    description: 'A friendly wave',
    file_url: 'https://cdn.donaraid.example/characters/bolt.glb',
    duration_ms: 3000,
    clip_name: 'wave',
    is_loop: false,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeCollection(
  overrides: Partial<CollectionDto> = {},
): CollectionDto {
  return {
    id: 'col-1',
    user_id: 'user-1',
    name: 'Favorites',
    description: 'Go-to characters',
    is_public: false,
    character_ids: ['char-1'],
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeGeneration(
  overrides: Partial<GenerationDto> = {},
): GenerationDto {
  return {
    id: 'gen-1',
    user_id: 'user-1',
    type: 'animation',
    status: 'completed',
    prompt: 'Wave hello',
    input_image_url: null,
    character_id: 'char-1',
    animation_id: 'anim-1',
    credits_spent: 25,
    runpod_job_id: null,
    runpod_endpoint_id: null,
    provider: 'hymotion',
    stage: null,
    progress: 100,
    duration_seconds: 3,
    duration_ms: 3000,
    clip_name: 'wave',
    is_loop: false,
    result: null,
    seed: null,
    error: null,
    completed_at: TEST_DATE,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeTransaction(
  overrides: Partial<TransactionDto> = {},
): TransactionDto {
  return {
    id: 'txn-1',
    wallet_id: 'wallet-1',
    type: 'bonus',
    amount: 100,
    balance_after: 100,
    description: 'Welcome credits',
    payment_id: null,
    generation_id: null,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makePayment(overrides: Partial<PaymentDto> = {}): PaymentDto {
  return {
    id: 'pay-1',
    user_id: 'user-1',
    credits: 100,
    stars_amount: 100,
    payload: '{"payment_id":"pay-1"}',
    status: 'completed',
    payment_link: 'https://t.me/invoice/1',
    completed_at: TEST_DATE,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeLiveChannel(
  overrides: Partial<LiveChannelDto> = {},
): LiveChannelDto {
  return {
    id: 'chan-1',
    user_id: 'user-1',
    platform: 'tiktok_live',
    external_channel_id: 'tt_demo_101',
    handle: '@donaraid',
    display_name: 'Donaraid Live',
    avatar_url: null,
    is_active: true,
    connected_at: TEST_DATE,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeOverlay(overrides: Partial<OverlayDto> = {}): OverlayDto {
  return {
    id: 'ovl-1',
    user_id: 'user-1',
    character_id: 'char-1',
    channel_id: 'chan-1',
    token: 'a'.repeat(64),
    ingest_token: null,
    is_active: true,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeOverlayAction(
  overrides: Partial<OverlayActionDto> = {},
): OverlayActionDto {
  return {
    action_id: 'act-1',
    animation_id: 'anim-1',
    line: 'Aww, a rose for me?',
    duration_ms: 3000,
    priority: 10,
    expires_at: null,
    ...overrides,
  };
}

export function makeLiveTrigger(
  overrides: Partial<LiveTriggerDto> = {},
): LiveTriggerDto {
  return {
    id: 'trg-1',
    user_id: 'user-1',
    character_id: 'char-1',
    platform: 'tiktok_live',
    event_type: 'gift',
    event_key: 'rose',
    event_name: 'Rose',
    animation_id: 'anim-1',
    line: 'Aww, a rose for me?',
    queue_ttl_seconds: 60,
    priority: 10,
    is_enabled: true,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makeLiveEvent(
  overrides: Partial<LiveEventDto> = {},
): LiveEventDto {
  return {
    id: 'evt-1',
    overlay_id: 'ovl-1',
    platform: 'tiktok_live',
    event_type: 'gift',
    external_event_id: 'ext-1',
    event_key: 'rose',
    event_name: 'Rose',
    actor_external_id: 'demo_mira',
    actor_username: 'mira_tv',
    actor_display_name: 'Mira',
    quantity: 1,
    coin_value: 1,
    amount: null,
    currency: null,
    status: 'queued',
    occurred_at: TEST_DATE,
    processed_at: TEST_DATE,
    created_at: TEST_DATE,
    updated_at: TEST_DATE,
    ...overrides,
  };
}

export function makePublicOverlay(
  overrides: Partial<PublicOverlayDto> = {},
): PublicOverlayDto {
  const character = makeCharacter();
  return {
    id: 'ovl-1',
    character_id: character.id,
    channel_id: 'chan-1',
    is_active: true,
    character,
    animations: [makeAnimation()],
    ...overrides,
  };
}

export function makeGenerationOptions(
  overrides: Partial<GenerationOptionsDto> = {},
): GenerationOptionsDto {
  return {
    character_providers: [
      {
        id: 'hunyuan',
        label: 'Hunyuan 2.1',
        description: 'Local studio model — balanced quality and cost.',
        cost_credits: 40,
      },
      {
        id: 'hy3d36',
        label: 'Hy3D 3.6',
        description: 'Tencent API — higher detail for complex references.',
        cost_credits: 600,
      },
    ],
    animation_cost_credits: 25,
    animation_duration_seconds: { min: 2, max: 10, default: 3 },
    max_prompt_length: 1024,
    max_clip_name_length: 40,
    ...overrides,
  };
}

export function makeUploadPresign(
  overrides: Partial<UploadPresignResponseDto> = {},
): UploadPresignResponseDto {
  return {
    upload_url: 'https://uploads.example/upload',
    method: 'PUT',
    headers: { 'Content-Type': 'image/png' },
    key: 'users/user-1/uploads/upload.png',
    public_url: 'https://cdn.donaraid.example/users/user-1/uploads/upload.png',
    expires_at: TEST_DATE,
    ...overrides,
  };
}
