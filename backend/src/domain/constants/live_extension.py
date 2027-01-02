from typing import Final

from domain.entities.live_extension import LiveExtensionCatalogItem
from domain.enums import LiveEventType

EXTENSION_PAIRING_CODE_TTL_SECONDS: Final = 600
EXTENSION_PAIRING_CODE_LENGTH: Final = 8
EXTENSION_PAIRING_CODE_ALPHABET: Final = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"

TIKTOK_LIVE_EXTENSION_CATALOG: Final[tuple[LiveExtensionCatalogItem, ...]] = (
    LiveExtensionCatalogItem(
        event_type=LiveEventType.GIFT,
        event_key="rose",
        event_name="Rose",
        aliases=("rose", "роза", "розочка", "玫瑰"),
        coin_value=1,
    ),
    LiveExtensionCatalogItem(
        event_type=LiveEventType.GIFT,
        event_key="tiktok",
        event_name="TikTok",
        aliases=("tiktok", "тикток", "тик ток", "抖音"),
        coin_value=5,
    ),
    LiveExtensionCatalogItem(
        event_type=LiveEventType.GIFT,
        event_key="galaxy",
        event_name="Galaxy",
        aliases=("galaxy", "галактика", "星系"),
        coin_value=1000,
    ),
    LiveExtensionCatalogItem(
        event_type=LiveEventType.FOLLOW,
        event_key="follow",
        event_name="New follower",
        aliases=(
            "follow",
            "followed",
            "подписка",
            "подписался",
            "подписалась",
            "подписались",
        ),
    ),
)
