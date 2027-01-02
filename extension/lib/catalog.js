(function (root, factory) {
  if (typeof module === 'object' && module.exports) {
    module.exports = factory();
  } else {
    root.DonaraidTikTokCatalog = factory();
  }
})(typeof globalThis !== 'undefined' ? globalThis : this, function () {
  return [
    {
      event_type: 'gift',
      event_key: 'rose',
      event_name: 'Rose',
      aliases: ['rose', 'роза', 'розочка', '玫瑰'],
      coin_value: 1,
    },
    {
      event_type: 'gift',
      event_key: 'tiktok',
      event_name: 'TikTok',
      aliases: ['tiktok', 'тикток', 'тик ток', '抖音'],
      coin_value: 5,
    },
    {
      event_type: 'gift',
      event_key: 'galaxy',
      event_name: 'Galaxy',
      aliases: ['galaxy', 'галактика', '星系'],
      coin_value: 1000,
    },
    {
      event_type: 'follow',
      event_key: 'follow',
      event_name: 'New follower',
      aliases: ['follow', 'followed', 'подписка', 'подписался', 'подписалась', 'подписались'],
      coin_value: null,
    },
  ];
});
