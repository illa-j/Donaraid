export interface FaqEntry {
  readonly question: string;
  readonly answer: string;
}

export const FAQS: readonly FaqEntry[] = [
  {
    question: 'What exactly is Donaraid?',
    answer:
      'Donaraid is a cloud platform for AI-powered live streams. Pick a ready-made 3D character — or generate your own — connect your TikTok Live or YouTube Live channel and go live. Viewers send gifts, and your character performs the animations and lines you attached to them.',
  },
  {
    question: 'Do I need a camera, microphone or a powerful PC?',
    answer:
      'No. Your character runs in the cloud, so there is no camera, no mic, no OBS and no gaming rig left on all night. You launch the stream from your dashboard, close the laptop and watch the chat roll in.',
  },
  {
    question: 'Which platforms can I stream to?',
    answer:
      'TikTok Live and YouTube Live come first. More live platforms are on the way and will work the same way: connect your channel, map your gifts, go live.',
  },
  {
    question: 'Can I use a ready-made character?',
    answer:
      'Yes. The cast comes with finished 3D characters and their own animation packs. Pick one, remap its animations to the gifts you want, and it is ready for your channel in minutes. New presets are on the way.',
  },
  {
    question: 'How are custom characters created?',
    answer:
      'Describe the character you want and the Nano Banana model generates its photo. That image is turned into a 3D model — no sculpting, no 3D software — and then animated for your gifts. From one idea to a screen-ready character without leaving Donaraid.',
  },
  {
    question: 'How do animations for gifts work?',
    answer:
      'Every gift can trigger a ready-made animation from the library, or a new move generated for your character. Describe what you want in plain words — a backflip, a dance, a dramatic bow — and an AI model animates it for that gift. Chat commands and timed triggers work too.',
  },
  {
    question: 'Does it really run 24/7?',
    answer:
      'Yes. Autopilot keeps your character talking, reacting and calling out gifts while you sleep. With pay-as-you-go pricing you only pay for the minutes you actually stream, so you are never billed for an idle channel.',
  },
  {
    question: 'How does pay-as-you-go work?',
    answer:
      'Your first 60 minutes are free. After that you top up a balance from $10 and pay $0.09 per live minute, billed per second. There is no subscription, no monthly fee and no seat limit.',
  },
  {
    question: 'Is AI content allowed on TikTok Live and YouTube Live?',
    answer:
      'Both platforms allow AI-assisted content as long as you follow their rules and label it correctly. Donaraid gives you chat moderation tools and an AI-generated stream label — always check the current TikTok and YouTube guidelines before you go live.',
  },
] as const;
