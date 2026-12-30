export function LiveIngestSetup() {
  return (
    <div className="mt-4 border-t-2 border-dashed border-ink/10 pt-4">
      <p className="dash-label">Ingest setup</p>
      <p className="text-[12px] leading-relaxed text-ink/65">
        Send events to the public ingest endpoint with this overlay&apos;s
        ingest token in the{' '}
        <code className="font-mono text-[11px]">X-Ingest-Token</code> header.
        The token is shown once when you create or rotate it on the overlay card
        — it is never stored in the browser.
      </p>
      <pre className="mt-2 overflow-x-auto border-2 border-ink/20 bg-mist p-3 font-mono text-[11px] leading-relaxed text-ink/80">
        {`POST /api/v1/live/ingest
X-Ingest-Token: <overlay ingest token>
Content-Type: application/json

{
  "event_id": "optional-idempotency-key",
  "type": "gift",
  "event_key": "rose",
  "event_name": "Rose",
  "occurred_at": "2026-12-30T10:00:00Z",
  "actor_username": "viewer",
  "quantity": 1,
  "coin_value": 1
}`}
      </pre>
      <p className="mt-2 text-[12px] leading-relaxed text-ink/60">
        Allowed event types: <code className="font-mono">gift</code>,{' '}
        <code className="font-mono">follow</code>,{' '}
        <code className="font-mono">paid_follow</code>. Amount and currency must
        be sent together. Every matching trigger creates an action, ordered by
        priority (highest first), then FIFO; queue TTL controls when an unplayed
        action expires (0 = no expiry).
      </p>
    </div>
  );
}
