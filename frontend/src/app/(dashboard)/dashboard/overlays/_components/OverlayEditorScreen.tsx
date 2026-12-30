'use client';

import { useEffect, useRef } from 'react';
import { OverlaySceneEditor } from '../../../_components/OverlaySceneEditor';

export function OverlayEditorScreen({
  overlayId,
  onClose,
}: {
  readonly overlayId: string;
  readonly onClose: () => void;
}) {
  const editorRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const reducedMotion = window.matchMedia(
      '(prefers-reduced-motion: reduce)',
    ).matches;
    editorRef.current?.scrollIntoView({
      behavior: reducedMotion ? 'auto' : 'smooth',
      block: 'start',
    });
  }, []);

  return (
    <div ref={editorRef} className="scroll-mt-24">
      <OverlaySceneEditor overlayId={overlayId} onClose={onClose} />
    </div>
  );
}
