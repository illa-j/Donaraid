'use client';

import { useCallback, useState } from 'react';
import { useHydrated } from '../../_lib/selectors';
import { OverlayEditorScreen } from './_components/OverlayEditorScreen';
import { OverlaysListView } from './_components/OverlaysListView';

export default function OverlaysPage() {
  const hydrated = useHydrated();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const handleEdit = useCallback((overlayId: string) => {
    setNotice(null);
    setEditingId(overlayId);
  }, []);
  const handleClose = useCallback(() => setEditingId(null), []);

  if (!hydrated) {
    return (
      <div className="dash-card p-6 text-[14px] font-semibold text-ink/60">
        Loading overlays…
      </div>
    );
  }

  if (editingId) {
    return <OverlayEditorScreen overlayId={editingId} onClose={handleClose} />;
  }

  return (
    <OverlaysListView
      notice={notice}
      onNotice={setNotice}
      onEdit={handleEdit}
    />
  );
}
