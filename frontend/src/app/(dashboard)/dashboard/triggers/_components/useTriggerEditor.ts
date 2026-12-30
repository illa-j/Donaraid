'use client';

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type RefObject,
} from 'react';
import { toApiErrorMessage } from '@/shared/api/client';
import {
  useDeleteTriggerMutation,
  useUpdateTriggerMutation,
} from '../../../_lib/api/mutations';
import type { LiveTrigger } from '../../../_lib/types';

export function useTriggerEditor(triggers: readonly LiveTrigger[]) {
  const { mutateAsync: updateTrigger } = useUpdateTriggerMutation();
  const { mutateAsync: deleteTrigger } = useDeleteTriggerMutation();
  const [editingId, setEditingId] = useState<string | null>(null);
  const [formVersion, setFormVersion] = useState(0);
  const [notice, setNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const formRef = useRef<HTMLDivElement>(null);
  const editingIdRef = useRef(editingId);

  useEffect(() => {
    editingIdRef.current = editingId;
  }, [editingId]);

  useEffect(() => {
    if (editingId === null) return;
    const reducedMotion = window.matchMedia(
      '(prefers-reduced-motion: reduce)',
    ).matches;
    formRef.current?.scrollIntoView({
      behavior: reducedMotion ? 'auto' : 'smooth',
      block: 'center',
    });
  }, [editingId, formVersion]);

  const editingTrigger =
    editingId === null
      ? null
      : (triggers.find((trigger) => trigger.id === editingId) ?? null);

  const resetForm = useCallback(() => {
    setEditingId(null);
    setFormVersion((value) => value + 1);
  }, []);

  const handleSaved = useCallback((message: string) => {
    setEditingId(null);
    setFormVersion((value) => value + 1);
    setActionError(null);
    setNotice(message);
  }, []);

  const handleToggle = useCallback(
    (trigger: LiveTrigger) => {
      setNotice(null);
      setActionError(null);
      void updateTrigger({
        id: trigger.id,
        patch: { is_enabled: !trigger.is_enabled },
      })
        .then(() => {
          setNotice(
            trigger.is_enabled
              ? `“${trigger.event_name}” disabled — matching skips it.`
              : `“${trigger.event_name}” enabled.`,
          );
        })
        .catch((cause: unknown) => {
          setActionError(toApiErrorMessage(cause));
        });
    },
    [updateTrigger],
  );

  const handleDelete = useCallback(
    (trigger: LiveTrigger) => {
      setNotice(null);
      setActionError(null);
      void deleteTrigger(trigger.id)
        .then(() => {
          if (editingIdRef.current === trigger.id) resetForm();
          setNotice(
            `“${trigger.event_name}” deleted. Past events keep their history.`,
          );
        })
        .catch((cause: unknown) => {
          setActionError(toApiErrorMessage(cause));
        });
    },
    [deleteTrigger, resetForm],
  );

  const handleEdit = useCallback(
    (item: LiveTrigger) => {
      setNotice(null);
      setActionError(null);
      if (editingIdRef.current === item.id) {
        resetForm();
      } else {
        setEditingId(item.id);
        setFormVersion((value) => value + 1);
      }
    },
    [resetForm],
  );

  return {
    editingId,
    formVersion,
    notice,
    actionError,
    formRef: formRef as RefObject<HTMLDivElement | null>,
    editingTrigger,
    resetForm,
    handleSaved,
    handleToggle,
    handleDelete,
    handleEdit,
  };
}
