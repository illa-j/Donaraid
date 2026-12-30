/**
 * Local-only media storage for uploaded overlay backgrounds (videos are too
 * large for localStorage). Uses IndexedDB so the overlay page and its preview
 * iframe share the same blob on this origin.
 */

const DB_NAME = 'donaraid_overlay_media';
const STORE_NAME = 'files';
const DB_VERSION = 1;

function openDatabase(): Promise<IDBDatabase> {
  return new Promise((resolve, reject) => {
    if (typeof indexedDB === 'undefined') {
      reject(new Error('This browser does not support local media storage.'));
      return;
    }
    const request = indexedDB.open(DB_NAME, DB_VERSION);
    request.onupgradeneeded = () => {
      const database = request.result;
      if (!database.objectStoreNames.contains(STORE_NAME)) {
        database.createObjectStore(STORE_NAME, { keyPath: 'id' });
      }
    };
    request.onsuccess = () => resolve(request.result);
    request.onerror = () =>
      reject(new Error('Could not open local media storage.'));
  });
}

function makeMediaId(): string {
  const random =
    typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `${Date.now()}-${Math.random().toString(36).slice(2, 10)}`;
  return `media_${random}`;
}

function runTransaction<T>(
  mode: IDBTransactionMode,
  operation: (store: IDBObjectStore) => IDBRequest<T> | null,
): Promise<T | null> {
  return openDatabase().then(
    (database) =>
      new Promise<T | null>((resolve, reject) => {
        const transaction = database.transaction(STORE_NAME, mode);
        const store = transaction.objectStore(STORE_NAME);
        const request = operation(store);
        transaction.oncomplete = () => {
          database.close();
          resolve(request ? (request.result as T) : null);
        };
        transaction.onerror = () => {
          database.close();
          reject(new Error('Local media storage operation failed.'));
        };
        transaction.onabort = () => {
          database.close();
          reject(new Error('Local media storage operation was aborted.'));
        };
      }),
  );
}

export async function saveMediaBlob(blob: Blob): Promise<string> {
  const id = makeMediaId();
  await runTransaction('readwrite', (store) =>
    store.put({
      id,
      blob,
      type: blob.type,
      size: blob.size,
      createdAt: Date.now(),
    }),
  );
  return id;
}

export async function loadMediaBlob(id: string): Promise<Blob | null> {
  const record = await runTransaction<{ blob?: Blob } | undefined>(
    'readonly',
    (store) => store.get(id),
  );
  if (record && record.blob instanceof Blob) return record.blob;
  return null;
}

export async function deleteMediaBlob(id: string): Promise<void> {
  await runTransaction('readwrite', (store) => store.delete(id));
}
